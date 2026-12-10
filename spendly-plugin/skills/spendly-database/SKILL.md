---
name: spendly-database
description: Create, initialise, seed or verify the Spendly SQLite database file (spendly.db) as defined in spec 01. Use when the database is missing, empty or needs setting up, or when tables or sample data must be checked.
disable-model-invocation: true
---

# Spendly database

Create `spendly.db` for the Spendly expense tracker (Flask, `sqlite3`) and confirm it works.

## Before changing anything

1. Read `.claude/specs/01-database-setup.md`, `database/db.py` and `app.py`. Check later specs for schema changes. If code and specs disagree, show the difference and ask.
2. The database is `spendly.db` in the **project root**. Build the path from the location of `db.py`, not from the current folder. If `database/spendly.db` also exists, report it and do not delete it without permission.
3. If `spendly.db` exists, back it up. Run this from the project root; it takes the path from `database.db.DB_PATH`, so the backup lands next to the real database:

```bash
python -c "import sqlite3,time; from database.db import DB_PATH as p; s=sqlite3.connect(p); d=sqlite3.connect(p+'.'+time.strftime('%Y%m%d-%H%M%S')+'.bak'); s.backup(d); d.close(); s.close()"
```

Never delete the file, drop a table or overwrite rows unless the user explicitly asks. Backups must never be committed: `.gitignore` must contain `*.bak` (see Rules).

## Schema

```sql
CREATE TABLE IF NOT EXISTS users (
    id            INTEGER PRIMARY KEY AUTOINCREMENT,
    name          TEXT NOT NULL,
    email         TEXT NOT NULL UNIQUE,
    password_hash TEXT NOT NULL,
    created_at    TEXT NOT NULL DEFAULT (datetime('now'))
);

CREATE TABLE IF NOT EXISTS expenses (
    id          INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id     INTEGER NOT NULL,
    amount      REAL NOT NULL,
    category    TEXT NOT NULL,
    date        TEXT NOT NULL,
    description TEXT,
    created_at  TEXT NOT NULL DEFAULT (datetime('now')),
    FOREIGN KEY (user_id) REFERENCES users(id)
);
```

`IF NOT EXISTS` does not alter an existing table. If columns differ, explain the migration and ask first.

## Functions in `database/db.py`

Keep working code. Add only what is missing. Other functions already in the file stay.

- `get_db()`: open `spendly.db`, set `row_factory = sqlite3.Row`, run `PRAGMA foreign_keys = ON`, return the connection.
- `init_db()`: create both tables. Safe to call repeatedly.
- `seed_db()`: if `users` has any row, return. Otherwise insert the demo user and the 8 expenses in one transaction.

`app.py` imports all three and calls `init_db()` and `seed_db()` inside `app.app_context()` on startup.

## Seed data

Demo user: `Demo User`, `demo@spendly.com`, password `demo123`, stored only as a hash from `werkzeug.security.generate_password_hash`.

Dates use the current year and month with these days, formatted `YYYY-MM-DD`:

| Day | Category | Amount | Description |
|---|---|---|---|
| 1 | Bills | 120.00 | Electricity bill |
| 4 | Food | 45.50 | Groceries |
| 8 | Transport | 18.40 | Metro card top-up |
| 12 | Health | 35.00 | Pharmacy |
| 15 | Entertainment | 27.99 | Streaming subscription |
| 19 | Shopping | 62.15 | Clothing |
| 24 | Other | 12.20 | Gift wrapping |
| 25 | Food | 25.00 | Restaurant lunch |

The total is 346.24. The Step 05 profile tests depend on these values.

## Rules

- No ORM or SQLAlchemy, and no new packages.
- Parameterized queries only.
- The only valid categories are Food, Transport, Bills, Health, Entertainment, Shopping and Other.
- `.gitignore` must contain `spendly.db` and `*.bak`. Add any that is missing.

## Verify

Starting the server is not needed. From the project root, make sure the tables and seed data exist:

```bash
python -c "from database.db import init_db, seed_db; init_db(); seed_db()"
```

Then run this from the project root (save it as a temporary `.py` file):

```python
import sqlite3

con = sqlite3.connect("file:spendly.db?mode=ro", uri=True)
print("integrity:", con.execute("PRAGMA integrity_check").fetchone()[0])
print("foreign key problems:", con.execute("PRAGMA foreign_key_check").fetchall())
for table in ("users", "expenses"):
    print(table, "rows:", con.execute(f"SELECT COUNT(*) FROM {table}").fetchone()[0])
    print([c[1] for c in con.execute(f"PRAGMA table_info({table})")])
print("demo total:", con.execute(
    "SELECT ROUND(SUM(e.amount), 2) FROM expenses e JOIN users u ON u.id = e.user_id WHERE u.email = ?",
    ("demo@spendly.com",)).fetchone()[0])
con.close()
```

On a freshly seeded database expect 1 user, 8 expenses and a total of 346.24. A database already in use will differ, and may have no demo user. That is not an error.

Finally, report the file path, row counts and any backup made.
