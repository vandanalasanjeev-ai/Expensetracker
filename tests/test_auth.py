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
TEMP_DB = os.path.join(tempfile.mkdtemp(), "test_auth.db")
db.DB_PATH = TEMP_DB  # re-applied in setUpClass, since other modules change it

import app as appmod  # noqa: E402

DEMO_EMAIL = "demo@spendly.com"
DEMO_PASSWORD = "demo123"
USER_EMAIL = "auth-user@example.com"
USER_PASSWORD = "password123"

REQUIRED_MSG = "All fields are required."
EMAIL_MSG = "Please enter a valid email address."
SHORT_PW_MSG = "Password must be at least 8 characters."
MISMATCH_MSG = "Passwords do not match."
DUPLICATE_MSG = "Email already registered."
LOGIN_FAIL_MSG = "Invalid email or password."


def _token(html):
    match = re.search(r'name="csrf_token" value="([^"]+)"', html)
    assert match, "Expected a hidden csrf_token input in the page"
    return match.group(1)


def _count_users(email=None):
    conn = db.get_db()
    try:
        if email is None:
            return conn.execute("SELECT COUNT(*) FROM users").fetchone()[0]
        return conn.execute(
            "SELECT COUNT(*) FROM users WHERE email = ?", (email,)
        ).fetchone()[0]
    finally:
        conn.close()


def _reset_users():
    """Remove every user except the seeded demo user."""
    conn = db.get_db()
    try:
        conn.execute("DELETE FROM expenses WHERE user_id IN "
                     "(SELECT id FROM users WHERE email != ?)", (DEMO_EMAIL,))
        conn.execute("DELETE FROM users WHERE email != ?", (DEMO_EMAIL,))
        conn.commit()
    finally:
        conn.close()


class _AuthBase(unittest.TestCase):
    enforce_csrf = False

    @classmethod
    def setUpClass(cls):
        db.DB_PATH = TEMP_DB
        db.init_db()
        db.seed_db()
        appmod.app.config["TESTING"] = True
        appmod.app.config["CSRF_ENFORCE_IN_TESTING"] = cls.enforce_csrf

    @classmethod
    def tearDownClass(cls):
        appmod.app.config["CSRF_ENFORCE_IN_TESTING"] = False

    def setUp(self):
        db.DB_PATH = TEMP_DB
        _reset_users()
        self.client = appmod.app.test_client()


class RegisterFormTests(_AuthBase):
    enforce_csrf = True

    def test_get_register_renders_form_with_hidden_csrf_token(self):
        resp = self.client.get("/register")
        self.assertEqual(resp.status_code, 200)
        html = resp.get_data(as_text=True)
        self.assertRegex(html, r'<input[^>]*type="hidden"[^>]*name="csrf_token"')
        self.assertTrue(_token(html))

    def test_get_register_stores_token_in_session(self):
        html = self.client.get("/register").get_data(as_text=True)
        with self.client.session_transaction() as sess:
            self.assertEqual(sess.get("csrf_token"), _token(html))


