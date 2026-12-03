# Review Report: Step 02 — Registration

Reviewed against: `.claude/plan/02-registration.md` (and `.claude/specs/02-registration.md`)
Files reviewed: `database/db.py`, `app.py`, `templates/register.html`, `templates/login.html`, `static/css/style.css`

## Verdict
The implementation matches the plan and the spec. All five plan steps are done and the 20 route checks passed. No blocking issues.

## Plan step compliance

| Plan item | Status | Notes |
|---|---|---|
| 1. `create_user()` in `db.py` | Done | Parameterized insert, `generate_password_hash`, returns `lastrowid`, closes the connection in `finally`; `IntegrityError` propagates on a duplicate email |
| 2. `app.py` route, GET | Done | `register` keeps its name; `methods=["GET", "POST"]`; token from `secrets.token_hex(32)` stored in the session and rendered |
| 2. CSRF on POST | Done | Checked first with `hmac.compare_digest`; missing or wrong token gives 400 with no insert |
| 2. Normalize | Done | `name` and `email` stripped, `email` lowercased; whitespace-only counts as empty; passwords are not stripped when stored |
| 2. Validation order | Done | Empty fields, then email format, then password length, then password match, then duplicate via `IntegrityError` |
| 2. Failure and success responses | Done | Failures re-render at 200 with a flashed error; success flashes and redirects to `url_for('login')` with 302 |
| 2. `SECRET_KEY` | Done | Read from the environment, with a dev-only fallback |
| 3. `register.html` | Done | `url_for('register')`, `name` attributes, new `confirm_password`, hidden `csrf_token`, flashed errors; existing classes and layout unchanged |
| 4. `login.html` | Done | Flashed messages shown with success and error styling |
| 5. `.auth-success` CSS | Done | Uses existing CSS variables; no existing rule changed |

## Verification results
- Valid submit: 302 to `/login`, one user inserted, scrypt hash stored, email lowercased.
- Success message appears on the login page.
- Rejected with no insert: duplicate email (`A@x.com` then `a@x.com`), mismatched passwords, 5-character password, six invalid emails, whitespace-only name and password.
- Missing or wrong `csrf_token`: 400, no insert.
- `PUT` and `DELETE`: 405.

## Deviations from the spec
1. **Extra file changed:** `static/css/style.css` is not in the spec's file list. It was needed because no success style existed, and it is additive only.
2. **`get_db` import removed from `app.py`:** Step 01 imported it because that spec asked for it; Step 02 doesn't use it, so I dropped the unused import. Re-add it when a route needs it.

## Observations (non-blocking)
1. **One token per session:** every GET of `/register` issues a new token, so an older open tab's form fails with 400 after a second tab loads the page. This follows the spec; the cost is a confusing error in that case.
2. **Token not rotated on success:** the token stays in the session after a successful registration. Low risk, since it is only used on this form.
3. **Form values not kept on error:** after a failed submit the user retypes name and email. The spec doesn't require repopulation.
4. **Browser validation overlaps:** `required` and `type="email"` on the inputs mean browsers catch some errors first. Server-side checks still run and were tested directly.
5. **`HEAD` and `OPTIONS`:** Flask answers these automatically, so "any method other than GET or POST returns 405" is true for `PUT`, `DELETE` and `PATCH`, but not `HEAD` or `OPTIONS`. I tested only `PUT` and `DELETE`.
6. **No length limit on `name`:** the spec sets none.
7. **Dev secret fallback:** `dev-only-change-me` is a known value. Set `SECRET_KEY` anywhere beyond local development.
8. **Tests not in the repo:** the checks ran from a script in the scratchpad, so there is no regression suite yet.
9. **Stray file:** an empty `database/spendly.db`, created by a check command during planning, is still present because the delete was denied. It is unused and should be removed.
10. **Not checked in a browser:** I checked the rendered HTML through the test client only, not visually.

## Definition of Done (spec)
- [x] `GET /register` renders without errors
- [x] Valid submission creates a user and redirects to `/login`
- [x] Mismatched passwords: error, no insert
- [x] Duplicate email: "Email already registered"
- [x] Empty or whitespace-only field: validation error
- [x] Short password: error, no insert
- [x] `A@x.com` then `a@x.com` rejected the second time
- [x] Login page shows the success message
- [x] Non-GET/POST methods tested (`PUT`, `DELETE`) return 405
- [x] Invalid email formats rejected, no insert
- [x] Missing or wrong CSRF token returns 400, no insert
- [x] Success responds with 302 to `/login`
- [x] Password stored as a hash
- [x] No duplicate user on repeated submissions
