# Review Report: Step 01 — Database Setup

Reviewed against: `.claude/plan/01-database-setup.md` (and `.claude/specs/01-database-setup.md`)
Files reviewed: `database/db.py`, `app.py`, `.gitignore`

## Verdict
The implementation matches the plan. All plan steps are done and all verification checks passed. No blocking issues.

## Plan step compliance

| Plan item | Status | Notes |
|---|---|---|
| `DB_PATH` = `spendly.db` in project root | Done | Built from `abspath(__file__)`, so it does not depend on the working directory |
| `get_db()` row factory + `PRAGMA foreign_keys = ON` | Done | Verified `PRAGMA foreign_keys` returns 1 |
| `init_db()` creates `users` and `expenses` | Done | Matches spec columns, UNIQUE email, NOT NULLs, FK, `datetime('now')` defaults; `IF NOT EXISTS` makes it safe to repeat |
| `seed_db()` idempotent, demo user, 8 expenses | Done | Early return when `users` has rows; password hashed with `generate_password_hash`; dates are `YYYY-MM-DD` for the current month |
| Parameterized queries only | Done | No string formatting in SQL values |
| `app.py` imports and calls init/seed in `app_context()` | Done | Runs at import time, so the DB is ready before any route is served |
| `.gitignore` gets `spendly.db` | Done | File no longer appears in `git status` |
| Plan saved to `.claude/plan/01-database-setup.md` | Done | |

## Verification results
- Repeated `init_db()` and `seed_db()` calls: 1 user, 8 expenses.
- Amounts total 346.24; 7 distinct categories.
- Password stored as a scrypt hash, not plain text.
- Duplicate email raises `UNIQUE constraint failed: users.email`.
- Invalid `user_id` raises `FOREIGN KEY constraint failed`.
- `import app` succeeds.

## Observations (non-blocking)
1. **Unused import:** `get_db` is imported in `app.py` but not used yet. The spec asks for it, and later steps will use it.
2. **No DB-level validation of category or date format:** the spec lists the fixed categories and the `YYYY-MM-DD` rule, but its schema defines no `CHECK` constraints, so I did not add any. Enforce both in the route layer in later steps.
3. **Seed race window:** the check-then-insert in `seed_db()` is not atomic. If two processes start at once on an empty DB, both could seed. This is unlikely in a single-process dev app (the Flask debug reloader runs the module in two processes, but they start sequentially).
4. **`.gitignore` mismatch:** the existing entry ignores `.claude/plans/` (plural), but the plan lives in `.claude/plan/` (singular, as requested), so it is not ignored. Decide whether to commit it or add an ignore entry.
5. **Seed dates:** days are fixed (1–25), so seeded dates can be in the future if the app is first run early in the month. This is intended by the spec.

## Definition of Done (spec section 14)
- [x] Database file created on app startup
- [x] Both tables exist with correct schema and constraints
- [x] Demo user exists with hashed password
- [x] 8 sample expenses across all 7 categories
- [x] No duplicate seed data on repeated runs
- [x] App starts without errors (import verified; server not launched)
- [x] Foreign key enforcement works
- [x] All queries use parameterized SQL
- [x] `spendly.db` is in `.gitignore` and absent from `git status`
