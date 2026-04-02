import os
from flask import Flask
from flask_session import Session

from .config import DevelopmentConfig, ProductionConfig, TestingConfig
from .extensions import db

_config_map = {
    "development": DevelopmentConfig,
    "production": ProductionConfig,
    "testing": TestingConfig,
}


def create_app(config_name="development"):
    app = Flask(__name__)

    config_class = _config_map.get(config_name, DevelopmentConfig)
    app.config.from_object(config_class)

    # Initialise extensions
    db.init_app(app)
    Session(app)

    # Register blueprints (imported lazily to avoid circular imports)
    from .routes.auth_routes import auth_bp
    from .routes.user_routes import user_bp
    from .routes.admin_routes import admin_bp

    app.register_blueprint(auth_bp)
    app.register_blueprint(user_bp)
    app.register_blueprint(admin_bp)

    # Simple health check
    @app.get("/health")
    def health():
        return {"status": "ok", "env": config_name}

    return app
