import os
import re
import sys
import tempfile
import unittest

PROJECT_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if PROJECT_ROOT not in sys.path:
    sys.path.insert(0, PROJECT_ROOT)

import database.db as db  # noqa: E402

# Use a temp database before importing app, so the real spendly.db is untouched.
TEMP_DB = os.path.join(tempfile.mkdtemp(), "test_security.db")
db.DB_PATH = TEMP_DB  # re-applied in setUpClass, since other modules change it

import app as appmod  # noqa: E402

EMAIL = "sec-user@example.com"
PASSWORD = "password123"


def _token(html):
    return re.search(r'name="csrf_token" value="([^"]+)"', html).group(1)


class SecurityTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        db.DB_PATH = TEMP_DB
        db.init_db()
        db.seed_db()
        db.create_user("Sec User", EMAIL, PASSWORD)
        appmod.app.config["TESTING"] = True
        appmod.app.config["CSRF_ENFORCE_IN_TESTING"] = True

    @classmethod
    def tearDownClass(cls):
        appmod.app.config["CSRF_ENFORCE_IN_TESTING"] = False

    def setUp(self):
        self.client = appmod.app.test_client()

    def _login(self):
        token = _token(self.client.get("/login").get_data(as_text=True))
        return self.client.post(
            "/login", data={"email": EMAIL, "password": PASSWORD, "csrf_token": token}
        )

    def test_login_without_token_is_rejected(self):
        resp = self.client.post("/login", data={"email": EMAIL, "password": PASSWORD})
        self.assertEqual(resp.status_code, 400)

    def test_login_with_token_succeeds(self):
        self.assertEqual(self._login().status_code, 302)
        with self.client.session_transaction() as sess:
            self.assertIn("user_id", sess)

    def test_login_replaces_pre_login_session(self):
        self.client.get("/login")
        with self.client.session_transaction() as sess:
            sess["leftover"] = "attacker-planted"
        self._login()
        with self.client.session_transaction() as sess:
            self.assertNotIn("leftover", sess)

    def test_add_expense_requires_token(self):
        self._login()
        resp = self.client.post(
            "/expenses/add",
            data={"amount": "5", "category": "Food", "date": "2024-01-01"},
        )
        self.assertEqual(resp.status_code, 400)

    def test_add_expense_with_token(self):
        self._login()
        token = _token(self.client.get("/expenses/add").get_data(as_text=True))
        resp = self.client.post(
            "/expenses/add",
            data={"amount": "5", "category": "Food", "date": "2024-01-01", "csrf_token": token},
        )
        self.assertEqual(resp.status_code, 302)

    def test_delete_without_token_is_rejected(self):
        self._login()
        self.assertEqual(self.client.post("/expenses/1/delete").status_code, 400)

    def test_wrong_token_is_rejected(self):
        self._login()
        resp = self.client.post("/expenses/1/delete", data={"csrf_token": "nope"})
        self.assertEqual(resp.status_code, 400)

    def test_logout_is_post_only(self):
        self._login()
        self.assertEqual(self.client.get("/logout").status_code, 405)
        self.assertEqual(self.client.post("/logout").status_code, 400)
        token = _token(self.client.get("/profile").get_data(as_text=True))
        resp = self.client.post("/logout", data={"csrf_token": token})
        self.assertEqual(resp.status_code, 302)
        with self.client.session_transaction() as sess:
            self.assertNotIn("user_id", sess)

    def test_session_cookie_flags(self):
        resp = self._login()
        cookie = resp.headers.get("Set-Cookie", "")
        self.assertIn("HttpOnly", cookie)
        self.assertIn("SameSite=Lax", cookie)

    def test_secret_key_is_not_the_old_default(self):
        self.assertNotEqual(appmod.app.secret_key, "dev-only-change-me")


if __name__ == "__main__":
    unittest.main()
