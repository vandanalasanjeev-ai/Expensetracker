# Plan: Step 03 — Login and Logout

## Context
`/login` is a GET-only stub that renders the form, and the form posts to a hard-coded `/login` with nothing handling it. `/logout` returns a stub string. Step 03 makes login verify credentials against `users`, store `session["user_id"]`, and makes logout clear the session. Spec: `.claude/specs/03-login_logout.md`.

## Steps

1. **`database/db.py`**: add `get_user_by_email(email)`.
   - Parameterized `SELECT * FROM users WHERE email = ?` via `get_db()`.
   - Returns the `sqlite3.Row` or `None`. Closes the connection in `finally`.

2. **`app.py`**:
   - Import `check_password_hash` from `werkzeug.security` and `get_user_by_email` from `database.db`.
   - `login()` with `methods=["GET", "POST"]`.
     - GET: render `login.html`.
     - POST: normalize `email` (strip, lowercase). If the email is empty, the password is empty, the user is not found, or `check_password_hash` fails, `flash("Invalid email or password.", "error")` and re-render at 200. Same message for every failure.
     - Success: `session["user_id"] = user["id"]`, redirect to `url_for("landing")` with 302.
   - `logout()`: `session.clear()`, redirect to `url_for("landing")`. GET only.
   - No CSRF on login: the spec doesn't ask for it, so it's out of scope here. Flagged in the review.

3. **`templates/login.html`**:
   - Form: `method="POST" action="{{ url_for('login') }}"`. Inputs already have `name="email"` and `name="password"`.
   - Keep the flash loop from Step 02. Keep the `/register` link.
   - Visual design unchanged.

## Verification
- Test client against a temp database (same approach as Step 02), so the real `spendly.db` is untouched.
- Valid demo credentials (`demo@spendly.com` / `demo123`): `session["user_id"]` set, 302 to `/`.
- Wrong password and unknown email: same "Invalid email or password." message, status 200, no session key.
- `GET /logout`: session cleared, 302 to `/`, and `session` has no `user_id`.
- `GET /logout` no longer returns the stub string.
- `GET /login` renders the form.
