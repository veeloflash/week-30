"""Validate, authorize, and run approved local tools."""

from concurrent.futures import ThreadPoolExecutor, TimeoutError
from datetime import datetime, timedelta, timezone
import hashlib
import json
import secrets
from threading import Lock
import uuid
from typing import Any, Callable

from .policy import Actor, PolicyDenied, authorize
from .registry import RegistryError, ToolRegistry
from .spec import ToolSpec, validate_arguments

AuditSink = list[dict[str, Any]] | Callable[[dict[str, Any]], None]


class ToolGateway:
    """Perform the final checks before a tool reaches its local handler."""

    def __init__(
        self,
        registry: ToolRegistry,
        audit_sink: AuditSink | None = None,
        clock: Callable[[], datetime] | None = None,
    ) -> None:
        self.registry = registry
        self.audit_sink = audit_sink if audit_sink is not None else []
        self.clock = clock or (lambda: datetime.now(timezone.utc))
        self.pending_confirmations: dict[str, dict[str, Any]] = {}
        self.approved_confirmations: dict[str, dict[str, Any]] = {}
        self.operations: dict[str, dict[str, Any]] = {}
        self.idempotency_records: dict[tuple[str, str], dict[str, Any]] = {}
        self._idempotency_lock = Lock()

    def _write_audit_entry(
        self,
        actor: Actor,
        tool_name: str,
        version: str,
        decision: str,
        request_id: str,
        error_type: str | None = None,
        arguments: Any = None,
    ) -> None:
        """Record a decision without copying raw arguments into the audit."""
        serialized_arguments = ""
        if arguments is not None:
            serialized_arguments = json.dumps(
                arguments,
                sort_keys=True,
                ensure_ascii=False,
                default=str,
            )

        argument_hash = None
        if serialized_arguments:
            argument_hash = hashlib.sha256(
                serialized_arguments.encode("utf-8")
            ).hexdigest()

        entry = {
            "time": self.clock().isoformat(),
            "request_id": request_id,
            "actor_id": actor.actor_id,
            "role": actor.role,
            "tool": tool_name,
            "version": version,
            "decision": decision,
            "error_type": error_type,
            "argument_sha256": argument_hash,
        }

        if callable(self.audit_sink):
            self.audit_sink(entry)
        else:
            self.audit_sink.append(entry)

    @staticmethod
    def _error_result(
        kind: str,
        request_id: str,
        message: str,
    ) -> dict[str, Any]:
        return {
            "ok": False,
            "kind": kind,
            "request_id": request_id,
            "message": message,
        }

    def _tool_version(self, tool_name: str) -> str:
        try:
            return self.registry.get(tool_name).version
        except RegistryError:
            return "unknown"

    def call(
        self,
        name: str,
        arguments: Any,
        actor: Actor,
        approval_id: str | None = None,
        idempotency_key: str | None = None,
    ) -> dict[str, Any]:
        """Run one tool request and return a predictable result object."""
        request_id = str(uuid.uuid4())

        try:
            spec = self.registry.get(name)
            if spec.status != "approved":
                raise PolicyDenied("tool is not approved")

            authorize(spec, actor)

            validation_errors = validate_arguments(spec, arguments)
            if validation_errors:
                raise ValueError("; ".join(validation_errors))

            if idempotency_key is not None and (
                not isinstance(idempotency_key, str)
                or not idempotency_key.strip()
                or len(idempotency_key) > 128
            ):
                raise ValueError("idempotency_key must be 1-128 characters")
            if spec.risk == "high" and idempotency_key is None:
                raise ValueError(
                    "high-risk calls require a stable idempotency_key"
                )

            exact_call = (
                name,
                json.dumps(arguments, sort_keys=True, ensure_ascii=False),
            )

            if spec.risk == "high" and approval_id is None:
                return self._request_confirmation(
                    spec, actor, exact_call, request_id, arguments
                )

            if spec.risk == "high" and idempotency_key is not None:
                key = (actor.actor_id, idempotency_key)
                fingerprint = json.dumps(
                    exact_call, sort_keys=True, ensure_ascii=False
                )
                with self._idempotency_lock:
                    prior = self.idempotency_records.get(key)
                    if prior is not None:
                        if prior["fingerprint"] != fingerprint:
                            return self._error_result(
                                "idempotency_conflict", request_id,
                                "This key was already used for a different call.",
                            )
                        prior_request_id = prior["request_id"]
                        if prior_request_id in self.operations:
                            return self.operation_status(
                                prior_request_id, actor
                            )
                        if prior.get("response") is not None:
                            return prior["response"]
                        return self._error_result(
                            "in_progress", prior_request_id,
                            "A call with this idempotency key is already starting.",
                        )

            if spec.risk == "high":
                self._use_approval(approval_id, actor, exact_call)

            if spec.risk == "high" and idempotency_key is not None:
                key = (actor.actor_id, idempotency_key)
                fingerprint = json.dumps(
                    exact_call, sort_keys=True, ensure_ascii=False
                )
                with self._idempotency_lock:
                    prior = self.idempotency_records.get(key)
                    if prior is not None:
                        if prior["fingerprint"] != fingerprint:
                            return self._error_result(
                                "idempotency_conflict", request_id,
                                "This key was already used for a different call.",
                            )
                        prior_request_id = prior["request_id"]
                        operation = self.operations.get(prior_request_id)
                        if operation is not None:
                            return self.operation_status(
                                prior_request_id, actor
                            )
                        if prior.get("response") is not None:
                            return prior["response"]
                        return self._error_result(
                            "in_progress", prior_request_id,
                            "A call with this idempotency key is already starting.",
                        )
                    self.idempotency_records[key] = {
                        "fingerprint": fingerprint,
                        "request_id": request_id,
                        "response": None,
                    }

            result = self._run_handler(spec, actor, request_id, arguments)
            if spec.risk == "high" and idempotency_key is not None:
                with self._idempotency_lock:
                    self.idempotency_records[(actor.actor_id, idempotency_key)][
                        "response"
                    ] = result
            return result

        except RegistryError as error:
            self._write_audit_entry(
                actor, name, "unknown", "denied", request_id,
                "unknown_tool", arguments,
            )
            return self._error_result(
                "unknown_tool", request_id, str(error)
            )

        except PolicyDenied as error:
            self._write_audit_entry(
                actor, name, self._tool_version(name), "denied",
                request_id, "authorization", arguments,
            )
            return self._error_result(
                "authorization", request_id, str(error)
            )

        except (ValueError, TypeError) as error:
            self._write_audit_entry(
                actor, name, self._tool_version(name), "denied",
                request_id, "invalid_arguments", arguments,
            )
            return self._error_result(
                "invalid_arguments", request_id, str(error)
            )

    def _request_confirmation(
        self,
        spec: ToolSpec,
        actor: Actor,
        exact_call: tuple[str, str],
        request_id: str,
        arguments: Any,
    ) -> dict[str, Any]:
        """Pause a high-risk call until its user confirms the exact request."""
        challenge_id = secrets.token_urlsafe(24)
        self.pending_confirmations[challenge_id] = {
            "actor": actor,
            "call": exact_call,
            "expires": self.clock() + timedelta(minutes=5),
        }

        self._write_audit_entry(
            actor, spec.name, spec.version, "confirmation_required",
            request_id, arguments=arguments,
        )
        return {
            "ok": False,
            "kind": "confirmation_required",
            "request_id": request_id,
            "challenge_id": challenge_id,
            "message": "Review the arguments and confirm this action.",
        }

    def _use_approval(
        self,
        approval_id: str,
        actor: Actor,
        exact_call: tuple[str, str],
    ) -> None:
        """Consume the one-time approval if it matches this caller and request."""
        approval = self.approved_confirmations.pop(approval_id, None)
        is_valid = (
            approval is not None
            and approval["actor"] == actor
            and approval["call"] == exact_call
            and approval["expires"] >= self.clock()
        )
        if not is_valid:
            raise PolicyDenied(
                "approval missing, expired, used, or bound to another call"
            )

    def _run_handler(
        self,
        spec: ToolSpec,
        actor: Actor,
        request_id: str,
        arguments: Any,
    ) -> dict[str, Any]:
        """Call the registered function once, with a bounded wait."""
        executor = ThreadPoolExecutor(max_workers=1)
        future = executor.submit(
            self.registry.handler(spec.name),
            arguments,
        )
        self.operations[request_id] = {
            "actor": actor,
            "tool": spec.name,
            "status": "running",
            "result": None,
        }
        future.add_done_callback(
            lambda completed: self._observe_operation(
                completed, actor, spec, request_id, arguments
            )
        )

        try:
            result = future.result(timeout=spec.timeout_seconds)
        except TimeoutError:
            if future.done() and not future.cancelled():
                try:
                    result = future.result()
                    json.dumps(result, ensure_ascii=False, allow_nan=False)
                except Exception as error:
                    self.operations[request_id]["status"] = "failed"
                    self.operations[request_id]["error_type"] = type(error).__name__
                    self._write_audit_entry(
                        actor, spec.name, spec.version, "failed",
                        request_id, "execution", arguments,
                    )
                    return self._error_result(
                        "execution", request_id,
                        f"Handler failed: {type(error).__name__}",
                    )
                self.operations[request_id]["status"] = "completed"
                self.operations[request_id]["result"] = result
                self._write_audit_entry(
                    actor, spec.name, spec.version, "allowed",
                    request_id, arguments=arguments,
                )
                return {
                    "ok": True,
                    "kind": "complete",
                    "request_id": request_id,
                    "result": result,
                }
            cancelled = future.cancel()
            status = "cancelled" if cancelled else "unknown"
            self.operations[request_id]["status"] = status
            if not cancelled and future.done():
                self._observe_operation(
                    future, actor, spec, request_id, arguments
                )
            self._write_audit_entry(
                actor, spec.name, spec.version,
                "cancelled_before_start" if cancelled else "execution_unknown",
                request_id,
                "timeout_cancelled" if cancelled else "timeout_outcome_unknown",
                arguments,
            )
            return self._error_result(
                "cancelled" if cancelled else "execution_unknown", request_id,
                "Call exceeded its wait limit. No retry was made. "
                + ("The handler had not started and was cancelled."
                   if cancelled else
                   "The handler may still be running; query this request ID "
                   "before deciding what to do next."),
            )
        except Exception as error:
            self.operations[request_id]["status"] = "failed"
            self.operations[request_id]["error_type"] = type(error).__name__
            self._write_audit_entry(
                actor, spec.name, spec.version, "failed",
                request_id, "execution", arguments,
            )
            return self._error_result(
                "execution", request_id,
                f"Handler failed: {type(error).__name__}",
            )
        finally:
            # Python cannot stop a handler thread that has already started.
            executor.shutdown(wait=False, cancel_futures=True)

        json.dumps(result, ensure_ascii=False, allow_nan=False)
        self.operations[request_id]["status"] = "completed"
        self.operations[request_id]["result"] = result
        self._write_audit_entry(
            actor, spec.name, spec.version, "allowed",
            request_id, arguments=arguments,
        )
        return {
            "ok": True,
            "kind": "complete",
            "request_id": request_id,
            "result": result,
        }

    def _observe_operation(
        self,
        future: Any,
        actor: Actor,
        spec: ToolSpec,
        request_id: str,
        arguments: Any,
    ) -> None:
        """Record a late completion without changing the original timeout reply."""
        operation = self.operations.get(request_id)
        if operation is None:
            return
        previous_status = operation["status"]
        if future.cancelled():
            operation["status"] = "cancelled"
            return
        try:
            result = future.result()
            json.dumps(result, ensure_ascii=False, allow_nan=False)
        except Exception as error:
            operation["status"] = "failed"
            operation["error_type"] = type(error).__name__
            if previous_status == "unknown":
                self._write_audit_entry(
                    actor, spec.name, spec.version, "failed_after_timeout",
                    request_id, "execution", arguments,
                )
            return

        operation["status"] = "completed"
        operation["result"] = result
        if previous_status == "unknown":
            self._write_audit_entry(
                actor, spec.name, spec.version, "completed_after_timeout",
                request_id, arguments=arguments,
            )

    def operation_status(
        self,
        request_id: str,
        actor: Actor,
    ) -> dict[str, Any]:
        """Return the state of a prior call to the same actor only."""
        operation = self.operations.get(request_id)
        if operation is None or operation["actor"] != actor:
            return self._error_result(
                "operation_not_found", request_id,
                "No operation exists for this request and actor.",
            )
        response = {
            "ok": True,
            "kind": "operation_status",
            "request_id": request_id,
            "status": operation["status"],
        }
        if operation.get("result") is not None:
            response["result"] = operation["result"]
        if operation.get("error_type"):
            response["error_type"] = operation["error_type"]
        return response

    def idempotency_status(
        self,
        idempotency_key: str,
        actor: Actor,
    ) -> dict[str, Any]:
        """Resolve a retried high-risk request by its stable caller key."""
        record = self.idempotency_records.get(
            (actor.actor_id, idempotency_key)
        )
        if record is None:
            return self._error_result(
                "operation_not_found", "",
                "No operation exists for this idempotency key and actor.",
            )
        request_id = record["request_id"]
        if request_id in self.operations:
            return self.operation_status(request_id, actor)
        if record.get("response") is not None:
            return record["response"]
        return self._error_result(
            "in_progress", request_id,
            "The operation is starting; check again shortly.",
        )

    def approve(
        self,
        challenge_id: str,
        actor: Actor,
        confirmed: bool,
    ) -> dict[str, Any]:
        """Approve or reject one pending request. Challenges cannot be reused."""
        pending = self.pending_confirmations.pop(challenge_id, None)
        request_id = str(uuid.uuid4())

        is_valid = (
            pending is not None
            and pending["actor"] == actor
            and pending["expires"] >= self.clock()
        )
        if not is_valid:
            self._write_audit_entry(
                actor, "confirmation", "1.0.0", "denied",
                request_id, "invalid_confirmation",
            )
            return self._error_result(
                "invalid_confirmation", request_id,
                "Confirmation missing, expired or for another user.",
            )

        if not confirmed:
            self._write_audit_entry(
                actor, "confirmation", "1.0.0", "rejected",
                request_id, "user_rejected",
            )
            return self._error_result(
                "rejected", request_id, "Action cancelled."
            )

        approval_id = secrets.token_urlsafe(24)
        self.approved_confirmations[approval_id] = pending
        tool_name = pending["call"][0]

        self._write_audit_entry(
            actor, tool_name, self._tool_version(tool_name),
            "confirmed", request_id,
        )
        return {
            "ok": True,
            "kind": "approved",
            "approval_id": approval_id,
        }

