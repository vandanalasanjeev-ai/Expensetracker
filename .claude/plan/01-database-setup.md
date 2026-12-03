# Plan: Step 01 — Database Setup

## Context
`database/db.py` was an empty stub. Spendly needs a SQLite layer (connection helper, schema, demo seed) before auth, profile and expense tracking can be built. Spec: `.claude/specs/01-database-setup.md`.

## Steps
1. `database/db.py` — stdlib `sqlite3` + `werkzeug.security.generate_password_hash`.
   - `DB_PATH` = `spendly.db` in project root.
   - `get_db()`: connect, `row_factory = sqlite3.Row`, `PRAGMA foreign_keys = ON`.
   - `init_db()`: `CREATE TABLE IF NOT EXISTS` for `users` and `expenses` per spec schema.
   - `seed_db()`: return early if `users` has rows; else insert demo user (`demo@spendly.com` / `demo123`, hashed) and 8 sample expenses dated in the current year/month as `YYYY-MM-DD`. Parameterized queries only.
2. `app.py` — import `get_db`, `init_db`, `seed_db`; call `init_db()` and `seed_db()` inside `app.app_context()` at startup.
3. `.gitignore` — add `spendly.db`.

## Verification
- `init_db()` then `seed_db()` twice: no errors, one user, eight expenses, amounts total 346.24, seven categories.
- Demo password stored as a hash, not plain text.
- Duplicate email and invalid `user_id` inserts raise `IntegrityError`.
- `python app.py` starts; `spendly.db` does not appear in `git status`.
