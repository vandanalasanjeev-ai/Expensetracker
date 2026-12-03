# Spec: Step 02 — Registration

## Overview

- Step 02 upgrades the existing stub `GET /register` route into a fully functional form handling both GET and POST
- The form accepts `name`, `email`, `password`, `confirm_password`
- On success: flash a success message and redirect to `/login`
- This is the entry point for all authenticated features

## Depends on

- Step 01 — Database setup (`users` table, `get_db()`)

## Routes

- `GET /register` — render registration form — public (already exists as stub, upgrade it)
- `POST /register` — process form, validate input, insert user, redirect to `/login` — public

## Database changes

- No new tables or columns
- The existing `users` table covers all requirements
- One new DB helper to add to `database/db.py`: `create_user(name, email, password)`
  - Hashes the password with werkzeug
  - Inserts a row into `users`
  - Returns the new user's id
  - Raises `sqlite3.IntegrityError` if the email is already taken (UNIQUE constraint)

## Templates

- Modify `templates/register.html`:
  - Change the form action to `url_for('register')` with `method="post"`
  - Add `name` attributes to all inputs: `name`, `email`, `password`, `confirm_password`
  - Add a block to display flashed error messages (e.g. "Email already registered", "Passwords do not match")
  - Add a hidden input named `csrf_token` carrying the session token
  - Keep all existing visual design unchanged
- Modify `templates/login.html`:
  - Add a block to display flashed messages, so the success message set after registration is visible on the login page
  - Keep all existing visual design unchanged

## Files to change

- `app.py` — upgrade `register()` to handle GET and POST; add flash and redirect logic; generate and check the CSRF token
- `database/db.py` — add `create_user()` helper
- `templates/register.html` — wire up form action/method and flash message display
- `templates/login.html` — add flash message display

## Files to create

- None

## New dependencies

- None — uses `werkzeug.security` (already installed) and Flask's built-in `flash`, `redirect`, `url_for`

## Rules for implementation

- No SQLAlchemy or ORMs
- Parameterised queries only — never use f-strings in SQL
- Hash passwords with `werkzeug.security.generate_password_hash` — never store plaintext
- `app.secret_key` must be set in `app.py` for `flash()` to work
  - Read it from the `SECRET_KEY` environment variable
  - Fall back to a hardcoded dev string only when the variable is not set
  - The dev fallback must never be relied on outside local development
- The view function must stay named `register` so `url_for('register')` keeps working everywhere it is used
- Normalise input before validating:
  - Trim leading and trailing whitespace from `name` and `email`
  - Lowercase `email` before the duplicate check and before storing it
  - A value that is only whitespace counts as empty
- Server-side validation must check in this order:
  - All fields are non-empty
  - Email format is valid: exactly one `@`, a non-empty local part, a domain containing at least one `.` with non-empty labels on each side, no spaces, and at most 254 characters
  - `password` is at least 8 characters long
  - `password` == `confirm_password`
  - Email is not already registered (catch `sqlite3.IntegrityError`)
- CSRF protection on POST:
  - The GET handler generates a random token with `secrets.token_hex`, stores it in the session, and renders it in a hidden `csrf_token` field
  - The POST handler rejects the request with 400 if the submitted `csrf_token` is missing or does not match the session value, comparing with `hmac.compare_digest`
  - The token is checked before any other validation, and no user is inserted when the check fails
  - No new dependency is added for this; Flask-WTF is not used
- On any validation failure: re-render the form with a flashed error — do not redirect; the response status is 200
- On success: flash a success message and redirect to `url_for('login')` with HTTP status 302
- The route must declare only `GET` and `POST` in its allowed methods; Flask then returns 405 for every other method, so no manual `abort(405)` is needed
- All templates must extend `base.html`
- Use CSS variables — never hardcode hex values
- Use `url_for()` for every internal link — never hardcode URLs

## Definition of done

- [ ] `GET /register` renders the registration form without errors
- [ ] Submitting with all valid fields creates a new user in `users` and redirects to `/login`
- [ ] Submitting with mismatched passwords re-renders the form with an error, no DB insert
- [ ] Submitting with an already-registered email re-renders with "Email already registered"
- [ ] Submitting with any empty or whitespace-only field re-renders with a validation error
- [ ] Submitting a password shorter than 8 characters re-renders with an error, no DB insert
- [ ] Registering `A@x.com` and then `a@x.com` is rejected the second time as "Email already registered"
- [ ] After a successful registration, the login page displays the success message
- [ ] A request using any method other than GET or POST to `/register` returns 405
- [ ] Submitting an email with an invalid format (e.g. `not-an-email`, `a@b`, `a b@x.com`) re-renders with an error, no DB insert
- [ ] A POST with a missing or wrong `csrf_token` returns 400 and inserts no user
- [ ] A successful registration responds with a 302 redirect to `/login`
- [ ] Password is stored as a hash — never plaintext — verifiable by inspecting `spendly.db`
- [ ] No duplicate user is created on repeated valid submissions with the same email
