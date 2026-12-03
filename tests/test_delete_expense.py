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
TEMP_DB = os.path.join(tempfile.mkdtemp(), "test_delete_expense.db")
db.DB_PATH = TEMP_DB  # re-applied in each setUpClass, since other modules change it

import app as appmod  # noqa: E402
from database.queries import delete_expense, insert_expense  # noqa: E402

OWNER_EMAIL = "del-owner@example.com"
OWNER_PASSWORD = "password123"
OTHER_EMAIL = "del-other@example.com"
OTHER_PASSWORD = "password456"


def _exists(expense_id):
    conn = sqlite3.connect(TEMP_DB)
    try:
        return conn.execute("SELECT 1 FROM expenses WHERE id = ?", (expense_id,)).fetchone() is not None
    finally:
        conn.close()


def _user_id(email):
    conn = sqlite3.connect(TEMP_DB)
    try:
        return conn.execute("SELECT id FROM users WHERE email = ?", (email,)).fetchone()[0]
    finally:
        conn.close()


class DeleteExpenseHelperTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        db.DB_PATH = TEMP_DB
        db.init_db()
        db.seed_db()
        cls.owner_id = db.create_user("Del Helper Owner", "del-helper-owner@example.com", "password123")
        cls.other_id = db.create_user("Del Helper Other", "del-helper-other@example.com", "password123")

    def test_delete_by_owner_removes_row(self):
        expense_id = insert_expense(self.owner_id, 5.0, "Food", "2026-07-01", None)
        self.assertEqual(delete_expense(expense_id, self.owner_id), 1)
        self.assertFalse(_exists(expense_id))

    def test_delete_by_wrong_user_removes_nothing(self):
        expense_id = insert_expense(self.owner_id, 6.0, "Food", "2026-07-02", None)
        self.assertEqual(delete_expense(expense_id, self.other_id), 0)
        self.assertTrue(_exists(expense_id))

    def test_delete_missing_expense_is_a_no_op(self):
        self.assertEqual(delete_expense(999999, self.owner_id), 0)


class DeleteExpenseRouteTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        db.DB_PATH = TEMP_DB
        db.init_db()
        db.seed_db()
        appmod.app.config["TESTING"] = True
        db.create_user("Del Owner", OWNER_EMAIL, OWNER_PASSWORD)
        db.create_user("Del Other", OTHER_EMAIL, OTHER_PASSWORD)
        cls.owner_id = _user_id(OWNER_EMAIL)
        cls.other_id = _user_id(OTHER_EMAIL)

    def setUp(self):
        self.client = appmod.app.test_client()
        # Fresh rows for every test, since most tests delete them.
        self.own_expense = insert_expense(self.owner_id, 30.0, "Health", "2026-08-10", "Pharmacy")
        self.other_expense = insert_expense(self.other_id, 15.0, "Other", "2026-08-11", "Theirs")

    def _login(self, user_id=None):
        # Set the session directly: a form login runs a slow scrypt hash on every test.
        with self.client.session_transaction() as s:
            s["user_id"] = user_id or self.owner_id
            s["user_name"] = "Del Owner"

    def test_post_unauthenticated_redirects(self):
        response = self.client.post(f"/expenses/{self.own_expense}/delete")
        self.assertEqual(response.status_code, 302)
        self.assertTrue(response.headers["Location"].endswith("/login"))
        self.assertTrue(_exists(self.own_expense))

    def test_post_own_expense_deletes_and_redirects(self):
        self._login()
        response = self.client.post(f"/expenses/{self.own_expense}/delete")
        self.assertEqual(response.status_code, 302)
        self.assertTrue(response.headers["Location"].endswith("/profile"))
        self.assertFalse(_exists(self.own_expense))

    def test_post_other_users_expense_is_404_and_kept(self):
        self._login()
        response = self.client.post(f"/expenses/{self.other_expense}/delete")
        self.assertEqual(response.status_code, 404)
        self.assertTrue(_exists(self.other_expense))

    def test_post_missing_expense_is_404(self):
        self._login()
        self.assertEqual(self.client.post("/expenses/999999/delete").status_code, 404)

    def test_get_returns_405(self):
        self._login()
        self.assertEqual(self.client.get(f"/expenses/{self.own_expense}/delete").status_code, 405)
        self.assertTrue(_exists(self.own_expense))

    def test_get_405_for_logged_out_user_too(self):
        self.assertEqual(self.client.get(f"/expenses/{self.own_expense}/delete").status_code, 405)

    def test_profile_has_delete_form_per_row(self):
        self._login()
        html = self.client.get("/profile").get_data(as_text=True)
        self.assertIn(f'action="/expenses/{self.own_expense}/delete"', html)
        self.assertIn("onsubmit=\"return confirm('Delete this expense?')\"", html)
        self.assertIn('style="display:inline"', html)
        self.assertIn('class="btn-delete"', html)
        self.assertIn(f'href="/expenses/{self.own_expense}/edit"', html)


if __name__ == "__main__":
    unittest.main()
