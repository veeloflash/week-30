# Product A security notes

## Controls in this prototype

- A misleading entry says to use it for every request. It is blocked, omitted from discovery and rejected at call time.
- The web server fixes its demo caller to a Teacher role and ignores browser-supplied actor IDs and roles. Admin-only record changes and mock file deletion stay inaccessible through the web API.
- The gateway validates required fields, types, choices, lengths and extra fields. Inputs never become Python code, shell commands, URLs or file paths.
- High-risk mock actions need short-lived approval bound to the same actor and exact tool arguments. Approval can be declined and used once only.
- A timeout distinguishes cancellation before handler start from an unknown execution outcome. The caller can query the request ID, and a late result updates the operation record. No retry is automatic.
- High-risk calls require a caller-generated idempotency key. A repeat with the same actor/key/arguments returns the existing operation state; reusing the key for different arguments is rejected. The web client retains the key through confirmation and response recovery. This cache is process-local and is not durable across restart.
- Audit events contain request ID, actor label, role, tool/version, decision, error category and argument hash, not raw argument text.
- New tools start pending; only an admin can approve or block them.

## Gaps

The fixed teacher persona is not authentication: any person who can reach the local page uses the same demo identity. There is no school login, rate limiter, durable operation store, secrets store, or production review workflow. A timed-out Python handler cannot be forcibly stopped after it starts. Only fixed mock handlers are included and the server binds to loopback. Do not use this as a production gateway.

