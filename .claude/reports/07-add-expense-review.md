# Review Report: Step 07 — Add Expense

Reviewed against: `.claude/plan/07-add-expense.md` (and `.claude/specs/07-add-expense.md`)
Files reviewed: `database/queries.py`, `app.py`, `templates/add_expense.html` (new), `templates/profile.html`, `templates/base.html`, `static/css/profile.css`, `tests/test_add_expense.py` (new)

## Verdict
The implementation matches the plan and meets the spec's Definition of Done. All five plan steps are done and the 47 tests pass across the four test modules. There are no blocking issues. The main findings are server-side gaps the spec doesn't cover: no CSRF protection on the new form, and amounts and dates that are accepted but make little sense.

## Plan step compliance

| Plan item | Status | Notes |
|---|---|---|
| 1. `insert_expense()` | Done | Parameterized insert, commit, returns `lastrowid`, closes in `finally`; `None` description stored as NULL |
| 2. Route methods and auth | Done | GET and POST; both redirect to login when `session["user_id"]` is unset; the user id always comes from the session |
| 2. GET | Done | Form with today's date as the default |
| 2. POST validation | Done | Amount: number, finite, above 0. Category: one of the 7 (exact match). Date: `strptime` as `YYYY-MM-DD`. Description: stripped, blank becomes `None`, over 200 characters rejected server-side |
| 2. Success and failure | Done | Valid input redirects to `profile` with 302; errors flash and re-render with the submitted values, including the submitted date |
| 3. `add_expense.html` | Done | Extends `base.html`; form action is `url_for('add_expense')`; amount, category (7 options), date, description (`maxlength="200"`); "Save Expense"; cancel link to `url_for('profile')`; reuses existing styles |
| 4. Profile button | Done | "Add Expense" link beside the transaction heading, via `url_for`; heading-row and button styles use variables only |
| 5. Navbar link | Done | Shown only when logged in; verified it is absent when logged out |

## Verification results
- Logged out: GET and POST both redirect to `/login`.
- Logged in: form renders with all 7 categories and a POST method; the date defaults to today.
- Valid post inserts and redirects to `/profile`; no description stores NULL.
- Rejected with no insert: missing, zero, negative, non-numeric and `inf` amounts; unknown category; `2026-02-30`; 201-character description. A 200-character description is accepted.
- After a failed post the submitted date, description and category are kept.
- Navbar link and profile button render as expected (checked separately, since the test file doesn't cover them).

## Deviations
None from the plan. One addition beyond the spec: non-finite amounts (`inf`, `nan`) are rejected.

## Observations
1. **No CSRF protection:** Step 02's registration form has a token, but this form, which changes data for a logged-in user, does not. The spec doesn't require it, but another site could submit expenses in a user's name. Worth adding the same token check.
2. **Sub-cent amounts accepted:** `0.001` is saved, because the `min="0.01"` check is only in the browser. It shows as ₹0.00 on the profile. Rounding to 2 decimals, or rejecting amounts that round to zero, would fix it.
3. **Far-future dates accepted:** `2999-01-01` is saved. The spec asks only for a valid date.
4. **New expense may not appear in the list:** the profile shows the 10 most recent expenses (and respects the active date filter), so an older or filtered-out expense is saved but not visible after the redirect, which is how the spec's "appears in the transaction list" can look broken.
5. **No confirmation message:** the redirect to the profile has no "Expense added" notice.
6. **One error at a time:** validation stops at the first failure.
7. **Navbar link and profile button have no test:** I verified them once by hand, but they are not in `tests/test_add_expense.py`.
8. **Earlier tests changed:** to fix a shared-database problem when test modules run together, each test class now sets the database path in `setUpClass`. This touched the Step 05 and 06 test files.
9. **Not viewed in a browser:** layout of the form and the new button is unchecked.
10. **Stray file:** an empty `database/spendly.db` is still present because the delete was denied.

## Definition of Done (spec)
- [x] Logged out `/expenses/add` redirects to `/login`
- [x] Logged in shows amount, category, date and description fields
- [x] Dropdown has exactly the 7 categories
- [x] Valid expense redirects to `/profile` and is saved (visibility in the list subject to observation 4)
- [x] Missing or zero amount re-renders with an error and kept values
- [x] Invalid category re-renders with an error
- [x] Invalid date re-renders with an error
- [x] Description over 200 characters re-renders with an error and saves nothing
- [x] Failed submit keeps the submitted date
- [x] No description saves without error
- [x] Profile "Add Expense" button points to `/expenses/add`
- [x] Navbar shows "Add Expense" when logged in
