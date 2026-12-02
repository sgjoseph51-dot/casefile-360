"""
Settings for CASEFILE 360, all in one place.

Every other file imports paths from here. That way, if a folder ever moves,
there is exactly one line to change.
"""

from pathlib import Path

# BASE_DIR is the repo root: this file is backend/config.py, so one .parent
# gets us to backend/, and the second gets us to the repo root.
BASE_DIR = Path(__file__).resolve().parent.parent

DATABASE_PATH = BASE_DIR / "casefile.db"
SCHEMA_PATH = BASE_DIR / "database" / "schema.sql"
UPLOAD_DIR = BASE_DIR / "backend" / "uploads"
EVIDENCE_DIR = BASE_DIR / "evidence"

# Flask needs this to sign session cookies. A real deployment would read it
# from an environment variable; this project never leaves your machine.
SECRET_KEY = "casefile-360-development-only"

# Times are stored in UTC and shown in WAT (UTC+1).
DISPLAY_TIMEZONE_OFFSET_HOURS = 1
