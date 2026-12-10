# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Project

Spendly — a Flask + SQLite expense tracker, built incrementally from numbered feature specs. Specs live in two places: `Spec_NN_*.md` at the root and `.claude/specs/NN-*.md`. Implementation plans are in `.claude/plan/`, and review reports are in `.claude/reports/` (plus a root-level `review_report.md`, which predates them).

## Commands

```bash
pip install -r requirements.txt
python app.py                                # dev server at http://localhost:5001 (debug=True)
pytest                                       # all tests
pytest tests/test_date_filter.py             # one file
pytest tests/test_date_filter.py -k "name"   # one test (-k matches substring of test name)
```

No lint command is configured in the repo. The demo login seeded on first run is `demo@spendly.com` / `demo123`. Set `SECRET_KEY` outside dev; it defaults to an insecure dev value.

Project slash commands live in `.claude/commands/` (`/create-spec`, `/test-feature`, `/code-review-feature`, `/seed-user`, `/seed-expense`, `/ship-feature`).

## Architecture

- `app.py` — the whole web layer: all routes, form parsing and validation (`_read_expense_form`, `_validate_expense_form`), the profile date-preset logic, and `EXPENSE_CATEGORIES`. On import it runs `init_db()` and `seed_db()` inside an app context, so importing `app` touches the database.
- `database/db.py` — SQLite connection (`get_db`, `sqlite3.Row` rows, foreign keys on), schema (`users`, `expenses`), `init_db`, `seed_db` (seeds only when `users` is empty), and user create/lookup helpers.
- `database/queries.py` — expense CRUD and profile aggregates (`get_summary_stats`, `get_recent_transactions`, `get_category_breakdown`). Every function takes `user_id`; the date-range filter is shared through `_date_clause`.
- `templates/` extend `base.html`; per-page CSS is in `static/css/`, and JS is in `static/js/main.js`.
- Auth is session-based. CSRF is enforced globally by the `_check_csrf` `before_request` hook in `app.py`: every POST needs a `csrf_token` form field matching `session["csrf_token"]` (compared with `hmac`), or it gets a 400. Templates get the token via the `csrf_token()` Jinja global. When `app.config["TESTING"]` is set the check is skipped unless `CSRF_ENFORCE_IN_TESTING` is also set.

## Gotchas

- The database path is the module-level `DB_PATH` in `database/db.py`, which points at the root `spendly.db`. A second file, `database/spendly.db`, exists but is not the one the app uses.
- Tests redirect `db.DB_PATH` to a temp file **before** importing `app`, and re-assign it in each `setUpClass`, because test modules share the `database.db` module. Follow this pattern in new tests so the real database is never touched.
- Tests are `unittest`-style classes run by pytest.
- Every query must filter by `user_id`; ownership checks for edit and delete depend on it.
- The full test suite takes about 5 minutes (about 57s for `test_auth.py` and `test_security.py` alone). Run single files while iterating, and give long runs a generous timeout.
- `spendly-plugin/` is a packaged copy of the `.claude/` commands, agents and skills, so keep the two in sync. Its hooks are in `hooks/hooks.json`, which duplicates `.claude/Settings.json`. In the plugin the UI skill lives in `skills/spendly-ui-designer`, while `.claude/skills/frontend-design` still uses the old folder name.
- The hooks (black formatter on `.py` edits, and a guard that blocks destructive shell commands mentioning the database file, `.env`, `requirements.txt` or `migrations`) run via `python`. `black` is not in `requirements.txt`, so the formatter does nothing unless you `pip install black`. The guard is substring-based, so it can false-positive on any command whose text contains `rm ` plus a protected name, even inside a string or heredoc.
- `.claude/Settings.json` is capitalized, but Claude Code reads `settings.json`; that works on Windows only because the filesystem is case-insensitive.
