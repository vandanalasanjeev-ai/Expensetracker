# spendly-database SKILL.md Review Report

Date: 2026-12-04 · Subject: `.claude/skills/spendly-database/SKILL.md` · Method: each claim checked against `.claude/specs/01-database-setup.md`, `database/db.py`, `app.py`, `.gitignore`, and a real run of the skill (backup, init/seed, verify script).

## Summary

| Result | Count |
|---|---|
| Verified accurate | 11 |
| Accurate, with a caveat | 2 |
| Inaccurate | 0 |
| Gaps / improvements | 5 (3 fixed, 2 open) |

Overall status: **PASS.** The skill is correct and worked end to end. Gaps 1-3 were fixed on 2026-12-04; gaps 4-5 remain open and are about robustness, not correctness.

## Claim-by-claim status

| # | Claim in SKILL.md | Status | Evidence |
|---|---|---|---|
| 1 | Frontmatter has `name`, `description`, `disable-model-invocation: true` | ✅ Verified | Manual-only skill; invoked as `/spendly-database` |
| 2 | Database is root `spendly.db`, path built from `db.py` location | ✅ Verified | `DB_PATH` in `database/db.py:7-9` |
| 3 | `database/spendly.db` may also exist; report, don't delete | ✅ Verified | Exists, 0 bytes, reported and left alone |
| 4 | Backup one-liner works | ✅ Verified (after fix) | Created `spendly.db.20261204-000220.bak`. The original used a relative path (gap 1); it now uses `DB_PATH` and was re-run successfully |
| 5 | Schema matches spec and code | ✅ Verified | Identical to spec section 4 and `init_db()` (only whitespace differs: `users(id)` vs `users (id)`) |
| 6 | "Check later specs for schema changes" | ✅ Verified | No spec 02-09 contains `CREATE TABLE`, `ALTER TABLE` or `ADD COLUMN` |
| 7 | `get_db`, `init_db`, `seed_db` behave as described | ✅ Verified | `get_db` sets `Row` and the FK pragma; `init_db` is idempotent; `seed_db` returns early if users exist, then inserts in one commit |
| 8 | `app.py` calls `init_db()` and `seed_db()` in `app.app_context()` | ✅ Verified | `app.py:41-43` |
| 9 | Seed data table and total 346.24 | ✅ Verified | `SAMPLE_EXPENSES` matches row for row; DB reports 346.24 for the demo user |
| 10 | Demo password stored only as a hash | ✅ Verified | `generate_password_hash("demo123")` in `seed_db` |
| 11 | Valid categories list | ✅ Verified | Matches `EXPENSE_CATEGORIES` in `app.py:36-38` |
| 12 | `.gitignore` must contain `spendly.db` | ✅ Verified | Present at line 2 |
| 13 | Verify script and expected output | ✅ Verified (after fix) | Ran clean: integrity ok, no FK problems, tables and columns as expected. The unneeded "Start the app" step (gap 3) was replaced with a direct `init_db()`/`seed_db()` call |
| 14 | Parameterized queries, no ORM, no new packages | ✅ Verified | All SQL in `db.py` uses `?` placeholders |

## Gaps and suggested improvements

1. **[FIXED 2026-12-04] Backup command depends on the current folder.** Step 2 says to build paths from `db.py`, but the backup one-liner uses a bare `'spendly.db'`. Run from another folder, it silently creates a new empty `spendly.db` there. Fix applied: the command now derives the path from `database.db.DB_PATH` and the skill says to run it from the project root.
2. **[FIXED 2026-12-04] Backups are not git-ignored.** The skill says "do not commit backups", but `.gitignore` only has `spendly.db`. The `.bak` file showed up in `git status` as untracked, so one `git add .` would commit it. Fix applied: the skill rule now requires `*.bak` in `.gitignore`, and `*.bak` was added to the repo's `.gitignore`. Backups no longer appear in `git status`.
3. **[FIXED 2026-12-04] "Start the app" is heavier than needed.** `import app` already runs `init_db()` and `seed_db()`, and so does importing `database.db` and calling them directly. Starting the debug server on port 5001 adds nothing to the verification. Fix applied: the step now runs `init_db()` and `seed_db()` directly before the verify script.
4. **[OPEN] Backups pile up.** Every run adds a new `.bak` with no retention advice. Suggest keeping the latest few, or telling the user they may delete old ones.
5. **[OPEN] Duplicated source of truth.** Schema, seed table and rules are copied from spec 01. If the spec changes, the skill can drift. A short line saying "spec 01 wins on conflict, update this file" would help. Related: the seed dates use the *current month*, so the Step 05 tests that depend on them are date-sensitive, and the skill doesn't say so.

## Observations outside this file

- `.claude/skills/frontend-design/SKILL.md` has `name: spendly-ui-designer`, which doesn't match its folder name `frontend-design`. This may affect how it is listed or invoked.
- `.claude/skills/` is untracked, so neither skill is committed yet.
- `.gitignore` was modified (adds `*.bak`) and is not yet committed.

## Run result (for reference)

Integrity `ok`, FK problems `[]`, `users` 3 rows, `expenses` 15 rows, demo total 346.24. This is a database already in use, so counts differ from the fresh-seed values of 1 and 8, which the skill allows for.
