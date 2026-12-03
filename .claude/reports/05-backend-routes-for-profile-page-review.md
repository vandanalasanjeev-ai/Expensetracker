# Review Report: Step 05 — Backend Routes for Profile Page

Reviewed against: `.claude/plan/05-backend-routes-for-profile-page.md` (and `.claude/specs/05-backend-routes-for-profile-page.md`)
Files reviewed: `database/queries.py` (new), `app.py`, `templates/profile.html`, `tests/test_backend_connection.py` (new)

## Verdict
The implementation matches the plan and meets the spec's Definition of Done. The 13 new tests pass, and the earlier registration (20), login (11) and profile (18) checks still pass. There are no blocking issues. Most of the findings are gaps in test coverage.

## Plan step compliance

| Plan item | Status | Notes |
|---|---|---|
| 1. `get_user_by_id` | Done | Returns `name`, `email`, `member_since` ("Month YYYY" from `created_at`) or `None` |
| 1. `get_summary_stats` | Done | `total_spent` rounded to 2 dp, count, top category (ties broken by name); empty user returns `0`, `0`, `"—"` |
| 1. `get_recent_transactions` | Done | `ORDER BY date DESC, id DESC`, `LIMIT ?` (default 10); empty gives `[]` |
| 1. `get_category_breakdown` | Done | Integer `pct` by rounding; remainder added to the largest category; ordered by amount descending; empty gives `[]` |
| 1. Rules | Done | No Flask imports; every helper calls `get_db()` and closes in `finally`; all SQL parameterized |
| 2. `profile()` view | Done | Login guard kept; four helpers called; stale-session case clears the session and redirects to login |
| 2. `pct_class` | Done | Derived from the integer `pct`, rounded to the nearest 10 and capped at 100 |
| 3. `profile.html` | Done | No change needed; ₹ already used for every amount |
| 4. Tests | Done | 9 helper tests and 4 route tests, standard-library `unittest`, temp database |

## Verification results
- Seed user: name "Demo User", email "demo@spendly.com", total ₹346.24, count 8, top category Bills, 7 category rows.
- Transactions render newest first; the category percentages sum to 100.
- A new user with no expenses sees ₹0.00 and no category rows, with no errors.
- Logged out: 302 to `/login`.

## Deviations
None from the plan. Two decisions recorded in the plan are worth restating:
1. **Bar widths are approximate:** the helper's integer `pct` is rounded to the nearest 10 for the `pct-N` class, which reconciles Step 04 and Step 05.
2. **No subagents:** the spec's overview mentions three parallel subagents; I implemented the helpers directly.

This step also removes the Step 04 shortcut where the name came from the session and the email was hardcoded; both now come from the database.

## Observations (non-blocking)
1. **Remainder path untested:** the seed data's rounded percentages already sum to exactly 100, so the code that adjusts the largest category never runs in any test. A case such as three equal amounts (33 + 33 + 33) would exercise it.
2. **No isolation test:** nothing checks that one user never sees another's expenses. The queries filter by `user_id`, but a test with two users holding expenses would prove it.
3. **Other untested paths:** the deleted-user redirect, top-category ties, and ordering of same-date rows. The new-user test checks ₹0.00 but not the transaction count.
4. **Test isolation depends on import order:** the tests set `database.db.DB_PATH` before importing `app`. If another test module imports `app` first, the app's startup seeding would hit the real `spendly.db`, and the path patch affects every module. Moving the app to a factory or reading the path from an environment variable would fix this.
5. **Banker's rounding:** Python's `round()` rounds exact halves to even, so 25 maps to 20 but 35 maps to 40. It only affects bar width and only at exact halves.
6. **Ten-row cap versus the total:** the table shows the 10 most recent expenses while the stats count all of them, so a user with more than 10 sees a count larger than the rows shown. No label says "recent".
7. **Four connections per request:** each helper opens its own connection. This is fine at this size, but a shared connection would be cheaper.
8. **Navbar name is session-only:** it reflects the name at login, which is fine until profile editing exists.
9. **Not checked in a browser:** only the rendered HTML was checked.
10. **Stray file:** an empty `database/spendly.db` is still present because the delete was denied.

## Definition of Done (spec)
- [x] Demo login shows "Demo User" and "demo@spendly.com" from the database
- [x] Total spent shows ₹346.24
- [x] Transaction count is 8
- [x] Top category is Bills
- [x] Transaction list shows 8 rows, newest first
- [x] Category breakdown shows 7 categories with percentages summing to 100
- [x] All amounts show ₹
- [x] A brand-new user's profile shows ₹0.00, 0 transactions and an empty breakdown, with no errors
