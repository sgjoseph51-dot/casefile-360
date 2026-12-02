"""
Tests for milestone 2: evidence upload, hashing and verification.

Run them with the rest:

    python -m pytest -q
"""

import hashlib
import io
import sys
from pathlib import Path

import pytest
from werkzeug.datastructures import FileStorage

BASE_DIR = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(BASE_DIR / "backend"))

import config

SAMPLE = b'{"timestamp": "2026-03-10T08:35:12Z", "user": "a.okafor"}\n'


@pytest.fixture
def db(tmp_path, monkeypatch):
    """A fresh database and a fresh upload folder for each test.

    BASE_DIR is redirected too, because evidence rows store their path
    relative to it. Without that, a stored path computed under tmp_path could
    not be made relative to the real repo and the upload would fail.
    """
    monkeypatch.setattr(config, "DATABASE_PATH", tmp_path / "test.db")
    monkeypatch.setattr(config, "BASE_DIR", tmp_path)
    monkeypatch.setattr(config, "UPLOAD_DIR", tmp_path / "uploads")

    from models import db as db_module

    monkeypatch.setattr(db_module, "DATABASE_PATH", tmp_path / "test.db")
    db_module.init_database()

    from services import case_service

    case_service.create_case("NexaCore phishing investigation", severity="High")
    return tmp_path


def upload(name=" authentication.log", content=SAMPLE, case_id="NC-001"):
    """Store one file the way a web upload would, without a web request."""
    from services import evidence_service

    return evidence_service.store_upload(
        case_id=case_id,
        filename=name,
        file_object=FileStorage(stream=io.BytesIO(content), filename=name),
        uploaded_by="c.nwosu",
    )


# ------------------------------------------------------------------ storing

def test_upload_records_the_file(db):
    stored = upload()
    assert stored["evidence_id"] == "NC-001-E01"
    assert stored["filename"] == "authentication.log"
    assert stored["size_bytes"] == len(SAMPLE)
    assert stored["parse_status"] == "pending"


def test_the_recorded_hash_is_the_real_hash(db):
    """The point of the whole milestone: the stored hash describes the file."""
    stored = upload()
    assert stored["sha256"] == hashlib.sha256(SAMPLE).hexdigest()


def test_the_file_actually_lands_on_disk(db):
    from services import evidence_service

    stored = upload()
    path = evidence_service.absolute_path(stored)
    assert path.exists()
    assert path.read_bytes() == SAMPLE, "the stored copy must be byte-identical"


def test_evidence_ids_increment(db):
    first = upload(name="authentication.log")
    second = upload(name="dns.log", content=b"query=example\n")
    assert first["evidence_id"] == "NC-001-E01"
    assert second["evidence_id"] == "NC-001-E02"


def test_two_files_with_the_same_name_do_not_collide(db):
    """Both are kept, because the stored copy is named after the evidence ID."""
    from services import evidence_service

    first = upload(name="export.log", content=b"one\n")
    second = upload(name="export.log", content=b"two\n")
    assert first["evidence_id"] != second["evidence_id"]
    assert evidence_service.absolute_path(first).read_bytes() == b"one\n"
    assert evidence_service.absolute_path(second).read_bytes() == b"two\n"


# --------------------------------------------------------------- duplicates

def test_the_same_bytes_are_not_stored_twice(db):
    """Uploading the same file again returns the copy already held."""
    first = upload()
    again = upload(name="a-different-name.log")  # same bytes, new name

    assert again["duplicate_of"] == first["evidence_id"]
    from models import evidence_model
    assert evidence_model.count_evidence("NC-001") == 1


# ------------------------------------------------------------------- safety

@pytest.mark.parametrize("hostile", [
    "../../../etc/passwd",
    "..\\..\\windows\\system32\\config\\sam",
    "/etc/shadow",
    "....//....//secret.log",
])
def test_path_traversal_in_a_filename_is_defused(db, hostile):
    """An uploaded filename is attacker-controlled and must not steer a path.

    Joining a name like "../../../etc/passwd" to the upload folder would
    write outside it. Only the last segment survives, and separators cannot.
    """
    from services import evidence_service

    stored = upload(name=hostile, content=b"x")
    assert "/" not in stored["filename"]
    assert "\\" not in stored["filename"]
    assert ".." not in stored["filename"]

    # The stored copy must sit inside the upload folder, not beside it.
    path = evidence_service.absolute_path(stored).resolve()
    assert config.UPLOAD_DIR.resolve() in path.parents


