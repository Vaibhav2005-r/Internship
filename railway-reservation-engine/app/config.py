import os
from urllib.parse import quote_plus


class BaseConfig:
    SECRET_KEY = os.getenv("SECRET_KEY", "dev-secret-change-me")
    SESSION_TYPE = "filesystem"

    # SQLAlchemy settings
    SQLALCHEMY_TRACK_MODIFICATIONS = False

    # Build MySQL URI using PyMySQL driver
    # quote_plus encodes special characters like @ in the password
    DB_HOST = os.getenv("DB_HOST", "localhost")
    DB_PORT = os.getenv("DB_PORT", "3306")
    DB_NAME = os.getenv("DB_NAME", "railway_engine")
    DB_USER = os.getenv("DB_USER", "railway_user")
    DB_PASSWORD = os.getenv("DB_PASSWORD", "Railway@123")

    SQLALCHEMY_DATABASE_URI = (
        f"mysql+pymysql://{DB_USER}:{quote_plus(DB_PASSWORD)}@{DB_HOST}/{DB_NAME}"
    )


class DevelopmentConfig(BaseConfig):
    DEBUG = True


class ProductionConfig(BaseConfig):
    DEBUG = False


class TestingConfig(BaseConfig):
    TESTING = True
    DEBUG = True
    # Use SQLite in-memory for tests — no MySQL required
    SQLALCHEMY_DATABASE_URI = "sqlite:///:memory:"
    # Disable filesystem sessions for tests
    SESSION_TYPE = "filesystem"
    SECRET_KEY = "test-secret-key"
    WTF_CSRF_ENABLED = False