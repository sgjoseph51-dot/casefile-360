"""
The application entry point. Run it with:

    python backend/app.py

Then open http://127.0.0.1:5000 in your browser.

This file does three things and nothing else: create the Flask app, register
the routes, and make the database exist. All real work happens in the layers
below it.
"""

import sys
from pathlib import Path

# Put backend/ on Python's import path so "from routes.cases import ..." works
# no matter which folder you run the command from. Without this, running
# python backend/app.py from the repo root fails with ModuleNotFoundError.
sys.path.insert(0, str(Path(__file__).resolve().parent))

from flask import Flask

import config
from models.db import init_database
from routes.cases import cases_bp
from routes.evidence import evidence_bp


def create_app():
    """Build and configure the Flask application.

    Wrapping this in a function rather than creating the app at module level
    is a Flask convention called the application factory. It means tests can
    build a fresh app whenever they need one.
    """
    app = Flask(__name__)
    app.config["SECRET_KEY"] = config.SECRET_KEY

    # One line per screen group. Each new milestone adds another.
    app.register_blueprint(cases_bp)
    app.register_blueprint(evidence_bp)

    # A Jinja filter is a function templates can use with a pipe:
    #     {{ case.opened_at | wat }}
    # This one turns stored UTC into the WAT shown on screen. Doing it here
    # means the conversion lives in one place, not in every template.
    @app.template_filter("wat")
    def utc_to_wat(value):
        from datetime import datetime, timedelta

        if not value:
            return ""
        try:
            moment = datetime.strptime(value, "%Y-%m-%dT%H:%M:%SZ")
        except (ValueError, TypeError):
            return value  # unparseable: show it as stored rather than crash
        shifted = moment + timedelta(hours=config.DISPLAY_TIMEZONE_OFFSET_HOURS)
        return shifted.strftime("%d %b %Y, %H:%M WAT")

    return app


if __name__ == "__main__":
    # This block runs only when you execute this file directly, not when
    # something imports it.
    config.UPLOAD_DIR.mkdir(parents=True, exist_ok=True)
    init_database()
    print(f"Database ready at {config.DATABASE_PATH}")

    application = create_app()
    # debug=True reloads the server when you save a file and shows errors in
    # the browser. Never use it on a server anyone else can reach: the error
    # pages let a visitor run Python.
    application.run(debug=True, port=5000)
