# Spec: Step 01 — Database Setup

## 1. Overview

- Step 1 replaces the stub in `database/db.py` with a working SQLite implementation
- This is the foundational step of Spendly: it creates the database file, defines the schema, and provides the connection helper every later feature uses
- Authentication, the profile page, and expense tracking all depend on it
- After this step the app starts with an initialised database containing one demo user and eight sample expenses

## 2. Depends on

- This is the first step — there are no prerequisites

## 3. Routes

- No new routes
- Existing placeholder routes in `app.py` remain unchanged

## 4. Database Schema

- Table A: `users`

| Column | SQLite type | Constraints |
|---|---|---|
| `id` | INTEGER | PRIMARY KEY, AUTOINCREMENT |
| `name` | TEXT | NOT NULL |
| `email` | TEXT | NOT NULL, UNIQUE |
| `password_hash` | TEXT | NOT NULL |
| `created_at` | TEXT | NOT NULL, DEFAULT `(datetime('now'))` — stored as UTC `YYYY-MM-DD HH:MM:SS` |

- Table B: `expenses`

| Column | SQLite type | Constraints |
|---|---|---|
| `id` | INTEGER | PRIMARY KEY, AUTOINCREMENT |
| `user_id` | INTEGER | NOT NULL, FOREIGN KEY → `users(id)` |
| `amount` | REAL | NOT NULL |
| `category` | TEXT | NOT NULL |
| `date` | TEXT | NOT NULL — must be in `YYYY-MM-DD` format |
| `description` | TEXT | Nullable |
| `created_at` | TEXT | NOT NULL, DEFAULT `(datetime('now'))` — stored as UTC `YYYY-MM-DD HH:MM:SS` |

- `expenses.date` must always be stored as `YYYY-MM-DD` so that text comparison and `BETWEEN` queries sort correctly

## 5. Functions to Implement (database/db.py)

- `get_db()`
  - Opens `spendly.db` in the project root
  - Sets `row_factory = sqlite3.Row`
  - Enables `PRAGMA foreign_keys = ON`
  - Returns the connection
- `init_db()`
  - Creates both tables with `CREATE TABLE IF NOT EXISTS`
  - Safe to call multiple times
- `seed_db()`
  - Checks whether the `users` table already has rows — if yes, returns early
  - Otherwise inserts one demo user:
    - Name: Demo User
    - Email: demo@spendly.com
    - Password: demo123, hashed via werkzeug
  - Inserts the 8 sample expenses below, all linked to the demo user
    - Dates use the current month's year and month, with the day numbers given, so every date is valid in any month:

| Day of month | Category | Amount | Description |
|---|---|---|---|
| 1 | Bills | 120.00 | Electricity bill |
| 4 | Food | 45.50 | Groceries |
| 8 | Transport | 18.40 | Metro card top-up |
| 12 | Health | 35.00 | Pharmacy |
| 15 | Entertainment | 27.99 | Streaming subscription |
| 19 | Shopping | 62.15 | Clothing |
| 24 | Other | 12.20 | Gift wrapping |
| 25 | Food | 25.00 | Restaurant lunch |

    - Amounts total 346.24, Bills is the largest single-category total, and all 7 categories are covered — these values match the Step 05 profile tests

## 6. Changes to app.py

- Import `get_db`, `init_db`, `seed_db` from `database.db`
- Call `init_db()` and `seed_db()` inside `app.app_context()` on startup
- The database must be ready before any route is served

## 7. Files to Change

- `database/db.py`
- `app.py`
- `.gitignore` — add a line `spendly.db` so the database file is never committed; this is the only file outside the two above, and it is required because the database filename is `spendly.db` (the existing entry excludes `expense_tracker.db`, which this app does not use)

## 8. Files to Create

- None

## 9. Dependencies

- No new pip packages
- Use `sqlite3` (standard library) and `werkzeug.security` (already installed)

## 10. Categories (Fixed List)

- Food
- Transport
- Bills
- Health
- Entertainment
- Shopping
- Other
- These are the only valid values

## 11. Rules for Implementation

- No ORM, no SQLAlchemy
- Parameterized queries only — never string formatting in SQL
- `PRAGMA foreign_keys = ON` on every connection
- Store `amount` as REAL, not INTEGER
- Hash passwords with `generate_password_hash` from `werkzeug.security`
- `seed_db()` must be idempotent (safe to call multiple times)
- Dates must always be `YYYY-MM-DD`
- `spendly.db` must be listed in `.gitignore`

## 12. Expected Behavior

- `get_db()`
  - Returns a working connection to `spendly.db`
  - Rows can be read by column name
  - Foreign key enforcement is active on the returned connection
- `init_db()`
  - Creates `users` and `expenses` if they do not exist
  - Leaves existing tables and data untouched on repeated calls
- `seed_db()`
  - On an empty database, inserts the demo user and 8 sample expenses
  - On a database that already has users, makes no changes
  - Stores only a hash for the demo password, never the plain text
- Database-level constraints must enforce:
  - `users.email` is unique
  - `users.name`, `users.email` and `users.password_hash` cannot be null
  - `expenses.user_id` must reference an existing user
  - `expenses.amount`, `expenses.category` and `expenses.date` cannot be null

## 13. Error Handling Expectations

- Duplicate email insert → UNIQUE constraint failure
- Expense with invalid `user_id` → foreign key constraint failure
- Invalid queries → raise clear errors for debugging

## 14. Definition of Done

- [ ] Database file created on app startup
- [ ] Both tables exist with correct schema and constraints
- [ ] Demo user exists with hashed password
- [ ] 8 sample expenses exist across all 7 categories
- [ ] No duplicate seed data on repeated runs
- [ ] App starts without errors
- [ ] Foreign key enforcement works
- [ ] All queries use parameterized SQL
- [ ] `spendly.db` is listed in `.gitignore` and does not appear in `git status`
