# Plan: Step 02 — Registration

## Context
`GET /register` is a stub that renders the form, and the form posts to a hard-coded `/register` with no handling. Step 02 turns it into a working GET/POST route that validates input, guards against CSRF, creates users through a new `create_user()` helper, and shows flash messages on the register and login pages. Spec: `.claude/specs/02-registration.md`.

## Steps

1. **`database/db.py`**: add `create_user(name, email, password)`.
   - Hashes with `generate_password_hash`, inserts with a parameterized `INSERT`, commits, returns `cursor.lastrowid`.
   - Lets `sqlite3.IntegrityError` propagate on a duplicate email.
   - Uses `get_db()` and closes the connection in `finally`.

2. **`app.py`**:
   - Imports: `secrets`, `hmac`, `re`, `sqlite3`, `flash`, `redirect`, `request`, `session`, `url_for`, `abort`, plus `create_user`.
   - `app.secret_key = os.environ.get("SECRET_KEY", "dev-only-change-me")`.
   - `register` route with `methods=["GET", "POST"]`.
   - **GET:** generate `secrets.token_hex(32)`, store it in `session["csrf_token"]`, render `register.html` with it.
   - **POST, in order:**
     1. CSRF check first: `hmac.compare_digest` against the session token. Missing or mismatched returns `abort(400)`. No insert.
     2. Normalize: strip `name` and `email`, lowercase `email`.
     3. Non-empty for all four fields. Whitespace-only counts as empty. Password is not stripped when stored.
     4. Email format: exactly one `@`, non-empty local part, domain with at least one `.` and non-empty labels, no whitespace, length ≤ 254.
     5. Password length ≥ 8.
     6. `password == confirm_password`.
     7. `create_user()`, catching `sqlite3.IntegrityError` to flash "Email already registered".
   - Validation failure: `flash(msg, "error")` and re-render `register.html` with status 200.
   - Success: `flash("Account created. Please sign in.", "success")` and `redirect(url_for("login"), 302)`.
   - Helper `_is_valid_email(email)` holds the format check.

3. **`templates/register.html`**:
   - Form: `method="POST" action="{{ url_for('register') }}"`.
   - Add `name` attributes to all inputs.
   - Add a `confirm_password` input, using the same `form-group` markup as the password field.
   - Add a hidden `csrf_token` input carrying `csrf_token`.
   - Replace `{% if error %}` with a loop over `get_flashed_messages(with_categories=true)`, showing `error`-category messages in `auth-error`.
   - Visual design unchanged.

4. **`templates/login.html`**:
   - Loop over flashed messages. `success` renders as `auth-success`; `error` renders as `auth-error`.

5. **`static/css/style.css`** (outside the spec's file list, flagged): add `.auth-success` next to `.auth-error`, using `--accent`, `--accent-light`, and a border colour from `--border`. Existing rules unchanged.

## Status
- Implemented: steps 1–5 (step 5 is an addition beyond the spec's file list).
- Verified: 20 route checks pass against a temp database (see Verification).

## Verification
- Run the Definition of Done checklist from the spec against a test client, using a temporary DB path or a cleaned-up test user, not the demo user.
- Cases: valid submit (302 to `/login`, row inserted, password hashed); mismatched passwords; duplicate email (including `A@x.com` then `a@x.com`); empty and whitespace-only fields; short password; invalid emails (`not-an-email`, `a@b`, `a b@x.com`); missing or wrong `csrf_token` (400, no insert); `PUT` and `DELETE` to `/register` (405); success message appears on `/login`.
