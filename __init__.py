import os
from pathlib import Path

from flask import Flask
from dotenv import load_dotenv
from flask_wtf.csrf import generate_csrf

from .extensions import csrf, db, limiter, migrate


def create_app(test_config=None):
    load_dotenv()
    app = Flask(__name__, instance_relative_config=True)
    debug = os.environ.get("FLASK_DEBUG", "0") == "1"
    app.config.from_mapping(
        SECRET_KEY=os.environ.get("SECRET_KEY", "development-only-change-me"),
        SQLALCHEMY_DATABASE_URI=os.environ.get(
            "DATABASE_URL",
            "mysql+pymysql://onedesk:change-me@127.0.0.1:3306/onedesk?charset=utf8mb4",
        ),
        SQLALCHEMY_TRACK_MODIFICATIONS=False,
        SQLALCHEMY_ENGINE_OPTIONS={"pool_pre_ping": True},
        DEBUG=debug,
        SESSION_COOKIE_HTTPONLY=True,
        SESSION_COOKIE_SECURE=os.environ.get("SESSION_COOKIE_SECURE", "0") == "1",
        SESSION_COOKIE_SAMESITE="Lax",
        WTF_CSRF_TIME_LIMIT=3600,
        MAX_CONTENT_LENGTH=16 * 1024,
        MAIL_MODE=os.environ.get("MAIL_MODE", "console"),
        MAIL_FROM=os.environ.get("MAIL_FROM", "onedesk@example.invalid"),
        MAIL_FROM_NAME=os.environ.get("MAIL_FROM_NAME", "OneDesk"),
        SMTP_HOST=os.environ.get("SMTP_HOST", ""),
        SMTP_PORT=int(os.environ.get("SMTP_PORT", "587")),
        SMTP_USERNAME=os.environ.get("SMTP_USERNAME", ""),
        SMTP_PASSWORD=os.environ.get("SMTP_PASSWORD", ""),
        SMTP_USE_TLS=os.environ.get("SMTP_USE_TLS", "1") == "1",
        SMTP_USE_SSL=os.environ.get("SMTP_USE_SSL", "0") == "1",
        APP_BASE_URL=os.environ.get("APP_BASE_URL", "http://127.0.0.1:5000"),
    )
    if test_config:
        app.config.update(test_config)

    Path(app.instance_path).mkdir(parents=True, exist_ok=True)
    db.init_app(app)
    migrate.init_app(app, db)
    limiter.init_app(app)
    csrf.init_app(app)
    app.jinja_env.globals["csrf_meta_token"] = generate_csrf

    from . import models  # noqa: F401
    from .api import api_bp
    from .cli import register_commands
    from .pages import pages_bp
    from .helplines import (
        helplines_api_bp,
        helplines_bp,
        register_helplines_commands,
    )
    from .ration import ration_api_bp, ration_bp, register_ration_commands
    from .offices import (
        offices_api_bp,
        offices_bp,
        register_offices_commands,
    )
    from .mailbox import mailbox_api_bp, mailbox_bp
    from .bankrailway import (
        bankrailway_api_bp,
        bankrailway_bp,
        register_bankrailway_commands,
    )
    from .services import (
        services_api_bp,
        services_bp,
        register_services_commands,
    )
    from .voter import (
        voter_api_bp,
        voter_bp,
        register_voter_commands,
    )
    from .safety import (
        safety_api_bp,
        safety_bp,
        register_safety_commands,
    )
    from .pension import (
        pension_api_bp,
        pension_bp,
        register_pension_commands,
    )
    from .auth import auth_bp, register_auth
    from .account import account_bp

    app.register_blueprint(api_bp)
    app.register_blueprint(pages_bp)
    app.register_blueprint(helplines_bp)
    app.register_blueprint(helplines_api_bp)
    app.register_blueprint(ration_bp)
    app.register_blueprint(ration_api_bp)
    app.register_blueprint(offices_bp)
    app.register_blueprint(offices_api_bp)
    app.register_blueprint(mailbox_bp)
    app.register_blueprint(mailbox_api_bp)
    app.register_blueprint(bankrailway_bp)
    app.register_blueprint(bankrailway_api_bp)
    app.register_blueprint(services_bp)
    app.register_blueprint(services_api_bp)
    app.register_blueprint(voter_bp)
    app.register_blueprint(voter_api_bp)
    app.register_blueprint(safety_bp)
    app.register_blueprint(safety_api_bp)
    app.register_blueprint(pension_bp)
    app.register_blueprint(pension_api_bp)
    app.register_blueprint(auth_bp)
    app.register_blueprint(account_bp)
    register_commands(app)
    register_helplines_commands(app)
    register_ration_commands(app)
    register_offices_commands(app)
    register_services_commands(app)
    register_bankrailway_commands(app)
    register_voter_commands(app)
    register_safety_commands(app)
    register_pension_commands(app)
    register_auth(app)

    csrf.exempt(offices_api_bp)
    csrf.exempt(voter_bp)
    csrf.exempt(safety_bp)

    @app.after_request
    def secure_headers(response):
        response.headers["X-Content-Type-Options"] = "nosniff"
        response.headers["X-Frame-Options"] = "DENY"
        response.headers["Referrer-Policy"] = "no-referrer"
        response.headers["Permissions-Policy"] = (
            "geolocation=(), camera=(), microphone=(), payment=()"
        )
        response.headers["Cross-Origin-Opener-Policy"] = "same-origin"
        if app.config["SESSION_COOKIE_SECURE"]:
            response.headers["Strict-Transport-Security"] = (
                "max-age=31536000; includeSubDomains"
            )
        response.headers["Content-Security-Policy"] = (
            "default-src 'self'; "
            "script-src 'self' 'unsafe-inline' https://cdn.tailwindcss.com; "
            "style-src 'self' 'unsafe-inline' https://fonts.googleapis.com; "
            "font-src 'self' https://fonts.gstatic.com; "
            "img-src 'self' data:; connect-src 'self'; "
            "frame-ancestors 'none'; base-uri 'self'; form-action 'self'"
        )
        return response

    return app
