# Plan: Step 08 — Edit Expense

## Context
Users can add expenses (Step 07) but cannot change them. `/expenses/<id>/edit` is a GET placeholder. Step 08 adds a pre-filled edit form with ownership checks, an update helper, and an "Edit" link per row on the profile. Spec: `.claude/specs/08-edit-expense.md`.

## Decisions
- **Shared validation:** the Step 07 add route validates inline. Step 08 needs the same rules, so I move them into one `_validate_expense_form(form)` helper in `app.py` that returns the cleaned values or an error message. Both routes use it, so the rules can't drift apart.
- **Ownership:** a missing expense and another user's expense both return 404, so the response doesn't reveal which ids exist.
- **Transaction id:** `get_recent_transactions` adds `id` to its SELECT. The existing test that checks the exact keys needs updating.

## Steps

1. **`database/queries.py`**:
   - `get_expense_by_id(expense_id, user_id)`: `WHERE id = ? AND user_id = ?`, returns the row as a dict or `None`.
   - `update_expense(expense_id, user_id, amount, category, date, description)`: `UPDATE ... WHERE id = ? AND user_id = ?`, returns the row count.
   - `get_recent_transactions`: add `id` to the SELECT list.

2. **`app.py`**:
   - Import the two new helpers.
   - Extract `_validate_expense_form(form)` from the Step 07 POST logic. Step 07 uses it too, with unchanged behaviour.
   - `edit_expense(id)` with `methods=["GET", "POST"]`:
     - Login check first, then `get_expense_by_id`; `abort(404)` if `None`.
     - GET: render `edit_expense.html` with `form` pre-filled from the expense, plus `categories` and `expense_id`.
     - POST: validate. On error, flash and re-render with the submitted values. On success, `update_expense` and redirect to `url_for("profile")`.

3. **`templates/edit_expense.html`** (new): copy of `add_expense.html`, with the action `url_for('edit_expense', id=expense_id)`, the button "Save Changes", and the cancel link to `url_for('profile')`.

4. **`templates/profile.html`**: add an "Actions" header to the table, and an "Edit" link per row to `url_for('edit_expense', id=expense.id)`.

5. **`static/css/profile.css`**: a small style for the edit link, using variables only.

6. **`tests/test_backend_connection.py`**: update the expected key set in the transactions test to include `id`.

7. **`tests/test_edit_expense.py`** (new): helper tests and route tests from the spec.

## Verification
- Run the new tests and the earlier modules together.
- Re-run the scratchpad checks.
- Confirm the real `spendly.db` still has 8 expenses after the tests.
