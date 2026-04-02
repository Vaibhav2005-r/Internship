"""Authentication service: user registration and login."""

import bcrypt
from sqlalchemy import text
from sqlalchemy.exc import IntegrityError

from app.extensions import db


class AuthService:
    @staticmethod
    def register_user(full_name: str, email: str, phone: str, password: str) -> int:
        """Hash password and insert a new user row.

        Returns the new user_id on success.
        Raises ValueError if the email already exists.
        """
        password_hash = bcrypt.hashpw(
            password.encode("utf-8"), bcrypt.gensalt()
        ).decode("utf-8")

        sql = text(
            """
            INSERT INTO users (full_name, email, phone, password_hash, role)
            VALUES (:full_name, :email, :phone, :password_hash, 'passenger')
            """
        )
        try:
            result = db.session.execute(
                sql,
                {
                    "full_name": full_name,
                    "email": email,
                    "phone": phone,
                    "password_hash": password_hash,
                },
            )
            db.session.commit()
            return result.lastrowid
        except IntegrityError:
            db.session.rollback()
            raise ValueError(
                f"An account with the email '{email}' already exists. "
                "Please use a different email or log in."
            )

    @staticmethod
    def login_user(email: str, password: str) -> dict | None:
        """Verify credentials and return a user dict, or None if invalid.

        The returned dict contains: user_id, full_name, email, role.
        """
        sql = text(
            """
            SELECT user_id, full_name, email, password_hash, role
            FROM users
            WHERE email = :email
            """
        )
        row = db.session.execute(sql, {"email": email}).mappings().fetchone()

        if row is None:
            return None

        if not bcrypt.checkpw(password.encode("utf-8"), row["password_hash"].encode("utf-8")):
            return None

        return {
            "user_id": row["user_id"],
            "full_name": row["full_name"],
            "email": row["email"],
            "role": row["role"],
        }
