# Plan: Step 05 — Backend Routes for Profile Page

## Context
`/profile` still uses the hardcoded data from Step 04. Step 05 replaces it with live queries against `users` and `expenses`, so each logged-in user sees their own data. Spec: `.claude/specs/05-backend-routes-for-profile-page.md`.

## Decisions
- **Percentages vs. CSS classes:** Step 05 wants integer `pct` values that sum to 100. Step 04 wants `pct-N` classes in steps of 10. The helper returns the integer `pct`. The view derives `pct_class` by rounding that value to the nearest 10. This keeps both specs satisfied.
- **Subagents:** the spec's overview mentions three parallel subagents. The work is three small functions, so I'm implementing them directly.
- **Deleted user:** if the session's user no longer exists, the view clears the session and redirects to login.

## Steps

1. **`database/queries.py`** (new, no Flask imports). Each helper calls `get_db()` and closes the connection in `finally`. All SQL is parameterized.
   - `get_user_by_id(user_id)`: returns `name`, `email`, and `member_since` ("Month YYYY" from `created_at`), or `None`.
   - `get_summary_stats(user_id)`: `total_spent` (rounded to 2 dp), `transaction_count`, `top_category` (largest category total; ties broken by name). Empty user gives `0`, `0`, `"—"`.
   - `get_recent_transactions(user_id, limit=10)`: `date`, `description`, `category`, `amount`, ordered `date DESC, id DESC`, `LIMIT ?`. Empty user gives `[]`.
   - `get_category_breakdown(user_id)`: `name`, `amount`, `pct`. Integer percentages by rounding each share; the remainder goes to the largest category so the total is 100. Ordered by amount descending. Empty user gives `[]`.

2. **`app.py`**: rewrite the `profile()` view.
   - Keep the login guard.
   - Call the four helpers. If `get_user_by_id` returns `None`, clear the session and redirect to login.
   - Build `categories` with `pct_class = f"pct-{round(pct / 10) * 10}"`.
   - Pass `user`, `stats`, `expenses`, `categories` to `profile.html`.

3. **`templates/profile.html`**: no structural change needed. The ₹ symbol is already used throughout. Confirm and leave as is.

4. **`tests/test_backend_connection.py`** (new): `unittest` from the standard library, so no new dependency. Uses a temp database by setting `database.db.DB_PATH` before importing `app`.
   - Unit tests for each helper, with the cases listed in the spec (including a brand-new user with no expenses).
   - Route tests: logged out gives 302; logged in as the seed user gives 200 with the name, email, ₹, total 346.24, count 8, top "Bills", newest-first order, and 7 categories.

## Verification
- Run `python -m unittest tests.test_backend_connection`.
- Re-run the Step 02, 03 and 04 scratchpad checks to catch regressions.
- Log in as the demo user in the test client and confirm the page shows real values.
- Register a new user and confirm the profile shows ₹0.00, 0 transactions, and an empty breakdown with no errors.
