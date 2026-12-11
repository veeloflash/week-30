# Week 30 engineering report

## What I built

I made a small tool hub with 25 approved mock tools and one deliberately blocked entry. It has a registry lifecycle, a top-three keyword search, schema checks, role checks, confirmation for high-risk calls and a structured audit record. Product A is a local web demo. Product B is a prototype mapped to a public GitHub MCP Server tool-search request; it is not a commissioned client delivery.

## Architecture

    School user → candidate search → user selects tool → schema validation
                → approved-state and role policy → confirmation for high-risk calls
                → local handler with timeout → result or queryable operation state

Discovery, authorization and execution each have their own check. A description helps locate a tool; it cannot give access or change program behavior.

## Benchmark

Product B evaluates all 25 approved mock descriptions over 20 development requests and 10 disjoint held-out requests. `client_demo.py` writes separate detailed result sections to Product B/benchmark.json when run. It reports Top-1 and Recall@3 and counts description words as a rough context-size proxy, not tokenizer tokens.

The scorer is intentionally simple. The earlier figures on an eight-tool catalog were removed because they are stale. The current benchmark could not be run in this workspace because no Python interpreter is installed; `Product B/benchmark_status.md` records the blocker. The evaluation is lexical retrieval; it does not measure live model choices, exact tokenizer tokens, model latency or dangerous model selections.

## Safety and errors

The gateway validates arguments before a handler can run. Only registered local functions run; an input is never treated as Python, a shell command, URL or file path. The gateway checks actor role at call time. High-risk mock actions need short-lived approval bound to the actor, operation and exact arguments, plus a stable idempotency key. A repeat with the same key returns the existing operation state; changing arguments under the same key is rejected. The user can decline approval, and it cannot be reused. A timeout returns either cancelled-before-start or execution-outcome-unknown; callers can query the operation record. The operation/idempotency store is in memory and is lost on restart.

Audit rows have a request ID, tool/version, role, decision, error category and argument hash. They do not contain raw arguments. Product A writes the log beside the app for this demo.

## Tests

The suite covers registry rules; blocked and unknown tools; discovery matches, misses and role filtering; valid and invalid arguments; authorization; confirmation, cancellation, idempotency binding; audit records; timeout behavior; and the benchmark. Run it from this folder with `python -m unittest discover -s tests -v`. The suite was not run in this workspace because no Python interpreter is installed.

## MCP comparison

The core is not an MCP implementation. Implementation 5/MCP_COMPARISON.md maps local concepts to the current 2026-07-28 specification. Local search is not server/discover, the catalog is not tools/list, and a Python call is not JSON-RPC tools/call. An MCP adapter would be a separate integration.

Implementation 5/registry_observation.md records a public Registry observation and separates listing metadata from verified server behavior. I did not install or call that server.

## Limits

This is a local teaching prototype. It has no real sign-in, durable database, school integration, credential store, rate limiter or production approval workflow. The browser cannot select a role, but every local visitor shares one unauthenticated teacher demo identity; policy checks still do not establish a real person's identity. Mock actions change no external system. A Python thread cannot be forcibly stopped after it begins running. The public issue author has not accepted this work. Do not treat this code as a deployable school service.

The supplied ZIP contains no Git objects, so the complete development chronology and independent authorship cannot be verified from this artifact. See `SOURCE_HISTORY.md`.

