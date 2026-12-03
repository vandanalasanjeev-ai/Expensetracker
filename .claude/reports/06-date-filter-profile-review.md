# Review Report: Step 06 — Date Filter for Profile Page

Reviewed against: `.claude/plan/06-date-filter-profile.md` (and `.claude/specs/06-date-filter-profile.md`)
Files reviewed: `database/queries.py`, `app.py`, `templates/profile.html`, `static/css/profile.css`, `tests/test_date_filter.py` (new), `tests/test_backend_connection.py` (one test fixed)

## Verdict
The implementation matches the plan and the spec. All four plan steps are done and the 28 tests pass (15 new, 13 from Step 05). The one significant finding is that the tests only pass when run in December 2026; see observation 1. There are no functional defects in the feature itself.

## Plan step compliance

| Plan item | Status | Notes |
|---|---|---|
| 1. Query helpers accept `date_from`, `date_to` | Done | One `_date_clause` builder adds `AND date BETWEEN ? AND ?` only when both bounds are given; values are always `?` parameters, only fixed SQL fragments are concatenated; ordering, limit and percentage logic unchanged |
| 2. Validation in `app.py` | Done | `_parse_iso` uses `strptime(value, "%Y-%m-%d")`; either bound missing or malformed drops both; `start > end` flashes "Start date must be before end date." and drops both |
| 2. Presets computed in Python | Done | `_build_presets` returns label, bounds and `active`; `_subtract_months` clamps the day (for example 31 March minus one month gives 28 February) |
| 2. Values passed to template and helpers | Done | Validated range, presets and form values go to the template; the range goes to all three helpers |
| 3. `profile.html` filter bar | Done | Four preset links built with `url_for("profile", ...)`, "All Time" is plain `url_for("profile")`; GET form with two `type="date"` inputs and Apply; flashes shown above the bar; no section changed |
| 3. Active state | Done | Preset gets `active` when its range matches; the custom form gets `active` when a filter is set and no preset matches |
| 4. `profile.css` | Done | Variables only, no hex, no inline styles |

## Verification results
- No params: 8 rows, "All Time" highlighted.
- Custom range 12-10 to 12-20: 3 rows, ₹ shown, out-of-range rows absent, custom form highlighted.
- Reversed range: flash shown, 8 rows. Malformed date: 200, 8 rows, no error text. One bound only: 8 rows.
- "This Month" range is highlighted as the active preset.
- Empty range: ₹0.00 and no category rows. Helper tests cover narrowing, ordering, zero state, and percentages summing to 100.
- Step 02, 03 and 04 scratchpad checks still pass.

## Deviations
None from the plan. One Step 05 test was changed: it located table rows by searching the whole page, and the new "This Month" link contains `2026-12-01`. It now matches `<td>` cells.

## Observations
1. **Tests depend on the calendar month (most important):** the seed data uses the current month, but the tests hardcode `2026-12-..` dates. They pass today only because it is December 2026, and will fail in any other month. This already affected `test_transactions_newest_first` in Step 05. Fix by building expected dates from `date.today()`, or by inserting fixed-date expenses in the tests.
2. **Preset helper under-tested:** only "This Month" has a route test. There is no direct test of `_subtract_months` (month-end clamping, year wrap) or of the "Last 3 Months" and "Last 6 Months" ranges.
3. **Seed data versus presets:** the "ending today" presets exclude seed expenses dated after today, so on 2026-12-03 "Last 3 Months" shows only the 1st and the "This Month" window is the whole month. This follows the spec.
4. **Server date for presets:** `date.today()` uses the server's time zone, which may differ from the user's near midnight.
5. **Flash styling:** `profile.html` shows every flash with the error style, so a leftover success-category flash would look like an error.
6. **Silent fallback loses input:** submitting the custom form with only one date, or an invalid one, drops both and clears the inputs with no message. The spec requires the silent fallback for malformed input.
7. **Single bound in the helpers:** a helper given only one bound ignores it silently, as the spec describes. Callers must validate both.
8. **No active-range label:** nothing outside the filter bar states which range the stats cover.
9. **Not viewed in a browser:** `.date-input` overrides `.form-input` by load order and equal specificity, which I haven't visually confirmed. Layout, wrapping and the active highlight are unchecked.
10. **Stray file:** an empty `database/spendly.db` is still present because the delete was denied.

## Definition of Done (spec)
- [x] No params returns the Step 05 data
- [x] "This Month" filters all three sections to the current calendar month
- [x] "Last 3 Months" and "Last 6 Months" filter to windows ending today (computed; only "This Month" has a route test)
- [x] "All Time" removes the filter
- [x] Valid custom range filters all three sections
- [x] `date_from` > `date_to` flashes an error and falls back
- [x] Malformed date does not crash and falls back silently
- [x] Active preset or custom range is highlighted
- [x] ₹ shown regardless of filter
- [x] Empty range shows ₹0.00, 0 transactions, empty breakdown