class RegisterTests(_AuthBase):
    enforce_csrf = True

    def _post(self, name="Test User", email=USER_EMAIL, password=USER_PASSWORD,
              confirm=None, token="auto"):
        if token == "auto":
            token = _token(self.client.get("/register").get_data(as_text=True))
        data = {
            "name": name,
            "email": email,
            "password": password,
            "confirm_password": password if confirm is None else confirm,
        }
        if token is not None:
            data["csrf_token"] = token
        return self.client.post("/register", data=data)

    # --- CSRF ---

    def test_register_without_token_returns_400_and_creates_no_user(self):
        self.client.get("/register")
        resp = self._post(token=None)
        self.assertEqual(resp.status_code, 400)
        self.assertEqual(_count_users(USER_EMAIL), 0)

    def test_register_with_wrong_token_returns_400_and_creates_no_user(self):
        self.client.get("/register")
        resp = self._post(token="not-the-real-token")
        self.assertEqual(resp.status_code, 400)
        self.assertEqual(_count_users(USER_EMAIL), 0)

    def test_register_with_token_but_no_session_token_returns_400(self):
        # A client that never loaded the form has no session csrf_token.
        resp = self._post(token="forged")
        self.assertEqual(resp.status_code, 400)
        self.assertEqual(_count_users(USER_EMAIL), 0)

    # --- Validation ---

    def test_register_missing_field_shows_required_error(self):
        cases = [
            {"name": ""},
            {"email": ""},
            {"password": "", "confirm": ""},
            {"confirm": ""},
            {"name": "   "},
        ]
        for kwargs in cases:
            with self.subTest(missing=kwargs):
                # confirm="" would be treated as "use password"; send explicitly.
                token = _token(self.client.get("/register").get_data(as_text=True))
                data = {
                    "name": "Test User",
                    "email": USER_EMAIL,
                    "password": USER_PASSWORD,
                    "confirm_password": USER_PASSWORD,
                    "csrf_token": token,
                }
                for key, value in kwargs.items():
                    data["confirm_password" if key == "confirm" else key] = value
                resp = self.client.post("/register", data=data)
                self.assertEqual(resp.status_code, 200)
                self.assertIn(REQUIRED_MSG, resp.get_data(as_text=True))
                self.assertEqual(_count_users(USER_EMAIL), 0)

    def test_register_invalid_email_shows_error(self):
        bad_emails = [
            "plainaddress",
            "user name@example.com",
            "user@example",
            "user@.com",
            "@example.com",
            "a" * 250 + "@x.com",
        ]
        for email in bad_emails:
            with self.subTest(email=email[:30]):
                resp = self._post(email=email)
                self.assertEqual(resp.status_code, 200)
                self.assertIn(EMAIL_MSG, resp.get_data(as_text=True))
                self.assertEqual(_count_users(email.strip().lower()), 0)

    def test_register_short_password_shows_error(self):
        resp = self._post(password="short12")  # 7 chars
        self.assertEqual(resp.status_code, 200)
        self.assertIn(SHORT_PW_MSG, resp.get_data(as_text=True))
        self.assertEqual(_count_users(USER_EMAIL), 0)

    def test_register_password_of_exactly_8_chars_is_accepted(self):
        resp = self._post(password="12345678")
        self.assertEqual(resp.status_code, 302)
        self.assertEqual(_count_users(USER_EMAIL), 1)

    def test_register_password_mismatch_shows_error(self):
        resp = self._post(password=USER_PASSWORD, confirm="different123")
        self.assertEqual(resp.status_code, 200)
        self.assertIn(MISMATCH_MSG, resp.get_data(as_text=True))
        self.assertEqual(_count_users(USER_EMAIL), 0)

    def test_register_duplicate_email_shows_error(self):
        self.assertEqual(self._post().status_code, 302)
        resp = self._post(name="Other")
        self.assertEqual(resp.status_code, 200)
        self.assertIn(DUPLICATE_MSG, resp.get_data(as_text=True))
        self.assertEqual(_count_users(USER_EMAIL), 1)

    def test_register_duplicate_email_is_case_insensitive(self):
        self.assertEqual(self._post().status_code, 302)
        resp = self._post(email=USER_EMAIL.upper())
        self.assertEqual(resp.status_code, 200)
        self.assertIn(DUPLICATE_MSG, resp.get_data(as_text=True))
        self.assertEqual(_count_users(USER_EMAIL), 1)

    def test_register_existing_demo_email_is_rejected(self):
        resp = self._post(email=DEMO_EMAIL)
        self.assertEqual(resp.status_code, 200)
        self.assertIn(DUPLICATE_MSG, resp.get_data(as_text=True))
        self.assertEqual(_count_users(DEMO_EMAIL), 1)

    # --- Success ---

    def test_register_success_redirects_to_login(self):
        resp = self._post()
        self.assertEqual(resp.status_code, 302)
        self.assertIn("/login", resp.headers["Location"])

    def test_register_success_stores_hashed_password(self):
        self._post()
        user = db.get_user_by_email(USER_EMAIL)
        self.assertIsNotNone(user, "User should exist after registering")
        self.assertNotEqual(user["password_hash"], USER_PASSWORD)
        self.assertNotIn(USER_PASSWORD, user["password_hash"])

    def test_register_success_trims_name(self):
        self._post(name="   Padded Name   ")
        user = db.get_user_by_email(USER_EMAIL)
        self.assertIsNotNone(user)
        self.assertEqual(user["name"], "Padded Name")

    def test_register_success_lowercases_and_strips_email(self):
        self._post(email="  Mixed.Case@Example.COM  ")
        self.assertEqual(_count_users("mixed.case@example.com"), 1)

    def test_register_does_not_log_user_in(self):
        self._post()
        with self.client.session_transaction() as sess:
            self.assertNotIn("user_id", sess)

    def test_register_sql_injection_in_name_is_stored_literally(self):
        payload = "Robert'); DROP TABLE users;--"
        resp = self._post(name=payload)
        self.assertEqual(resp.status_code, 302)
        user = db.get_user_by_email(USER_EMAIL)
        self.assertIsNotNone(user)
        self.assertEqual(user["name"], payload)
        self.assertGreaterEqual(_count_users(), 2)

    def test_registered_user_can_log_in(self):
        self._post()
        # CSRF is enforced in this class, so the login POST needs a token too.
        token = _token(self.client.get("/login").get_data(as_text=True))
        resp = self.client.post(
            "/login",
            data={"email": USER_EMAIL, "password": USER_PASSWORD, "csrf_token": token},
        )
        self.assertEqual(resp.status_code, 302)
        with self.client.session_transaction() as sess:
            self.assertIn("user_id", sess)


