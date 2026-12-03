# Plan: Step 04 — Profile Page (Static UI)

## Context
`/profile` returns a stub string, and the navbar always shows "Sign in" and "Get started", even for a logged-in user. Step 04 builds the full profile page UI with hardcoded data, protects it behind login, and shows the logged-in username and a logout link in the navbar. No DB queries in this step; Step 05 will swap in real data. Spec: `.claude/specs/04-profile.md`.

## Steps

1. **`app.py`**:
   - Login view: also set `session["user_name"] = user["name"]` next to `session["user_id"]`.
   - Replace the `/profile` stub with a view that redirects to `url_for("login")` when `session.get("user_id")` is unset. Otherwise it renders `profile.html` with four hardcoded context variables:
     - `user`: `name`, `email`, `member_since` ("Month YYYY").
     - `stats`: `total_spent`, `transaction_count`, `top_category`.
     - `expenses`: list of dicts (`date`, `description`, `category`, `amount`), newest first.
     - `categories`: list of dicts (`name`, `amount`, `pct`, `pct_class`), by amount descending. `pct` is the share rounded to the nearest 10. `pct_class` is `pct-{pct}`, set in Python.
   - Use the Step 01 seed data as the hardcoded values: 8 expenses, total 346.24, top category Bills.

2. **`templates/base.html`**: in the navbar, if `session.get("user_id")`, show `session["user_name"]` and a `url_for('logout')` link. Otherwise keep the existing "Sign in" and "Get started" links. No database access.

3. **`templates/profile.html`** (new, extends `base.html`):
   - `head` block links `profile.css` with `url_for('static', filename='css/profile.css')`.
   - Four sections: user info card (initials computed in the template from `user.name`), summary stats row, transaction table (date, description, category badge, amount), category breakdown (bar `div` with `pct_class`).
   - Only the `user`, `stats`, `expenses` and `categories` variables. No inline `style` attributes, no `<style>` blocks, no hex values.

4. **`static/css/profile.css`** (new): all profile styles, referencing only variables from `style.css` (`--ink*`, `--paper*`, `--accent*`, `--danger*`, `--border*`, `--radius-*`, `--font-*`). Category badge classes (`.badge-food`, `.badge-bills`, and the rest) and `.pct-0` through `.pct-100` in steps of 10.

## Verification
- Test client against a temp database, so the real `spendly.db` is untouched.
- `/profile` logged out: 302 to `/login`. Logged in: 200.
- Page includes the info card, three+ stats, at least three table rows, and at least three category rows.
- Navbar shows the username and logout link when logged in, and "Sign in" / "Get started" when logged out.
- No `style=` attributes or `<style>` tags in `profile.html`. No `#` hex values in `profile.html` or `profile.css`.
- Login stores `session["user_name"]`.