def test_an_empty_filename_still_gets_a_name(db):
    from services.evidence_service import safe_filename

    assert safe_filename("") == "unnamed"
    assert safe_filename("...") == "unnamed"


# ------------------------------------------------------------ type detection

@pytest.mark.parametrize("filename,expected", [
    ("phishing-email.eml", "email"),
    ("authentication.log", "auth_log"),
    ("dns.log", "dns_log"),
    ("browser-history.csv", "browser_csv"),
    ("endpoint-events.json", "endpoint_events"),
    ("mailbox-audit.json", "mailbox_audit"),
    ("security-alerts.json", "security_alerts"),
    ("invoice.html", "html_attachment"),
    ("something-else.json", "json"),      # falls back to the extension
    ("mystery.xyz", "unknown"),           # and then to unknown
])
def test_file_types_are_identified(db, filename, expected):
    """The three .json files need three different parsers in milestone 3,
    so the name decides the type where the extension cannot."""
    from services.evidence_service import identify_file_type

    assert identify_file_type(filename) == expected


# ------------------------------------------------------------- verification

def test_verify_passes_for_an_untouched_file(db):
    from services import evidence_service

    stored = upload()
    result = evidence_service.verify_evidence(stored["evidence_id"])
    assert result["status"] == "verified"
    assert result["actual"] == result["recorded"]


def test_verify_catches_a_changed_file(db):
    """The question evidence hashing exists to answer."""
    from services import evidence_service

    stored = upload()
    evidence_service.absolute_path(stored).write_bytes(SAMPLE + b"tampered\n")

    result = evidence_service.verify_evidence(stored["evidence_id"])
    assert result["status"] == "mismatch"
    assert result["actual"] != result["recorded"]


def test_verify_reports_a_missing_file(db):
    from services import evidence_service

    stored = upload()
    evidence_service.absolute_path(stored).unlink()

    result = evidence_service.verify_evidence(stored["evidence_id"])
    assert result["status"] == "missing"


# ------------------------------------------------------------------- screens

def test_the_evidence_pages_load(db):
    from app import create_app

    client = create_app().test_client()
    stored = upload()

    assert client.get("/cases/NC-001/evidence").status_code == 200
    assert client.get("/cases/NC-001/evidence/upload").status_code == 200
    assert client.get(f"/evidence/{stored['evidence_id']}").status_code == 200
    assert client.get("/evidence/NC-001-E99").status_code == 404
    assert client.get("/cases/NC-404/evidence").status_code == 404


def test_uploading_through_the_form_works(db):
    from app import create_app
    from models import evidence_model

    client = create_app().test_client()
    response = client.post(
        "/cases/NC-001/evidence/upload",
        data={
            "evidence_file": (io.BytesIO(SAMPLE), "authentication.log"),
            "uploaded_by": "c.nwosu",
        },
        content_type="multipart/form-data",
    )

    assert response.status_code == 302, "a successful upload should redirect"
    assert evidence_model.count_evidence("NC-001") == 1


def test_submitting_with_no_file_shows_an_error(db):
    from app import create_app

    client = create_app().test_client()
    response = client.post(
        "/cases/NC-001/evidence/upload",
        data={"evidence_file": (io.BytesIO(b""), "")},
        content_type="multipart/form-data",
    )
    assert response.status_code == 200
    assert b"Choose a file" in response.data


def test_the_download_is_forced_to_save(db):
    """Evidence must never render in the analyst's browser.

    invoice.html in this case redirects to a credential-harvesting page.
    Served inline, that markup would run inside the investigation tool.
    """
    from app import create_app

    client = create_app().test_client()
    stored = upload(name="invoice.html", content=b"<script>alert(1)</script>")

    response = client.get(f"/evidence/{stored['evidence_id']}/download")
    assert response.status_code == 200
    assert "attachment" in response.headers["Content-Disposition"]
    assert "text/html" not in response.headers["Content-Type"]


def test_the_verify_button_reports_a_verdict(db):
    from app import create_app

    client = create_app().test_client()
    stored = upload()

    response = client.post(f"/evidence/{stored['evidence_id']}/verify")
    assert response.status_code == 200
    assert b"unchanged since upload" in response.data


def test_the_dashboard_counts_evidence(db):
    from app import create_app

    client = create_app().test_client()
    upload()
    upload(name="dns.log", content=b"query=example\n")

    response = client.get("/")
    assert response.status_code == 200
    assert b"Evidence files" in response.data
