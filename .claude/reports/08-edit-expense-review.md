# Review Report: Step 08 — Edit Expense

Reviewed against: `.claude/plan/08-edit-expense.md` (and `.claude/specs/08-edit-expense.md`)
Files reviewed: `database/queries.py`, `app.py`, `templates/edit_expense.html` (new), `templates/profile.html`, `static/css/profile.css`, `tests/test_edit_expense.py` (new), `tests/test_backend_connection.py` (one assertion updated)

## Verdict
The implementation matches the plan and meets the spec's Definition of Done. All seven plan steps are done and the 66 tests pass across the five test modules. There are no blocking issues. The main findings are that the edit form shares the add form's gaps (no CSRF protection, sub-cent amounts accepted) and a few paths are untested.

## Plan step compliance

| Plan item | Status | Notes |
|---|---|---|
| 1. `get_expense_by_id` | Done | `WHERE id = ? AND user_id = ?`; returns the row or `None` |
| 1. `update_expense` | Done | `UPDATE ... WHERE id = ? AND user_id = ?` as a second ownership guard; returns the row count (0 for a wrong user, no error) |
| 1. `get_recent_transactions` returns `id` | Done | `id` added to the SELECT |
| 2. Shared validation | Done | `_read_expense_form` and `_validate_expense_form` serve both the add and edit routes; Step 07 behaviour unchanged (its 19 tests still pass) |
| 2. Edit route | Done | GET and POST; login redirect first, then ownership lookup; missing and other users' expenses both give 404; GET pre-fills; invalid POST flashes and re-renders submitted values; valid POST updates and redirects to `profile` with 302 |
| 3. `edit_expense.html` | Done | Extends `base.html`; action is `url_for('edit_expense', id=expense_id)`; same fields as the add form; category pre-selected; "Save Changes"; cancel link via `url_for('profile')` |
| 4. Profile table | Done | "Actions" header and an "Edit" link per row via `url_for('edit_expense', id=expense.id)` |
| 5. CSS | Done | Edit link style uses variables only |
| 6. Step 05 test updated | Done | The expected key set now includes `id` |
| 7. New tests | Done | 5 helper tests and 14 route tests |

## Verification results
- Logged out: GET and POST redirect to `/login`, and the row is unchanged after a logged-out POST.
- Own expense: form shows the current amount, date and description, with the right category selected.
- Other user's and missing expenses: 404 on GET; 404 on POST with the other user's row unchanged.
- Valid POST updates the row and redirects to `/profile`; no description saves NULL.
- Missing, zero and non-numeric amount, invalid category and invalid date: 200 with an error, row unchanged, submitted values retained.
- Profile: "Actions" header present and eight Edit links, ids 8 down to 1, paired with the right rows (checked separately, not in the test file).

## Deviations
None from the plan. One change beyond the spec: the profile table now shows a blank for a missing description instead of the text "None" (`expense.description or ""`).

## Observations
1. **No CSRF protection:** the edit form, like the add form, has no token, so another site could change a logged-in user's expense if it can guess the id. Ids are small sequential integers, so guessing is easy. Worth adding the Step 02 token to all state-changing forms.
2. **Sub-cent amounts and far-future dates accepted:** the edit route inherits the add route's server rules, so `0.001` or `2999-01-01` can be saved. Only the browser limits the amount.
3. **Untested paths:** the description length limit on edit, the "Edit" link column in the profile, and the edit link while a date filter is active. The 200-character rule is covered through the shared helper by Step 07 tests, but not on this route.
4. **Lost update:** two tabs editing the same expense overwrite each other with no conflict check. Acceptable at this scale.
5. **No success message:** saving redirects to the profile with no "Expense updated" notice.
6. **Redirect loses context:** after saving, the user returns to the unfiltered profile, not the filter they were viewing.
7. **Not viewed in a browser:** form layout and the Edit link style are unchecked.
8. **Stray file:** an empty `database/spendly.db` is still present because the delete was denied.

## Definition of Done (spec)
- [x] Logged out `/expenses/<id>/edit` redirects to `/login`
- [x] Non-existent or other user's expense returns 404
- [x] Logged in shows the form pre-filled with current values
- [x] Category pre-selected correctly
- [x] Valid changes redirect to `/profile` and are saved (visibility in the list is subject to the 10-row limit and any active filter)
- [x] Missing or zero amount re-renders with an error and submitted values retained
- [x] Invalid category re-renders with an error
- [x] Invalid date re-renders with an error
- [x] No description saves without error
- [x] Each profile row has an "Edit" link with the correct URL
