import os
import sqlite3
import sys
import tempfile
import unittest

PROJECT_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if PROJECT_ROOT not in sys.path:
    sys.path.insert(0, PROJECT_ROOT)

import database.db as db  # noqa: E402

# Use a temp database before importing app, so the real spendly.db is untouched.
TEMP_DB = os.path.join(tempfile.mkdtemp(), "test_add_expense.db")
db.DB_PATH = TEMP_DB  # re-applied in each setUpClass, since other modules change it

import app as appmod  # noqa: E402
from database.queries import insert_expense  # noqa: E402

CATEGORIES = ["Food", "Transport", "Bills", "Health", "Entertainment", "Shopping", "Other"]
ADDER_EMAIL = "adder@example.com"
ADDER_PASSWORD = "password123"


def _expense_rows(user_id):
    conn = sqlite3.connect(TEMP_DB)
    try:
        return conn.execute(
            "SELECT amount, category, date, description FROM expenses WHERE user_id = ? ORDER BY id",
            (user_id,),
        ).fetchall()
    finally:
        conn.close()


class InsertExpenseTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        db.DB_PATH = TEMP_DB
        db.init_db()
        db.seed_db()
        cls.user_id = db.create_user("Insert Tester", "inserter@example.com", "password123")

    def test_insert_with_description(self):
        new_id = insert_expense(self.user_id, 50.0, "Food", "2026-03-20", "Lunch")
        self.assertIsInstance(new_id, int)
        rows = [r for r in _expense_rows(self.user_id) if r[2] == "2026-03-20"]
        self.assertEqual(rows, [(50.0, "Food", "2026-03-20", "Lunch")])

    def test_insert_without_description_stores_null(self):
        insert_expense(self.user_id, 12.5, "Other", "2026-03-21", None)
        rows = [r for r in _expense_rows(self.user_id) if r[2] == "2026-03-21"]
        self.assertEqual(rows, [(12.5, "Other", "2026-03-21", None)])


class AddExpenseRouteTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        db.DB_PATH = TEMP_DB
        db.init_db()
        db.seed_db()
        appmod.app.config["TESTING"] = True
        db.create_user("Adder", ADDER_EMAIL, ADDER_PASSWORD)
        conn = sqlite3.connect(TEMP_DB)
        cls.user_id = conn.execute("SELECT id FROM users WHERE email = ?", (ADDER_EMAIL,)).fetchone()[0]
        conn.close()

    def setUp(self):
        self.client = appmod.app.test_client()

    def _login(self):
        self.client.post("/login", data={"email": ADDER_EMAIL, "password": ADDER_PASSWORD})

    def _valid(self, **overrides):
        data = {"amount": "50.0", "category": "Food", "date": "2026-03-20", "description": "Lunch"}
        data.update(overrides)
        return data

    def test_get_unauthenticated_redirects(self):
        response = self.client.get("/expenses/add")
        self.assertEqual(response.status_code, 302)
        self.assertTrue(response.headers["Location"].endswith("/login"))

    def test_post_unauthenticated_redirects(self):
        response = self.client.post("/expenses/add", data=self._valid())
        self.assertEqual(response.status_code, 302)
        self.assertTrue(response.headers["Location"].endswith("/login"))

    def test_get_authenticated_shows_form_with_seven_categories(self):
        self._login()
        response = self.client.get("/expenses/add")
        self.assertEqual(response.status_code, 200)
        html = response.get_data(as_text=True)
        self.assertIn('method="POST"', html)
        self.assertIn('<select id="category"', html)
        for cat in CATEGORIES:
            self.assertIn(f'value="{cat}"', html)

    def test_get_defaults_date_to_today(self):
        from datetime import date
        self._login()
        html = self.client.get("/expenses/add").get_data(as_text=True)
        self.assertIn(f'value="{date.today().isoformat()}"', html)

    def test_valid_post_inserts_and_redirects_to_profile(self):
        self._login()
        before = len(_expense_rows(self.user_id))
        response = self.client.post("/expenses/add", data=self._valid(date="2026-04-02", description="Dinner"))
        self.assertEqual(response.status_code, 302)
        self.assertTrue(response.headers["Location"].endswith("/profile"))
        rows = _expense_rows(self.user_id)
        self.assertEqual(len(rows), before + 1)
        self.assertEqual(rows[-1], (50.0, "Food", "2026-04-02", "Dinner"))

    def test_no_description_saves_null(self):
        self._login()
        response = self.client.post("/expenses/add", data={"amount": "9", "category": "Health", "date": "2026-04-03"})
        self.assertEqual(response.status_code, 302)
        self.assertEqual(_expense_rows(self.user_id)[-1], (9.0, "Health", "2026-04-03", None))

    def assert_rejected(self, data, message):
        self._login()
        before = len(_expense_rows(self.user_id))
        response = self.client.post("/expenses/add", data=data)
        self.assertEqual(response.status_code, 200)
        html = response.get_data(as_text=True)
        self.assertIn(message, html)
        self.assertEqual(len(_expense_rows(self.user_id)), before)
        return html

    def test_missing_amount(self):
        self.assert_rejected(self._valid(amount=""), "Amount must be a number.")

    def test_zero_amount(self):
        self.assert_rejected(self._valid(amount="0"), "Amount must be greater than 0.")

    def test_negative_amount(self):
        self.assert_rejected(self._valid(amount="-5"), "Amount must be greater than 0.")

    def test_non_numeric_amount(self):
        self.assert_rejected(self._valid(amount="abc"), "Amount must be a number.")

    def test_non_finite_amount(self):
        self.assert_rejected(self._valid(amount="inf"), "Amount must be greater than 0.")

    def test_invalid_category(self):
        self.assert_rejected(self._valid(category="Gambling"), "Please choose a valid category.")

    def test_invalid_date(self):
        self.assert_rejected(self._valid(date="2026-02-30"), "Please enter a valid date.")

    def test_description_too_long(self):
        self.assert_rejected(self._valid(description="x" * 201), "Description must be 200 characters or fewer.")

    def test_description_exactly_200_accepted(self):
        self._login()
        response = self.client.post("/expenses/add", data=self._valid(description="y" * 200, date="2026-04-04"))
        self.assertEqual(response.status_code, 302)

    def test_failed_post_keeps_submitted_date(self):
        html = self.assert_rejected(self._valid(amount="", date="2026-03-20"), "Amount must be a number.")
        self.assertIn('value="2026-03-20"', html)

    def test_failed_post_keeps_other_values(self):
        html = self.assert_rejected(self._valid(amount="", description="Keep me"), "Amount must be a number.")
        self.assertIn('value="Keep me"', html)
        self.assertIn('<option value="Food" selected>', html)


if __name__ == "__main__":
    unittest.main()
