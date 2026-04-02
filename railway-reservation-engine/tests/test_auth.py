"""Unit tests for AuthService and auth routes.

Requirements: 1.1 – 1.7
"""

import pytest

from app.extensions import db
from app.services.auth_service import AuthService


# ---------------------------------------------------------------------------
# AuthService unit tests
# ---------------------------------------------------------------------------

class TestRegisterUser:
    def test_register_success_creates_user(self, app):
        """Registering with valid data inserts a user row."""
        with app.app_context():
            user_id = AuthService.register_user(
                "Alice Smith", "alice@example.com", "9876543210", "SecurePass1!"
            )
            assert isinstance(user_id, int)
            assert user_id > 0

            row = db.session.execute(
                db.text("SELECT email, role FROM users WHERE user_id = :uid"),
                {"uid": user_id},
            ).mappings().fetchone()
            assert row is not None
            assert row["email"] == "alice@example.com"
            assert row["role"] == "passenger"

    def test_duplicate_email_raises_value_error(self, app):
        """Registering the same email twice raises a descriptive ValueError."""
        with app.app_context():
            AuthService.register_user(
                "Bob Jones", "bob@example.com", "1234567890", "Password1!"
            )
            with pytest.raises(ValueError, match="bob@example.com"):
                AuthService.register_user(
                    "Bob Jones 2", "bob@example.com", "0987654321", "Password2!"
                )

    def test_duplicate_email_leaves_only_one_record(self, app):
        """After a duplicate-email error, exactly one user exists for that email."""
        with app.app_context():
            AuthService.register_user(
                "Carol White", "carol@example.com", "1111111111", "Pass1!"
            )
            try:
                AuthService.register_user(
                    "Carol White 2", "carol@example.com", "2222222222", "Pass2!"
                )
            except ValueError:
                pass

            count = db.session.execute(
                db.text("SELECT COUNT(*) AS cnt FROM users WHERE email = :email"),
                {"email": "carol@example.com"},
            ).scalar()
            assert count == 1


class TestLoginUser:
    def test_login_correct_credentials_returns_user_dict(self, app):
        """login_user returns a dict with user info on correct credentials."""
        with app.app_context():
            AuthService.register_user(
                "Dave Brown", "dave@example.com", "3333333333", "MyPass99!"
            )
            result = AuthService.login_user("dave@example.com", "MyPass99!")
            assert result is not None
            assert result["email"] == "dave@example.com"
            assert result["full_name"] == "Dave Brown"
            assert result["role"] == "passenger"
            assert "user_id" in result

    def test_login_wrong_password_returns_none(self, app):
        """login_user returns None when the password is incorrect."""
        with app.app_context():
            AuthService.register_user(
                "Eve Green", "eve@example.com", "4444444444", "RealPass1!"
            )
            result = AuthService.login_user("eve@example.com", "WrongPass!")
            assert result is None

    def test_login_unknown_email_returns_none(self, app):
        """login_user returns None for an email that doesn't exist."""
        with app.app_context():
            result = AuthService.login_user("nobody@example.com", "AnyPass!")
            assert result is None


# ---------------------------------------------------------------------------
# Auth route tests (via Flask test client)
# ---------------------------------------------------------------------------

class TestAuthRoutes:
    def _register(self, client, email="test@example.com", password="TestPass1!"):
        return client.post(
            "/auth/register",
            data={
                "full_name": "Test User",
                "email": email,
                "phone": "5555555555",
                "password": password,
            },
            follow_redirects=False,
        )

    def _login(self, client, email="test@example.com", password="TestPass1!"):
        return client.post(
            "/auth/login",
            data={"email": email, "password": password},
            follow_redirects=False,
        )

    def test_register_redirects_to_login_on_success(self, client):
        resp = self._register(client)
        assert resp.status_code == 302
        assert "/auth/login" in resp.headers["Location"]

    def test_register_duplicate_email_returns_400(self, client):
        self._register(client)
        resp = self._register(client)  # second attempt, same email
        assert resp.status_code == 400

    def test_login_success_sets_session_and_redirects(self, client, app):
        with app.app_context():
            AuthService.register_user(
                "Frank Lee", "frank@example.com", "6666666666", "FrankPass1!"
            )
        with client.session_transaction() as sess:
            assert "user_id" not in sess

        resp = self._login(client, email="frank@example.com", password="FrankPass1!")
        assert resp.status_code == 302

        with client.session_transaction() as sess:
            assert sess.get("user_id") is not None
            assert sess.get("role") == "passenger"
            assert sess.get("full_name") == "Frank Lee"

    def test_login_wrong_password_returns_401(self, client, app):
        with app.app_context():
            AuthService.register_user(
                "Grace Ho", "grace@example.com", "7777777777", "GracePass1!"
            )
        resp = self._login(client, email="grace@example.com", password="WrongPass!")
        assert resp.status_code == 401

    def test_logout_clears_session(self, client, app):
        """After logout, session no longer contains user_id or role."""
        with app.app_context():
            AuthService.register_user(
                "Henry Fox", "henry@example.com", "8888888888", "HenryPass1!"
            )
        self._login(client, email="henry@example.com", password="HenryPass1!")

        # Confirm session is populated
        with client.session_transaction() as sess:
            assert sess.get("user_id") is not None

        resp = client.post("/auth/logout", follow_redirects=False)
        assert resp.status_code == 302
        assert "/auth/login" in resp.headers["Location"]

        with client.session_transaction() as sess:
            assert "user_id" not in sess
            assert "role" not in sess
