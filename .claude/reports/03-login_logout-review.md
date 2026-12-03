# Review Report: Step 03 — Login and Logout

Reviewed against: `.claude/plan/03-login_logout.md` (and `.claude/specs/03-login_logout.md`)
Files reviewed: `database/db.py`, `app.py`, `templates/login.html`

## Verdict
The implementation matches the plan and the spec. All three plan steps are done and the 11 login/logout checks passed; the 20 Step 02 registration checks still pass. No blocking issues.

## Plan step compliance

| Plan item | Status | Notes |
|---|---|---|
| 1. `get_user_by_email()` in `db.py` | Done | Parameterized `SELECT * FROM users WHERE email = ?`, returns the row or `None`, closes the connection in `finally`; lives in `db.py`, not in the route |
| 2. `login()` GET and POST | Done | `methods=["GET", "POST"]`; email stripped and lowercased; empty email or password, unknown user, and wrong password all give the same flash |
| 2. Generic error | Done | "Invalid email or password." as an `error` flash, status 200, form re-rendered |
| 2. Success | Done | `session["user_id"] = user["id"]` (integer), redirect to `url_for("landing")` with 302 |
| 2. `logout()` | Done | `session.clear()`, redirect to `url_for("landing")`; stub string removed |
| 2. Password check | Done | `werkzeug.security.check_password_hash`; no custom session mechanism |
| 3. `login.html` | Done | Form action is `url_for('login')` with `method="POST"`; field names, flash loop and register link unchanged; styling unchanged |

## Verification results
- `GET /login` renders the POST form.
- `demo@spendly.com` / `demo123`: 302 to `/`, `session["user_id"] == 1`.
- `GET /logout`: 302 to `/`, `user_id` removed from the session, no stub text.
- Wrong password, unknown email and empty fields: same generic error at 200, no session key set.
- Email with surrounding spaces and uppercase letters logs in.

## Deviations from the spec
None. Every file touched is on the spec's list, and no extra files changed.

## Observations (non-blocking)
1. **No CSRF on login:** the spec doesn't require it, so none was added. Login CSRF is low impact here, but Step 02 uses tokens, so the app is inconsistent.
2. **Logout is a GET:** the spec asks for `GET /logout`, which means a third-party page can log a user out by loading it in an image tag. Consider POST plus a token later.
3. **Timing difference:** an unknown email returns without running a password hash, so response time can reveal whether an email is registered. The message is generic, but timing isn't.
4. **No brute-force protection:** there is no rate limiting or lockout.
5. **Session not rotated on login:** `session["user_id"]` is set on the existing session, so a leftover `csrf_token` or flash stays in it. Clearing the session before setting `user_id` would be tidier.
6. **Navbar unchanged:** `base.html` still shows "Sign in" and "Get started" when logged in. The spec doesn't cover it; a later step needs logged-in navigation.
7. **No `next` redirect and no handling for already-logged-in users:** both are out of scope.
8. **Email not kept on failure:** after a failed login the user retypes their email.
9. **Dev secret fallback:** `dev-only-change-me` is a known value, so set `SECRET_KEY` anywhere beyond local development.
10. **Tests not in the repo:** the checks ran from scratchpad scripts, so there is no regression suite.
11. **Stray file:** an empty `database/spendly.db` is still present because the delete was denied. It is unused and should be removed.
12. **Not checked in a browser:** I checked the rendered HTML through the test client only.

## Definition of Done (spec)
- [x] `GET /login` renders the form with email and password fields
- [x] Valid credentials set `session["user_id"]` and redirect to `/`
- [x] Wrong password shows "Invalid email or password." and stays on the login page
- [x] Unregistered email shows the same generic error
- [x] `GET /logout` clears the session and redirects to `/`
- [x] After logout, `session["user_id"]` is gone
- [x] `/logout` no longer returns the raw stub string
