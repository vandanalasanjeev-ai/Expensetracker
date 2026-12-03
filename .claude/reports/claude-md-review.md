# CLAUDE.md Review Report (re-review)

Date: 2026-12-03 · Subject: `CLAUDE.md` (repo root, after the CSRF line was added) · Method: each claim checked against the code; `pytest` re-run.

## Summary

| Result | Count |
|---|---|
| Verified accurate | 16 |
| Accurate, not independently run | 1 |
| Inaccurate | 0 |
| Open gaps in the doc | 0 |
| Open items outside the doc | 2 |

Overall status: **PASS.** The gap from the first review (CSRF coverage not stated) is now closed.

## Claim-by-claim status

| # | Claim in CLAUDE.md | Status | Evidence |
|---|---|---|---|
| 1 | File begins with the required header | ✅ Verified | First lines match the mandated text |
| 2 | `pip install -r requirements.txt` | ✅ Verified | `requirements.txt` lists flask, werkzeug, pytest, pytest-flask |
| 3 | `python app.py` serves on port 5001, debug on | ⚠️ Accurate by code, not run | `app.py:352`; the server was not launched in this review |
| 4 | `pytest` runs all tests | ✅ Verified | 76 passed in 51.28 s |
| 5 | Single-file and `-k` commands | ✅ Verified (standard pytest) | Five test files under `tests/` |
| 6 | No lint command configured | ✅ Verified | No flake8, setup.cfg, pyproject, tox, pylint or ruff config |
| 7 | Demo login `demo@spendly.com` / `demo123`, seeded on first run | ✅ Verified | `seed_db()` seeds only when `users` is empty |
| 8 | `SECRET_KEY` env var with insecure default | ✅ Verified | `app.py:34` |
| 9 | Six slash commands in `.claude/commands/` | ✅ Verified | All six files present |
| 10 | `app.py` runs `init_db()` / `seed_db()` on import | ✅ Verified | `app.py:41-43` |
| 11 | `queries.py` functions take `user_id`; `_date_clause` shared | ✅ Verified | Function signatures checked |
| 12 | Registration CSRF uses `session["csrf_token"]` and `hmac` | ✅ Verified | `app.py:70-76` |
| 13 | Only `/register` validates CSRF; add/edit/delete do not | ✅ Verified | `csrf` appears only in the register code path in `app.py`; no CSRF field in `add_expense.html` or `edit_expense.html`. `/login` and `/expenses/<id>/delete` are also unprotected |
| 14 | Root `spendly.db` is the live DB; `database/spendly.db` unused | ✅ Verified | `DB_PATH` resolves to the project root; the `database/` copy is 0 bytes |
| 15 | Tests set `db.DB_PATH` to a temp file before importing `app` and again in `setUpClass` | ✅ Verified | All five test files do this |
| 16 | Tests are `unittest`-style | ✅ Verified | Two `unittest.TestCase` classes per file |
| 17 | Spec/plan/report folder layout | ⚠️ Accurate, with a naming caveat | Folders exist; root spec names are inconsistent (`Spec_02_Registration.prompt.md` vs `Spec_03_..._prompt.md`) |

## Open items outside the doc

1. **CSRF is missing on state-changing routes** (`/login`, add, edit, delete). The doc now says so; the code still needs fixing if this app will be exposed.
2. **Untracked files:** `CLAUDE.md` and this report are not committed. `Spec_genration_prompt.md` is byte-for-byte identical to `Spec_01_database_setup_prompt.md` and could be removed.

## Test run

`pytest -q` → 76 passed in 51.28 s (tests use temp databases by design).
