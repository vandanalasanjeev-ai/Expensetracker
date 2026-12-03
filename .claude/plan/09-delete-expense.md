# Plan: Step 09 — Delete Expense

## Context
Users can add and edit expenses but cannot remove them. `/expenses/<id>/delete` is a GET placeholder. Step 09 adds a POST-only delete, a "Delete" button per row on the profile with a browser confirmation, and ownership checks. Spec: `.claude/specs/09-delete-expense.md`.

## Decisions
- **Ownership:** the route calls `get_expense_by_id` first and returns 404 when the row is missing or belongs to someone else, the same pattern as the edit route. `delete_expense` also filters on `user_id`, as a second guard.
- **Method:** the route accepts POST only. A GET returns 405 from Flask without any extra code.
- **Confirmation:** the form's `onsubmit` calls `confirm()`. Cancelling leaves the form unsubmitted.
- **Inline style:** the spec allows exactly one inline style, `style="display:inline"` on the delete `<form>`. Nothing else is inlined.
- **Stylesheet:** the spec puts `.btn-delete` in `style.css`, so it goes there, not in `profile.css`.

## Steps

1. **`database/queries.py`**: add `delete_expense(expense_id, user_id)`. It runs `DELETE FROM expenses WHERE id = ? AND user_id = ?`, commits, closes the connection, and returns the row count.

2. **`app.py`**:
   - Import `delete_expense`.
   - Replace the placeholder at `/expenses/<int:id>/delete` with a handler that accepts POST only.
   - Redirect logged-out users to login, then call `get_expense_by_id` and abort with 404 if it returns `None`.
   - Call `delete_expense` and redirect to `url_for("profile")` with 302.

3. **`templates/profile.html`**: inside the Actions cell, keep the Edit link and add a delete form. The form has `method="POST"`, `action="{{ url_for('delete_expense', id=expense.id) }}"`, `style="display:inline"`, and `onsubmit="return confirm('Delete this expense?')"`. It contains a `<button type="submit" class="btn-delete">Delete</button>`.

4. **`static/css/style.css`**: add `.btn-delete` using `--danger` and `--danger-light` (both already defined). Insert it before the `.form-group` rule.

## Verification
- New test file `tests/test_delete_expense.py` covering the helper cases and the route cases in the spec, including GET returning 405.
- Check that the profile renders one delete form per row, with the confirm handler and the display:inline style.
- Run all test modules together, and the earlier scratchpad checks.
- Confirm the real `spendly.db` still has 8 expenses after the tests.
