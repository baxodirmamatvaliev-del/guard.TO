# FireGuard AI authentication security review

Scope: local Python `http.server` backend and vanilla JavaScript dashboard, 7 December 2026. The security-best-practices skill supplied frontend guidance; it has no matching Python standard-library HTTP server reference. This review is based on the repository and live localhost behavior.

## Findings fixed

### AUTH-01 — Medium — Login hashing could be exhausted across many IDs

- Location: `src/fireguard/auth.py`, `AdminAuth.login`, lines 65–90.
- Evidence: the original five-attempt limit tracked each supplied username independently while every valid-shaped attempt ran `scrypt`.
- Impact: a local client could rotate IDs to cause repeated expensive password hashes.
- Fix: limit total failed attempts to 20 per five-minute window, retain five per ID, reject oversized inputs before hashing, and bound active sessions to 32.
- Mitigation: keep the service bound to loopback; use operating-system access control for shared computers.
- False-positive note: this is a local-only service; remote exploitation would require another exposure path.

### AUTH-02 — Low — Auth endpoints accepted JSON bodies without JSON content type

- Location: `src/fireguard/server.py`, `Handler.do_POST`, lines 138–147.
- Evidence: the original auth path parsed JSON regardless of `Content-Type`.
- Impact: accepting browser simple-form content would weaken the origin and SameSite defenses around first-run setup and logout.
- Fix: require `application/json` on authentication POSTs; retain trusted Host and Origin checks.
- Mitigation: keep the existing strict cookie and loopback binding.
- False-positive note: a same-user local process can still make direct HTTP requests; JSON content type is a browser boundary, not local process isolation.

### START-01 — Low — Port conflict triggered startup cleanup failure

- Location: `src/fireguard/server.py`, `DashboardServer.__init__`, `server_close`, and `main`, lines 29–40 and 263–280.
- Evidence: port 8765 was already held by an older FireGuard process. Binding failure invoked `server_close` before `monitor` existed.
- Impact: startup raised an exception and the dashboard did not open.
- Fix: create the monitor only after binding, handle cleanup before initialization, fall back to an OS-assigned port, and open the browser after startup.
- Mitigation: print the chosen URL to the terminal.
- False-positive note: if the fallback port is blocked by local firewall policy, startup can still fail.

## Reviewed controls and remaining limits

- Passwords are salted `scrypt` hashes in an owner-only account file; session IDs are random, HttpOnly, SameSite Strict cookies. The server binds to `127.0.0.1`.
- Unauthenticated dashboard, state, camera-frame, snapshot, and JavaScript routes deny access. Camera mutations also require the existing request token.
- The only `innerHTML` use in `src/fireguard/web/app.js` inserts fixed, source-defined SVG icon paths. Account names use `textContent`. The CSP disallows inline scripts.
- Local HTTP has no TLS. The design is for access on the same trusted Mac, not direct network exposure. A process running as the same OS user can access local application data and the first-run setup endpoint before an account exists.
