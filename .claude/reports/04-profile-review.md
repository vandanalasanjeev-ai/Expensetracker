# Review Report: Step 04 — Profile Page (Static UI)

Reviewed against: `.claude/plan/04-profile.md` (and `.claude/specs/04-profile.md`)
Files reviewed: `app.py`, `templates/base.html`, `templates/profile.html` (new), `static/css/profile.css` (new)

## Verdict
The implementation matches the plan and meets the spec's Definition of Done. The 18 profile checks passed, and the 20 registration and 11 login checks still pass. There are two small deviations (below) and no blocking issues. The page has not been looked at in a browser.

## Plan step compliance

| Plan item | Status | Notes |
|---|---|---|
| 1. Login stores `session["user_name"]` | Done | Set next to `session["user_id"]`; `logout()` already clears it with `session.clear()` |
| 1. `/profile` guard | Done | `session.get("user_id")` unset gives a redirect to `url_for("login")`; logged-in users get 200 |
| 1. Context shapes | Done | `user` (`name`, `email`, `member_since`), `stats` (`total_spent`, `transaction_count`, `top_category`), `expenses` (8 rows, newest first), `categories` (7 rows, by amount descending) |
| 1. `pct` and `pct_class` in Python | Done | `pct` rounded to the nearest 10; `pct_class` is `pct-{pct}`; the template only prints the class |
| 1. Hardcoded data from the seed set | Done | 346.24 total, 8 transactions, Bills on top |
| 2. `base.html` navbar | Done | Logged in: `session.get("user_name")` plus a `url_for('logout')` link; logged out: "Sign in" and "Get started" unchanged; no database access |
| 3. `profile.html` | Done | Extends `base.html`; stylesheet linked from the `head` block; four sections; initials computed with a Jinja expression; no `style=` attributes and no `<style>` blocks |
| 4. `profile.css` | Done, partly | All profile styles, only CSS variables, no hex; `pct-0` to `pct-100` present; see deviation 2 for badge classes |

## Verification results
- Logged out: 302 to `/login`. Logged in: 200.
- Page shows the name, email, initials `DU`, total spent 346.24, 8 table rows and 7 category rows.
- Navbar shows the username and a logout link when logged in, with no "Sign in" or "Get started"; the logged-out navbar is unchanged.
- No `style=` on the rendered page, and no hex values in `profile.html` or `profile.css`.
- `profile.css` is linked from the profile page.

## Deviations
1. **Name is not fully hardcoded:** the plan and spec say all `user` values are hardcoded, but `user.name` is `session.get("user_name", "Demo User")`. The email is always `demo@spendly.com`. A user who registers and logs in as someone else sees their own name beside the demo email.
2. **Fewer badge classes than planned:** the plan listed per-category badge classes. The CSS defines a base `.badge` plus `.badge-bills`, `.badge-shopping` and `.badge-other`. The template emits `badge-food`, `badge-transport`, `badge-health` and `badge-entertainment`, which have no rule and fall back to the base style. The limited palette in `style.css` is the reason.

## Observations (non-blocking)
1. **Unstyled username:** the navbar username has class `nav-user`, which has no CSS rule, so it is plain text beside the links.
2. **Zero-width bar:** "Other" is 3.5% of the total, rounds to `pct-0`, and shows an empty bar.
3. **Hardcoded dates and member-since:** dates are in December 2026 and member-since is "December 2026", so they go stale as the calendar moves on. Step 05 replaces them.
4. **`!important` on `.amount-col`:** used to beat the table-cell alignment rule; a more specific selector would avoid it.
5. **Stale sessions:** a session created before this change has no `user_name`, so the navbar shows a blank name until the user logs in again.
6. **Currency:** amounts use ₹. Confirm this is intended.
7. **Not checked visually:** layout, spacing and mobile width have not been viewed, which matters most for a UI-only step. Only the rendered HTML was checked.
8. **Tests not in the repo:** checks ran from scratchpad scripts.
9. **Stray file:** an empty `database/spendly.db` is still present because the delete was denied.

## Definition of Done (spec)
- [x] `/profile` logged out redirects to `/login`
- [x] `/profile` logged in returns 200
- [x] User info card with name and email
- [x] At least three summary stats
- [x] Transaction table with at least three rows (8)
- [x] Category breakdown with at least three categories (7)
- [x] Navbar shows username and logout when logged in, "Sign in" and "Get started" when logged out
- [x] Template reads only `user`, `stats`, `expenses`, `categories`
- [x] `profile.css` loaded and holds the profile styling
- [x] No hex values in `profile.html` or `profile.css`
- [x] No inline `style` attributes and no `<style>` blocks
- [x] Bar widths come from `pct-N` classes, no inline width
- [x] Navbar username comes from `session["user_name"]`
- [x] Stylesheet linked from the `head` block of `profile.html`, not `base.html`
- [x] Avatar initials computed in `profile.html` from `user.name`
