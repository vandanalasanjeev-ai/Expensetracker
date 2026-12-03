# Plan: Step 06 — Date Filter for Profile Page

## Context
`/profile` shows all expenses for the logged-in user. Step 06 lets users narrow the stats, transaction list and category breakdown to a date range using `date_from` and `date_to` query parameters, with four preset buttons and a custom range form. Spec: `.claude/specs/06-date-filter-profile.md`.

## Decisions
- **Preset windows:** "This Month" runs from the 1st to the last day of the current month. "Last 3 Months" and "Last 6 Months" run from the same day N months ago through today, as the spec says.
- **Partial or invalid input:** if either parameter is missing or malformed, both are ignored and the page shows all time, with no error.
- **Active state:** a preset is active when its range equals the validated range. "All Time" is active when no filter applies. A custom range that matches a preset highlights that preset.
- **Flash display:** `base.html` doesn't render flashes, so `profile.html` will show them.

## Steps

1. **`database/queries.py`**: add optional `date_from=None, date_to=None` to the three helpers.
   - When both are given, add `AND date BETWEEN ? AND ?` with parameters. When absent, the SQL is unchanged.
   - Ordering, limit, and percentage logic are untouched.
   - Build the WHERE clause with fixed fragments and `?` placeholders only.

2. **`app.py`**:
   - Helper `_subtract_months(d, months)` clamps the day to the target month's length.
   - Helper `_parse_iso(value)` returns a `date` or `None`, using `datetime.strptime(value, "%Y-%m-%d")`.
   - In `profile()`:
     - Parse `date_from` and `date_to`. If either is missing or invalid, drop both.
     - If `date_from > date_to`, drop both and flash "Start date must be before end date." (category `error`).
     - Build the preset list, each with `label`, `date_from`, `date_to` and `active`. "All Time" has both set to `None`.
     - Pass the validated range, the presets, and the filter strings to the template. Pass the range to all three helpers.

3. **`templates/profile.html`**:
   - Show flashed messages above the filter bar.
   - Filter bar above the stats row: four preset links, plus a `GET` form to `url_for('profile')` with two `type="date"` inputs and an Apply button.
   - Preset links use `url_for('profile', date_from=..., date_to=...)`. "All Time" uses plain `url_for('profile')`.
   - Active buttons get an `active` class.

4. **`static/css/profile.css`**: filter bar layout, preset button styles, an `.active` state, and the date input styling. Variables only, no hex, no inline styles.

## Verification
- New test file `tests/test_date_filter.py`, with a temp database as in Step 05.
- Helper tests: date range narrows each helper; no range matches the unfiltered output; an empty range returns zeros and empty lists.
- Route tests: no params match Step 05; a valid custom range filters the rows; `date_from > date_to` flashes and falls back; malformed input falls back silently; a single parameter falls back; the active preset is highlighted.
- Re-run the Step 05 tests and the earlier scratchpad checks.
