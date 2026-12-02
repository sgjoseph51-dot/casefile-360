"""
Tests for milestone 1: the database and the cases screen.

Run them from the repo root:

    pytest -v

Every test fails right now. That is the point: each one matches a TODO in
the code, and filling that TODO turns the test green. Work top to bottom.

Writing the test before the code is called test-driven development. You do
not have to work that way, but having the tests already written means you
never have to wonder whether something works.
"""

import sys
from pathlib import Path

import pytest

# Put backend/ on the import path, the same thing app.py does.
BASE_DIR = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(BASE_DIR / "backend"))

import config


@pytest.fixture
def db(tmp_path, monkeypatch):
    """Give each test its own empty database.

    A fixture is a piece of setup pytest runs before a test that asks for it.
    tmp_path is a fresh temporary folder, so tests never touch your real
    casefile.db, and never interfere with each other.

    monkeypatch changes a value for the length of one test and puts it back
    afterwards.
    """
    test_db = tmp_path / "test.db"
    monkeypatch.setattr(config, "DATABASE_PATH", test_db)

    # These are imported here, after the patch, so they pick up the new path.
    from models import db as db_module

    monkeypatch.setattr(db_module, "DATABASE_PATH", test_db)
    db_module.init_database()
    return test_db


# ------------------------------------------------------------------ TODO 1

def test_get_case_returns_none_when_missing(db):
    """An ID that does not exist gives None, not a crash."""
    from models import case_model

    assert case_model.get_case("NC-999") is None


# ------------------------------------------------------------------ TODO 2

def test_create_case_then_read_it_back(db):
    """A case that was inserted can be read again. Tests TODO 1 and 2."""
    from models import case_model

    case_model.create_case({
        "case_id": "NC-001",
        "title": "NexaCore phishing investigation",
        "status": "Open",
        "severity": "High",
        "owner": "c.nwosu",
        "opened_at": "2026-03-10T09:02:45Z",
        "summary": "Suspected mailbox takeover",
    })

    case = case_model.get_case("NC-001")
    assert case is not None, "get_case returned None for a case that exists"
    assert case["title"] == "NexaCore phishing investigation"
    assert case["severity"] == "High"


def test_create_case_appears_in_the_list(db):
    """An inserted case shows up in get_all_cases()."""
    from models import case_model

    case_model.create_case({
        "case_id": "NC-001", "title": "First", "status": "Open",
        "severity": "Low", "owner": None,
        "opened_at": "2026-03-10T09:00:00Z", "summary": None,
    })

    cases = case_model.get_all_cases()
    assert len(cases) == 1
    assert cases[0]["case_id"] == "NC-001"


# ------------------------------------------------------------------ TODO 3

def test_count_cases_by_status(db):
    """Two open cases and one closed gives {"Open": 2, "Closed": 1}."""
    from models import case_model

    for case_id, status in [("NC-001", "Open"), ("NC-002", "Open"), ("NC-003", "Closed")]:
        case_model.create_case({
            "case_id": case_id, "title": f"Case {case_id}", "status": status,
            "severity": "Low", "owner": None,
            "opened_at": "2026-03-10T09:00:00Z", "summary": None,
        })

    counts = case_model.count_cases_by_status()
    assert counts == {"Open": 2, "Closed": 1}


# ------------------------------------------------------------------ TODO 4

def test_create_case_generates_sequential_ids(db):
    """The first case is NC-001, the second NC-002."""
    from services import case_service

    first = case_service.create_case("First case")
    second = case_service.create_case("Second case")

    assert first == "NC-001"
    assert second == "NC-002"


def test_create_case_rejects_an_empty_title(db):
    """A blank title raises ValueError rather than saving nonsense."""
    from services import case_service

    with pytest.raises(ValueError):
        case_service.create_case("   ")


def test_create_case_rejects_an_invalid_severity(db):
    """Severity must be one of the four allowed values."""
    from services import case_service

    with pytest.raises(ValueError):
        case_service.create_case("A real title", severity="Catastrophic")


def test_create_case_stores_the_values_given(db):
    """What goes in is what comes out."""
    from services import case_service

    case_id = case_service.create_case(
        "Phishing investigation", severity="High", owner="c.nwosu",
        summary="Mailbox takeover",
    )
    case = case_service.get_case(case_id)

    assert case["title"] == "Phishing investigation"
    assert case["severity"] == "High"
    assert case["owner"] == "c.nwosu"
    assert case["status"] == "Open", "a new case should start as Open"
    assert case["opened_at"].endswith("Z"), "times are stored as UTC"


# ------------------------------------------------------------------ TODO 5

def test_dashboard_counts(db):
    """The dashboard gets a total and a breakdown by status."""
    from services import case_service

    case_service.create_case("One")
    case_service.create_case("Two")

    counts = case_service.dashboard_counts()
    assert counts["total"] == 2
    assert counts["by_status"]["Open"] == 2


# ------------------------------------------------------------- TODO 6 and 7

def test_the_pages_load(db):
    """Every page returns 200, and a missing case returns 404.

    app.test_client() is a fake browser. It lets you check pages without
    starting a server or opening Chrome.
    """
    from app import create_app

    app = create_app()
    client = app.test_client()

    assert client.get("/").status_code == 200
    assert client.get("/cases").status_code == 200
    assert client.get("/cases/new").status_code == 200
    assert client.get("/cases/NC-999").status_code == 404


def test_submitting_the_form_creates_a_case(db):
    """Posting the form saves a case and redirects to it."""
    from app import create_app
    from services import case_service

    app = create_app()
    client = app.test_client()

    response = client.post("/cases/new", data={
        "title": "Phishing investigation",
        "severity": "High",
        "owner": "c.nwosu",
        "summary": "Mailbox takeover",
    })

    # 302 means "redirect", which is what a successful POST should return.
    assert response.status_code == 302, "a successful POST should redirect"

    cases = case_service.list_cases()
    assert len(cases) == 1
    assert cases[0]["title"] == "Phishing investigation"


def test_the_case_page_shows_the_case(db):
    """The detail page renders the case title."""
    from app import create_app
    from services import case_service

    case_id = case_service.create_case("Phishing investigation", severity="High")

    app = create_app()
    client = app.test_client()
    response = client.get(f"/cases/{case_id}")

    assert response.status_code == 200
    assert b"Phishing investigation" in response.data
