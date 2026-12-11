# Product A — AI Tool Hub

I built a small local web app to demonstrate an AI tool hub. It has 25 approved mock tools, risk and permission labels, ranked search, JSON argument checks, role rules, confirmation for high-impact actions, and an audit view. A misleading tool is registered as blocked so the security check can be demonstrated.

## Run it

From the Week30_Engineering folder:

    python "Product A/app.py"

Open http://127.0.0.1:8030. Stop it with Ctrl+C. It uses Python's standard library and fixed mock data.

## Try it

1. Search for a school policy or course timetable.
2. Search for student progress as the fixed Teacher demo identity.
3. Try to create a mock calendar event, review the arguments, then confirm once.
4. Try an invalid JSON argument or unknown tool name.
5. Refresh the audit list to see the decisions. Admin-only actions are not exposed by the web API.

To run the full-catalog discovery benchmark, run `python "Product A/benchmark.py"` from Week30_Engineering. It writes benchmark.json beside this README. The catalog contains 25 approved tool descriptions; the benchmark reports its actual count when run.

## Limits

This is a local teaching demo. The web API ignores caller supplied role and actor fields and uses one server-side teacher demo identity. This prevents browser role selection but does not authenticate the person using the page; Admin-only actions remain unavailable. High-risk calls use a process-local idempotency key and expose operation-status lookup after a timeout. Restarting the process loses that state. The actions do not connect to school systems, and the audit is a local file. Do not expose the server to a network or enter real student data. Production use would need authenticated identities, server-side scopes, durable idempotency and operation records, rate limits and reviewed integrations.

