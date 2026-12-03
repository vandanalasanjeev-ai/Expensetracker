import calendar
import os
import re
import sys
import tempfile
import unittest
from datetime import date

PROJECT_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if PROJECT_ROOT not in sys.path:
    sys.path.insert(0, PROJECT_ROOT)

import database.db as db  # noqa: E402

# Use a temp database before importing app, so the real spendly.db is untouched.
TEMP_DB = os.path.join(tempfile.mkdtemp(), "test_date_filter.db")
db.DB_PATH = TEMP_DB  # re-applied in each setUpClass, since other modules change it

import app as appmod  # noqa: E402
from database.queries import (  # noqa: E402
    get_category_breakdown,
    get_recent_transactions,
    get_summary_stats,
)

SEED_USER_ID = 1
SEED_EMAIL = "demo@spendly.com"
SEED_PASSWORD = "demo123"
ERROR_MSG = "Start date must be before end date."


class DateFilterHelperTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        db.DB_PATH = TEMP_DB
        db.init_db()
        db.seed_db()
        cls.empty_user_id = db.create_user("Nobody", "nobody@example.com", "password123")

    def test_no_range_matches_unfiltered(self):
        stats = get_summary_stats(SEED_USER_ID)
        self.assertEqual(stats["total_spent"], 346.24)
        self.assertEqual(stats["transaction_count"], 8)

    def test_summary_stats_narrowed(self):
        # Dec 1, Dec 4 and Dec 8 fall in the range: 120.00 + 45.50 + 18.40
        stats = get_summary_stats(SEED_USER_ID, "2026-12-01", "2026-12-10")
        self.assertEqual(stats["total_spent"], 183.90)
        self.assertEqual(stats["transaction_count"], 3)
        self.assertEqual(stats["top_category"], "Bills")

    def test_recent_transactions_narrowed_and_ordered(self):
        rows = get_recent_transactions(SEED_USER_ID, date_from="2026-12-12", date_to="2026-12-19")
        self.assertEqual([r["date"] for r in rows], ["2026-12-19", "2026-12-15", "2026-12-12"])

    def test_category_breakdown_narrowed_sums_to_100(self):
        rows = get_category_breakdown(SEED_USER_ID, "2026-12-01", "2026-12-10")
        self.assertEqual([r["name"] for r in rows], ["Bills", "Food", "Transport"])
        self.assertEqual(sum(r["pct"] for r in rows), 100)

    def test_empty_range_returns_zeros_and_empty_lists(self):
        stats = get_summary_stats(SEED_USER_ID, "2000-01-01", "2000-01-31")
        self.assertEqual(stats, {"total_spent": 0, "transaction_count": 0, "top_category": "—"})
        self.assertEqual(get_recent_transactions(SEED_USER_ID, date_from="2000-01-01", date_to="2000-01-31"), [])
        self.assertEqual(get_category_breakdown(SEED_USER_ID, "2000-01-01", "2000-01-31"), [])

    def test_one_bound_alone_is_ignored(self):
        stats = get_summary_stats(SEED_USER_ID, date_from="2026-12-10")
        self.assertEqual(stats["transaction_count"], 8)

    def test_new_user_with_range_sees_zero_state(self):
        stats = get_summary_stats(self.empty_user_id, "2026-12-01", "2026-12-31")
        self.assertEqual(stats["total_spent"], 0)
        self.assertEqual(get_category_breakdown(self.empty_user_id, "2026-12-01", "2026-12-31"), [])


class DateFilterRouteTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        db.DB_PATH = TEMP_DB
        db.init_db()
        db.seed_db()
        appmod.app.config["TESTING"] = True

    def setUp(self):
        self.client = appmod.app.test_client()
        self.client.post("/login", data={"email": SEED_EMAIL, "password": SEED_PASSWORD})

    def _rows(self, html):
        return len(re.findall(r"<tr>\s*<td>", html))

    def test_no_params_shows_all_time(self):
        response = self.client.get("/profile")
        html = response.get_data(as_text=True)
        self.assertEqual(response.status_code, 200)
        self.assertEqual(self._rows(html), 8)
        self.assertIn('class="preset-btn active">All Time</a>', html)

    def test_custom_range_filters_all_sections(self):
        html = self.client.get("/profile?date_from=2026-12-10&date_to=2026-12-20").get_data(as_text=True)
        self.assertEqual(self._rows(html), 3)  # Dec 12, Dec 15 and Dec 19
        self.assertIn("₹", html)
        self.assertNotIn("2026-12-25", html)
        self.assertNotIn("2026-12-08", html)

    def test_custom_range_is_highlighted(self):
        html = self.client.get("/profile?date_from=2026-12-10&date_to=2026-12-20").get_data(as_text=True)
        self.assertIn('class="custom-range active"', html)

    def test_reversed_range_flashes_and_falls_back(self):
        html = self.client.get("/profile?date_from=2026-12-20&date_to=2026-12-10").get_data(as_text=True)
        self.assertIn(ERROR_MSG, html)
        self.assertEqual(self._rows(html), 8)

    def test_malformed_date_falls_back_silently(self):
        response = self.client.get("/profile?date_from=not-a-date&date_to=2026-12-10")
        html = response.get_data(as_text=True)
        self.assertEqual(response.status_code, 200)
        self.assertEqual(self._rows(html), 8)
        self.assertNotIn(ERROR_MSG, html)

    def test_single_bound_falls_back(self):
        html = self.client.get("/profile?date_from=2026-12-10").get_data(as_text=True)
        self.assertEqual(self._rows(html), 8)

    def test_this_month_preset_is_active_for_its_range(self):
        today = date.today()
        last_day = calendar.monthrange(today.year, today.month)[1]
        url = f"/profile?date_from={today.replace(day=1).isoformat()}&date_to={today.replace(day=last_day).isoformat()}"
        html = self.client.get(url).get_data(as_text=True)
        self.assertIn('class="preset-btn active">This Month</a>', html)
        self.assertNotIn('class="preset-btn active">All Time</a>', html)

    def test_empty_range_shows_zero_state(self):
        html = self.client.get("/profile?date_from=2000-01-01&date_to=2000-01-31").get_data(as_text=True)
        self.assertIn("₹0.00", html)
        self.assertNotIn('class="category-row"', html)


if __name__ == "__main__":
    unittest.main()
