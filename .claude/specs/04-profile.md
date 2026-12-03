# Spec: Step 04 — Profile Page (Static UI)

## Overview

- This step replaces the `/profile` stub with a fully designed profile page showing static, hardcoded data
- The goal is to establish the complete UI layout before any real DB queries are wired up in Step 05
- Four sections to build: user info card, summary stats, transaction history table, category breakdown
- Building UI first lets the team validate design in isolation and ensures templates are ready for the backend-connection step

## Depends on

- Step 01 — Database setup (schema must exist)
- Step 02 — Registration (user accounts must be creatable)
- Step 03 — Login + Logout (session must be set; `/profile` must be a protected route)

## Routes

- `GET /profile` — render the profile page — logged-in only (redirect to `/login` if not authenticated)

## Database changes

- No database changes
- The existing `users` and `expenses` tables are sufficient
- No DB queries in this step — all data is hardcoded

## Templates

- Create: `templates/profile.html` — full profile page extending `base.html`
  - Overrides the `head` block of `base.html` to link `static/css/profile.css` using `url_for('static', ...)`; `base.html` itself does not load `profile.css`
  - Reads exactly these context variables: `user`, `stats`, `expenses`, `categories`
- Modify: `templates/base.html`
  - When `session.get("user_id")` is set, the navbar shows `session["user_name"]` and a logout link built with `url_for('logout')`, in place of the "Sign in" and "Get started" links
  - The navbar reads only from the session — it never queries the database
  - When no user is logged in, the navbar is unchanged
- Must contain four sections:
  1. User info card — avatar initials, name, email, member-since date (all hardcoded values; the initials are computed in `profile.html` from `user.name` with a Jinja expression)
  2. Summary stats row — total spent, number of transactions, top category (all hardcoded values)
  3. Transaction history table — list of recent expenses with date, description, category badge, amount (at least 3 hardcoded rows)
  4. Category breakdown — per-category totals as a simple list or progress-bar rows (at least 3 hardcoded categories); each bar's width is set by a `pct-N` class, where N is the percentage rounded to the nearest 10 (`pct-0` to `pct-100`), never by an inline width

## Files to change

- `app.py` — replace the `/profile` stub with a real view function that:
  - Redirects unauthenticated users to `/login`
  - Passes hardcoded context variables to `profile.html` with these exact names and shapes, so Step 05 can swap in real data without touching the template:
    - The `categories` list must also set the `pct-N` class for each row in Python, so the template only prints the class name
    - `user` — dict with `name`, `email`, `member_since` (formatted "Month YYYY"); avatar initials are not a key and are computed in the template
    - `stats` — dict with `total_spent`, `transaction_count`, `top_category`
    - `expenses` — list of dicts, each with `date`, `description`, `category`, `amount`, ordered newest-first
    - `categories` — list of dicts, each with `name`, `amount`, `pct`, ordered by amount descending
- `app.py` — the Step 03 login view must also store the user's name in `session["user_name"]` next to `session["user_id"]`, so the navbar can show it without a DB query; this is the only login change this step needs
- `templates/base.html` — show the logged-in state in the navbar (session username and logout link)

## Files to create

- `templates/profile.html`
- `static/css/profile.css` — all profile page styles, including the category badge classes and the `pct-0` to `pct-100` width classes (steps of 10); it may reference only CSS variables defined in `style.css`, never raw hex values

## New dependencies

- None

## Rules for implementation

- No SQLAlchemy or ORMs — use raw `sqlite3` via `get_db()` if any DB call is ever needed
- Parameterised queries only — never string-format SQL
- Authentication guard: check `session.get("user_id")`; if absent, `redirect(url_for("login"))`
- All data passed to the template must be hardcoded Python dicts/lists in `app.py` — no DB queries in this step
- Use CSS variables — never hardcode hex values, in `profile.html` or `profile.css`
- No inline styles anywhere in `profile.html`, and no embedded `<style>` blocks — styles live only in `profile.css`
- All templates must extend `base.html`
- Category badges must use a CSS class, not inline colour styles
- Progress-bar widths come only from the `pct-N` classes in `profile.css`; no inline `width` or `style` attributes
- The navbar username comes only from `session["user_name"]`; no DB query is made to render the navbar
- Use `url_for()` for every internal link — never hardcode paths

## Definition of done

- [ ] Visiting `/profile` without being logged in redirects to `/login`
- [ ] Visiting `/profile` while logged in returns HTTP 200
- [ ] The page displays a user info card with a name and email
- [ ] The page displays at least three summary stat values (e.g. total spent, transaction count, top category)
- [ ] The page displays a transaction history table with at least three hardcoded rows
- [ ] The page displays a category breakdown section with at least three categories
- [ ] The navbar shows the logged-in state (username + logout link) on `/profile`, and shows "Sign in" and "Get started" when logged out
- [ ] The template reads only the `user`, `stats`, `expenses` and `categories` context variables
- [ ] `profile.css` is loaded on the profile page and contains all of its styling
- [ ] No hex colour values appear in `profile.html` or `profile.css` — only CSS variables
- [ ] `profile.html` contains no inline `style` attributes and no `<style>` blocks
- [ ] Each category progress bar gets its width from a `pct-N` class, and no element on the page has an inline width
- [ ] The navbar shows the username stored in `session["user_name"]` after login
- [ ] The stylesheet is linked from the `head` block of `profile.html`, not from `base.html`
- [ ] Avatar initials are computed in `profile.html` from `user.name`
