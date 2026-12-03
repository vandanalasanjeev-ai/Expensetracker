# Review Report: Step 09 — Delete Expense

Reviewed against: `.claude/plan/09-delete-expense.md` (and `.claude/specs/09-delete-expense.md`)
Files reviewed: `database/queries.py`, `app.py`, `templates/profile.html`, `static/css/style.css`, `tests/test_delete_expense.py` (new)

## Verdict
The implementation matches the plan and meets the spec's Definition of Done, with one gap in verification: the browser-side confirmation (cancelling the dialog leaves the expense intact) was checked only by inspecting the markup, not in a browser. The 10 delete tests pass. There are no functional defects. The main problems are around the test suite, not the feature: it is slow, and one earlier check now conflicts with the spec.

## Plan step compliance

| Plan item | Status | Notes |
|---|---|---|
| 1. `delete_expense` helper | Done | `DELETE FROM expenses WHERE id = ? AND user_id = ?`, parameterized, commits and closes in `finally`, returns the row count |
| 2. Route is POST-only | Done | `methods=["POST"]`; a GET returns 405 whether or not the user is logged in |
| 2. Auth and ownership | Done | Logged-out POST redirects to `/login`; `get_expense_by_id` runs first and `abort(404)` covers both a missing id and another user's expense, with the row left in place |
| 2. Redirect | Done | 302 to `url_for("profile")`, no template rendered |
| 2. Import name clash | Done | The view is already named `delete_expense` (the template's `url_for` needs that), so the helper is imported as `delete_expense_record` |
| 3. Profile delete form | Done | One form per row, inside the Actions cell next to the Edit link; `method="POST"`, `action` from `url_for('delete_expense', id=expense.id)`, `onsubmit="return confirm('Delete this expense?')"`, `style="display:inline"`, button `class="btn-delete"` |
| 4. `.btn-delete` | Done | In `style.css` as the spec requires, using `--danger` and `--danger-light`; no hex values |

## Verification results
- Helper: owner delete removes the row; wrong user returns 0 and the row stays; a missing id returns 0 with no error.
- Route: logged out gives 302 to `/login` with the row intact; own expense gives 302 to `/profile` and the row is gone; another user's expense gives 404 and the row stays; a missing id gives 404; GET gives 405.
- Profile markup: the delete form, confirm handler, `display:inline` style and `btn-delete` class are present per row, and the Edit link is still there.
- Only inline style in `profile.html` is the permitted `display:inline`; no hex values in `profile.html` or `profile.css`.
- Real `spendly.db` unchanged (8 expenses, 1 user) after the test runs.

## Deviations
None from the plan. The helper's import alias is a naming workaround, not a spec change.

## Observations
1. **Delete uses a state-changing POST with no CSRF token:** like the add and edit forms, so another site could submit a delete for a logged-in user if it knows an id. Ids are sequential and easy to guess, and a delete is permanent. This is the most serious of the missing-token cases, so it is worth adding the Step 02 token to all three forms.
2. **Confirmation is client-side only:** the server deletes on any valid POST, which the spec accepts. Cancelling the dialog stops the submit in a browser, but I verified only that the handler is in the markup, not the behaviour.
3. **No feedback after deleting:** the redirect to the profile shows no "Expense deleted" message, and the user loses any active date filter.
4. **No undo:** deletion is permanent, as specified.
5. **The test suite is slow, and a full run is easy to time out:** each password hash takes roughly 0.5 to 1 second here, and the test modules hash in `setUpClass` and on every form login. The full five-module run took 103 seconds once, and later runs hit my 100 to 110 second timeouts, so I do not have a clean full run after the last test change. A stack dump showed the stall inside `generate_password_hash`. The delete module alone passes in about 7 seconds. A precomputed password hash plus session-based login in all modules would fix it. I already did the session-based login in the delete tests only.
6. **An earlier check is now out of date:** my Step 04 scratch check requires no `style=` anywhere on the profile page, and it now fails because Step 09 permits `display:inline` on the delete form. The page is correct; the check is not. The two scripts live in the scratchpad, not the repo.
7. **Delete tests log in by setting the session:** this skips the login form, which is fine for testing delete but means those tests don't also exercise login.
8. **Not viewed in a browser:** the Delete button and the confirm dialog are unchecked visually and in behaviour.
9. **Stray file:** an empty `database/spendly.db` is still present because the delete was denied.

## Definition of Done (spec)
- [x] Logged-out POST redirects to `/login`
- [x] Non-existent or another user's expense returns 404
- [x] GET returns 405
- [x] Clicking "Delete" and confirming removes the expense (the route is tested; the click and dialog are not)
- [x] After deletion the user is redirected to `/profile` and the expense no longer appears (the redirect and removal are tested; the list display follows from the row being gone)
- [ ] Cancelling the confirm dialog leaves the expense intact — markup present, behaviour not exercised
- [x] Each row shows both Edit and Delete