class LoginTests(_AuthBase):
    def setUp(self):
        super().setUp()
        db.create_user("Auth User", USER_EMAIL, USER_PASSWORD)

    def _login(self, email=USER_EMAIL, password=USER_PASSWORD):
        return self.client.post("/login", data={"email": email, "password": password})

    def test_get_login_renders_form(self):
        resp = self.client.get("/login")
        self.assertEqual(resp.status_code, 200)
        self.assertIn('name="email"', resp.get_data(as_text=True))
        self.assertIn('name="password"', resp.get_data(as_text=True))

    def test_login_success_redirects_and_sets_session(self):
        resp = self._login()
        self.assertEqual(resp.status_code, 302)
        with self.client.session_transaction() as sess:
            self.assertIn("user_id", sess)
            self.assertIn("user_name", sess)
            self.assertEqual(sess["user_name"], "Auth User")
            user = db.get_user_by_email(USER_EMAIL)
            self.assertEqual(sess["user_id"], user["id"])

    def test_login_email_is_case_insensitive(self):
        resp = self._login(email=USER_EMAIL.upper())
        self.assertEqual(resp.status_code, 302)
        with self.client.session_transaction() as sess:
            self.assertIn("user_id", sess)

    def test_login_email_surrounding_whitespace_is_ignored(self):
        resp = self._login(email="  " + USER_EMAIL + "  ")
        self.assertEqual(resp.status_code, 302)

    def test_login_invalid_credentials_show_error(self):
        cases = {
            "wrong password": (USER_EMAIL, "wrongpassword"),
            "unknown email": ("nobody@example.com", USER_PASSWORD),
            "empty email": ("", USER_PASSWORD),
            "empty password": (USER_EMAIL, ""),
            "both empty": ("", ""),
        }
        for label, (email, password) in cases.items():
            with self.subTest(case=label):
                client = appmod.app.test_client()
                resp = client.post(
                    "/login", data={"email": email, "password": password}
                )
                self.assertEqual(resp.status_code, 200)
                self.assertIn(LOGIN_FAIL_MSG, resp.get_data(as_text=True))
                with client.session_transaction() as sess:
                    self.assertNotIn("user_id", sess)

    def test_login_sql_injection_attempt_fails(self):
        resp = self._login(email="' OR '1'='1", password="' OR '1'='1")
        self.assertEqual(resp.status_code, 200)
        with self.client.session_transaction() as sess:
            self.assertNotIn("user_id", sess)

    def test_login_replaces_pre_login_session_data(self):
        self.client.get("/login")
        with self.client.session_transaction() as sess:
            sess["leftover"] = "planted"
        self._login()
        with self.client.session_transaction() as sess:
            self.assertNotIn("leftover", sess)
            self.assertIn("user_id", sess)


class LogoutTests(_AuthBase):
    def setUp(self):
        super().setUp()
        db.create_user("Auth User", USER_EMAIL, USER_PASSWORD)

    def _login(self):
        return self.client.post(
            "/login", data={"email": USER_EMAIL, "password": USER_PASSWORD}
        )

    def test_post_logout_clears_session_and_redirects(self):
        self._login()
        resp = self.client.post("/logout")
        self.assertEqual(resp.status_code, 302)
        with self.client.session_transaction() as sess:
            self.assertNotIn("user_id", sess)
            self.assertNotIn("user_name", sess)

    def test_get_logout_is_method_not_allowed(self):
        self._login()
        resp = self.client.get("/logout")
        self.assertEqual(resp.status_code, 405)
        with self.client.session_transaction() as sess:
            self.assertIn("user_id", sess, "GET /logout must not log the user out")

    def test_after_logout_protected_route_redirects_to_login(self):
        self._login()
        self.client.post("/logout")
        resp = self.client.get("/profile")
        self.assertEqual(resp.status_code, 302)
        self.assertIn("/login", resp.headers["Location"])


class ProtectedRouteTests(_AuthBase):
    def test_anonymous_access_redirects_to_login(self):
        for path in ("/profile", "/expenses/add"):
            with self.subTest(path=path):
                resp = self.client.get(path)
                self.assertEqual(resp.status_code, 302)
                self.assertIn("/login", resp.headers["Location"])

    def test_authenticated_access_is_allowed(self):
        self.client.post(
            "/login", data={"email": DEMO_EMAIL, "password": DEMO_PASSWORD}
        )
        for path in ("/profile", "/expenses/add"):
            with self.subTest(path=path):
                self.assertEqual(self.client.get(path).status_code, 200)


class SeedTests(_AuthBase):
    def test_seed_db_is_idempotent(self):
        db.seed_db()
        db.seed_db()
        self.assertEqual(_count_users(DEMO_EMAIL), 1)

    def test_demo_user_exists_after_seed(self):
        self.assertIsNotNone(db.get_user_by_email(DEMO_EMAIL))

    def test_demo_login_works(self):
        resp = self.client.post(
            "/login", data={"email": DEMO_EMAIL, "password": DEMO_PASSWORD}
        )
        self.assertEqual(resp.status_code, 302)
        with self.client.session_transaction() as sess:
            self.assertIn("user_id", sess)

    def test_demo_login_with_wrong_password_fails(self):
        resp = self.client.post(
            "/login", data={"email": DEMO_EMAIL, "password": "wrong"}
        )
        self.assertEqual(resp.status_code, 200)
        self.assertIn(LOGIN_FAIL_MSG, resp.get_data(as_text=True))


if __name__ == "__main__":
    unittest.main()
