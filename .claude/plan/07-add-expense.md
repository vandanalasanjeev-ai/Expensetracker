# Plan: Step 07 — Add Expense

## Context
`/expenses/add` is a GET placeholder. Step 07 makes it a logged-in form that validates a new expense and saves it to `expenses`, then sends the user back to the profile page. Spec: `.claude/specs/07-add-expense.md`.

## Steps

1. **`database/queries.py`**: add `insert_expense(user_id, amount, category, date, description)`.
   - Parameterized `INSERT`, commit, return `lastrowid`, close the connection in `finally`.
   - Passes `description` through unchanged, so `None` is stored as NULL.

2. **`app.py`**:
   - Constant `EXPENSE_CATEGORIES` with the 7 fixed names.
   - Replace the `add_expense` placeholder with a GET + POST route, `methods=["GET", "POST"]`.
   - Both methods check `session.get("user_id")` and redirect to `login` if absent.
   - **GET:** render the form with `date` defaulting to `date.today().isoformat()`.
   - **POST:** validate in this order, and on the first failure flash the error and re-render with the submitted values:
     - `amount`: `float()` with `ValueError` caught; must be finite and > 0.
     - `category`: must be in `EXPENSE_CATEGORIES`.
     - `date`: `datetime.strptime(value, "%Y-%m-%d")`; store the same string.
     - `description`: strip; blank becomes `None`; longer than 200 characters is an error.
   - Valid input: `insert_expense(...)`, then redirect to `url_for("profile")` with 302.
   - On error the date field keeps the submitted value, even if blank, and never falls back to today on a failed POST.

3. **`templates/add_expense.html`** (new, extends `base.html`):
   - Form `method="POST"`, `action="{{ url_for('add_expense') }}"`.
   - Amount number input (`step="0.01"`, `min="0.01"`, required), category select with the 7 options, date input, description text input (`maxlength="200"` as a browser hint only).
   - Each field pre-filled from the submitted values.
   - Error block from `get_flashed_messages`.
   - "Save Expense" button and a cancel link to `url_for("profile")`.
   - Styling reuses the existing `auth-*` and `form-*` classes from `style.css`, so no new CSS is needed.

4. **`templates/profile.html`**: add an "Add Expense" link beside the "Transaction history" heading, to `url_for('add_expense')`. Small heading-row style in `profile.css`.

5. **`templates/base.html`**: add an "Add Expense" link in the navbar, shown only when `session.get("user_id")` is set.

## Verification
- New test file `tests/test_add_expense.py` using a temp database, as in earlier steps.
- Unit tests for `insert_expense` with a description and with `None`.
- Route tests from the spec, covering auth redirects, the form and select options, valid insert, each validation error, reversed date retention, and a missing description.
- Re-run earlier test modules to check for regressions.
