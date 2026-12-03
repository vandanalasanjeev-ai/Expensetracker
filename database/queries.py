from datetime import datetime

from database.db import get_db


def _date_clause(date_from, date_to):
    """Return an extra SQL fragment and its parameters for an optional date range.

    Both bounds must be given for the filter to apply; otherwise the clause is empty.
    """
    if date_from and date_to:
        return " AND date BETWEEN ? AND ?", (date_from, date_to)
    return "", ()


def insert_expense(user_id, amount, category, date, description):
    """Insert an expense for a user and return its new id."""
    conn = get_db()
    try:
        cursor = conn.execute(
            "INSERT INTO expenses (user_id, amount, category, date, description) "
            "VALUES (?, ?, ?, ?, ?)",
            (user_id, amount, category, date, description),
        )
        conn.commit()
        return cursor.lastrowid
    finally:
        conn.close()


def get_expense_by_id(expense_id, user_id):
    """Return one expense if it belongs to user_id, otherwise None."""
    conn = get_db()
    try:
        return conn.execute(
            "SELECT id, amount, category, date, description FROM expenses "
            "WHERE id = ? AND user_id = ?",
            (expense_id, user_id),
        ).fetchone()
    finally:
        conn.close()


def update_expense(expense_id, user_id, amount, category, date, description):
    """Update an expense owned by user_id. Returns the number of rows changed."""
    conn = get_db()
    try:
        cursor = conn.execute(
            "UPDATE expenses SET amount = ?, category = ?, date = ?, description = ? "
            "WHERE id = ? AND user_id = ?",
            (amount, category, date, description, expense_id, user_id),
        )
        conn.commit()
        return cursor.rowcount
    finally:
        conn.close()


def delete_expense(expense_id, user_id):
    """Delete an expense owned by user_id. Returns the number of rows removed."""
    conn = get_db()
    try:
        cursor = conn.execute(
            "DELETE FROM expenses WHERE id = ? AND user_id = ?",
            (expense_id, user_id),
        )
        conn.commit()
        return cursor.rowcount
    finally:
        conn.close()


def get_user_by_id(user_id):
    """Return name, email and member_since for a user, or None if missing."""
    conn = get_db()
    try:
        row = conn.execute(
            "SELECT name, email, created_at FROM users WHERE id = ?", (user_id,)
        ).fetchone()
    finally:
        conn.close()

    if row is None:
        return None

    created = datetime.strptime(row["created_at"], "%Y-%m-%d %H:%M:%S")
    return {
        "name": row["name"],
        "email": row["email"],
        "member_since": created.strftime("%B %Y"),
    }


def get_summary_stats(user_id, date_from=None, date_to=None):
    """Return total_spent, transaction_count and top_category for a user."""
    extra, extra_params = _date_clause(date_from, date_to)
    conn = get_db()
    try:
        totals = conn.execute(
            "SELECT COALESCE(SUM(amount), 0) AS total, COUNT(*) AS n "
            "FROM expenses WHERE user_id = ?" + extra,
            (user_id, *extra_params),
        ).fetchone()

        top = conn.execute(
            "SELECT category FROM expenses WHERE user_id = ?" + extra + " "
            "GROUP BY category ORDER BY SUM(amount) DESC, category ASC LIMIT 1",
            (user_id, *extra_params),
        ).fetchone()
    finally:
        conn.close()

    return {
        "total_spent": round(totals["total"], 2),
        "transaction_count": totals["n"],
        "top_category": top["category"] if top else "—",
    }


def get_recent_transactions(user_id, limit=10, date_from=None, date_to=None):
    """Return the user's most recent expenses, newest first."""
    extra, extra_params = _date_clause(date_from, date_to)
    conn = get_db()
    try:
        rows = conn.execute(
            "SELECT id, date, description, category, amount FROM expenses "
            "WHERE user_id = ?" + extra + " ORDER BY date DESC, id DESC LIMIT ?",
            (user_id, *extra_params, limit),
        ).fetchall()
    finally:
        conn.close()

    return [dict(row) for row in rows]


def get_category_breakdown(user_id, date_from=None, date_to=None):
    """Return per-category totals with integer percentages summing to 100."""
    extra, extra_params = _date_clause(date_from, date_to)
    conn = get_db()
    try:
        rows = conn.execute(
            "SELECT category AS name, SUM(amount) AS amount FROM expenses "
            "WHERE user_id = ?" + extra + " "
            "GROUP BY category ORDER BY amount DESC, name ASC",
            (user_id, *extra_params),
        ).fetchall()
    finally:
        conn.close()

    categories = [{"name": r["name"], "amount": round(r["amount"], 2)} for r in rows]
    total = sum(c["amount"] for c in categories)
    if not categories or total == 0:
        return []

    for c in categories:
        c["pct"] = round(c["amount"] / total * 100)

    # Give any rounding remainder to the largest category so the total is 100.
    remainder = 100 - sum(c["pct"] for c in categories)
    categories[0]["pct"] += remainder

    return categories
