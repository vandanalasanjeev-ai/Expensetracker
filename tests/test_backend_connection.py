import os
import re
import sys
import tempfile
import unittest

PROJECT_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if PROJECT_ROOT not in sys.path:
    sys.path.insert(0, PROJECT_ROOT)

import database.db as db  # noqa: E402

# Point the database at a temp file before importing app, so the real
# spendly.db is never read or written by these tests.
_TEMP_DIR = tempfile.mkdtemp()
TEMP_DB = os.path.join(_TEMP_DIR, "test_spendly.db")
db.DB_PATH = TEMP_DB  # re-applied in each setUpClass, since other modules change it

import app as appmod  # noqa: E402
from database.queries import (  # noqa: E402
    get_category_breakdown,
    get_recent_transactions,
    get_summary_stats,
    get_user_by_id,
)

SEED_USER_ID = 1
SEED_EMAIL = "demo@spendly.com"
SEED_PASSWORD = "demo123"


def _new_user(name, email):
    return db.create_user(name, email, "password123")


class QueryHelperTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        db.DB_PATH = TEMP_DB
        db.init_db()
        db.seed_db()
        cls.empty_user_id = _new_user("Empty User", "empty@example.com")

    def test_get_user_by_id_valid(self):
        user = get_user_by_id(SEED_USER_ID)
        self.assertEqual(user["name"], "Demo User")
        self.assertEqual(user["email"], SEED_EMAIL)
        self.assertRegex(user["member_since"], r"^[A-Z][a-z]+ \d{4}$")

    def test_get_user_by_id_missing(self):
        self.assertIsNone(get_user_by_id(999999))

    def test_summary_stats_with_expenses(self):
        stats = get_summary_stats(SEED_USER_ID)
        self.assertEqual(stats["total_spent"], 346.24)
        self.assertEqual(stats["transaction_count"], 8)
        self.assertEqual(stats["top_category"], "Bills")

    def test_summary_stats_without_expenses(self):
        stats = get_summary_stats(self.empty_user_id)
        self.assertEqual(
            stats,
            {"total_spent": 0, "transaction_count": 0, "top_category": "—"},
        )

    def test_recent_transactions_newest_first(self):
        rows = get_recent_transactions(SEED_USER_ID)
        self.assertEqual(len(rows), 8)
        dates = [r["date"] for r in rows]
        self.assertEqual(dates, sorted(dates, reverse=True))
        for row in rows:
            self.assertEqual(set(row.keys()), {"id", "date", "description", "category", "amount"})

    def test_recent_transactions_respects_limit(self):
        self.assertEqual(len(get_recent_transactions(SEED_USER_ID, limit=3)), 3)

    def test_recent_transactions_without_expenses(self):
        self.assertEqual(get_recent_transactions(self.empty_user_id), [])

    def test_category_breakdown_sorted_and_sums_to_100(self):
        rows = get_category_breakdown(SEED_USER_ID)
        self.assertEqual(len(rows), 7)
        amounts = [r["amount"] for r in rows]
        self.assertEqual(amounts, sorted(amounts, reverse=True))
        for r in rows:
            self.assertIsInstance(r["pct"], int)
        self.assertEqual(sum(r["pct"] for r in rows), 100)
        self.assertEqual(rows[0]["name"], "Bills")

    def test_category_breakdown_without_expenses(self):
        self.assertEqual(get_category_breakdown(self.empty_user_id), [])


class ProfileRouteTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        db.DB_PATH = TEMP_DB
        db.init_db()
        db.seed_db()
        appmod.app.config["TESTING"] = True
        cls.client = appmod.app.test_client()

    def _login(self, email=SEED_EMAIL, password=SEED_PASSWORD):
        return self.client.post(
            "/login", data={"email": email, "password": password}
        )

    def test_logged_out_redirects_to_login(self):
        client = appmod.app.test_client()
        response = client.get("/profile")
        self.assertEqual(response.status_code, 302)
        self.assertTrue(response.headers["Location"].endswith("/login"))

    def test_logged_in_seed_user_page(self):
        self._login()
        response = self.client.get("/profile")
        self.assertEqual(response.status_code, 200)
        html = response.get_data(as_text=True)

        self.assertIn("Demo User", html)
        self.assertIn(SEED_EMAIL, html)
        self.assertIn("₹", html)
        self.assertIn("₹346.24", html)
        self.assertRegex(html, r'<span class="stat-value">8</span>')
        self.assertRegex(html, r'<span class="stat-value">Bills</span>')
        self.assertEqual(len(re.findall(r'class="category-row"', html)), 7)

    def test_transactions_newest_first(self):
        self._login()
        html = self.client.get("/profile").get_data(as_text=True)
        positions = [html.index(f"<td>{d}</td>") for d in [
            "2026-12-25", "2026-12-24", "2026-12-19", "2026-12-15",
            "2026-12-12", "2026-12-08", "2026-12-04", "2026-12-01",
        ]]
        self.assertEqual(positions, sorted(positions))

    def test_new_user_sees_zero_state(self):
        _new_user("Fresh User", "fresh@example.com")
        self._login("fresh@example.com", "password123")
        response = self.client.get("/profile")
        self.assertEqual(response.status_code, 200)
        html = response.get_data(as_text=True)
        self.assertIn("₹0.00", html)
        self.assertNotIn('class="category-row"', html)


if __name__ == "__main__":
    unittest.main()
