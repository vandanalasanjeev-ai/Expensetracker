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
TEMP_DB = os.path.join(tempfile.mkdtemp(), "test_edit_expense.db")
db.DB_PATH = TEMP_DB  # re-applied in each setUpClass, since other modules change it

import app as appmod  # noqa: E402
from database.queries import get_expense_by_id, insert_expense, update_expense  # noqa: E402

OWNER_EMAIL = "owner@example.com"
OWNER_PASSWORD = "password123"
OTHER_EMAIL = "other@example.com"
OTHER_PASSWORD = "password456"


def _row(expense_id):
    conn = sqlite3.connect(TEMP_DB)
    try:
        return conn.execute(
            "SELECT user_id, amount, category, date, description FROM expenses WHERE id = ?",
            (expense_id,),
        ).fetchone()
    finally:
        conn.close()


def _user_id(email):
    conn = sqlite3.connect(TEMP_DB)
    try:
        return conn.execute("SELECT id FROM users WHERE email = ?", (email,)).fetchone()[0]
    finally:
        conn.close()


class EditExpenseHelperTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        db.DB_PATH = TEMP_DB
        db.init_db()
        db.seed_db()
        cls.owner_id = db.create_user("Helper Owner", "helper-owner@example.com", "password123")
        cls.other_id = db.create_user("Helper Other", "helper-other@example.com", "password123")
        cls.expense_id = insert_expense(cls.owner_id, 20.0, "Food", "2026-05-01", "Snack")

    def test_get_expense_by_id_for_owner(self):
        row = get_expense_by_id(self.expense_id, self.owner_id)
        self.assertIsNotNone(row)
        self.assertEqual(row["amount"], 20.0)
        self.assertEqual(row["category"], "Food")
        self.assertEqual(row["description"], "Snack")

    def test_get_expense_by_id_wrong_user_returns_none(self):
        self.assertIsNone(get_expense_by_id(self.expense_id, self.other_id))

    def test_get_expense_by_id_missing_returns_none(self):
        self.assertIsNone(get_expense_by_id(999999, self.owner_id))

    def test_update_expense_changes_amount(self):
        changed = update_expense(self.expense_id, self.owner_id, 99.0, "Food", "2026-05-01", "Snack")
        self.assertEqual(changed, 1)
        self.assertEqual(_row(self.expense_id)[1], 99.0)

    def test_update_expense_wrong_user_changes_nothing(self):
        before = _row(self.expense_id)
        changed = update_expense(self.expense_id, self.other_id, 1.0, "Bills", "2026-05-02", None)
        self.assertEqual(changed, 0)
        self.assertEqual(_row(self.expense_id), before)


class EditExpenseRouteTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        db.DB_PATH = TEMP_DB
        db.init_db()
        db.seed_db()
        appmod.app.config["TESTING"] = True
        db.create_user("Owner", OWNER_EMAIL, OWNER_PASSWORD)
        db.create_user("Other", OTHER_EMAIL, OTHER_PASSWORD)
        cls.owner_id = _user_id(OWNER_EMAIL)
        cls.other_id = _user_id(OTHER_EMAIL)
        cls.own_expense = insert_expense(cls.owner_id, 30.0, "Health", "2026-06-10", "Pharmacy")
        cls.other_expense = insert_expense(cls.other_id, 15.0, "Other", "2026-06-11", "Theirs")

    def setUp(self):
        self.client = appmod.app.test_client()
        # Reset the shared rows so every test starts from known values.
        update_expense(self.own_expense, self.owner_id, 30.0, "Health", "2026-06-10", "Pharmacy")

    def _login(self, email=OWNER_EMAIL, password=OWNER_PASSWORD):
        self.client.post("/login", data={"email": email, "password": password})

    def _valid(self, **overrides):
        data = {"amount": "42.5", "category": "Shopping", "date": "2026-06-12", "description": "Shoes"}
        data.update(overrides)
        return data

    def test_get_unauthenticated_redirects(self):
        response = self.client.get(f"/expenses/{self.own_expense}/edit")
        self.assertEqual(response.status_code, 302)
        self.assertTrue(response.headers["Location"].endswith("/login"))

    def test_post_unauthenticated_redirects(self):
        response = self.client.post(f"/expenses/{self.own_expense}/edit", data=self._valid())
        self.assertEqual(response.status_code, 302)
        self.assertTrue(response.headers["Location"].endswith("/login"))
        self.assertEqual(_row(self.own_expense)[1], 30.0)

    def test_get_own_expense_prefilled(self):
        self._login()
        response = self.client.get(f"/expenses/{self.own_expense}/edit")
        self.assertEqual(response.status_code, 200)
        html = response.get_data(as_text=True)
        self.assertIn('value="30.0"', html)
        self.assertIn('value="2026-06-10"', html)
        self.assertIn('value="Pharmacy"', html)
        self.assertIn('<option value="Health" selected>', html)

    def test_get_other_users_expense_is_404(self):
        self._login()
        self.assertEqual(self.client.get(f"/expenses/{self.other_expense}/edit").status_code, 404)

    def test_get_missing_expense_is_404(self):
        self._login()
        self.assertEqual(self.client.get("/expenses/999999/edit").status_code, 404)

    def test_post_valid_updates_and_redirects(self):
        self._login()
        response = self.client.post(f"/expenses/{self.own_expense}/edit", data=self._valid())
        self.assertEqual(response.status_code, 302)
        self.assertTrue(response.headers["Location"].endswith("/profile"))
        self.assertEqual(_row(self.own_expense), (self.owner_id, 42.5, "Shopping", "2026-06-12", "Shoes"))

    def test_post_other_users_expense_is_404_and_unchanged(self):
        self._login()
        before = _row(self.other_expense)
        response = self.client.post(f"/expenses/{self.other_expense}/edit", data=self._valid())
        self.assertEqual(response.status_code, 404)
        self.assertEqual(_row(self.other_expense), before)

    def assert_rejected(self, data, message):
        self._login()
        before = _row(self.own_expense)
        response = self.client.post(f"/expenses/{self.own_expense}/edit", data=data)
        self.assertEqual(response.status_code, 200)
        html = response.get_data(as_text=True)
        self.assertIn(message, html)
        self.assertEqual(_row(self.own_expense), before)
        return html

    def test_missing_amount(self):
        self.assert_rejected(self._valid(amount=""), "Amount must be a number.")

    def test_zero_amount(self):
        self.assert_rejected(self._valid(amount="0"), "Amount must be greater than 0.")

    def test_non_numeric_amount(self):
        self.assert_rejected(self._valid(amount="abc"), "Amount must be a number.")

    def test_invalid_category(self):
        self.assert_rejected(self._valid(category="Gambling"), "Please choose a valid category.")

    def test_invalid_date(self):
        self.assert_rejected(self._valid(date="not-a-date"), "Please enter a valid date.")

    def test_rejected_post_keeps_submitted_values(self):
        html = self.assert_rejected(self._valid(amount="", description="Keep this"), "Amount must be a number.")
        self.assertIn('value="Keep this"', html)
        self.assertIn('value="2026-06-12"', html)

    def test_post_without_description_saves_null(self):
        self._login()
        response = self.client.post(
            f"/expenses/{self.own_expense}/edit",
            data={"amount": "8", "category": "Bills", "date": "2026-06-13"},
        )
        self.assertEqual(response.status_code, 302)
        self.assertEqual(_row(self.own_expense)[4], None)


if __name__ == "__main__":
    unittest.main()
