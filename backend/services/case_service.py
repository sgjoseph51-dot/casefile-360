"""
The work that happens around cases: generating IDs, validating input,
stamping times.

Routes call this file. This file calls models/. It never touches SQL itself,
and it never knows anything about web requests or HTML.

The test for whether code belongs here: could you run it from a Python prompt
with no browser open? If yes, it belongs in a service.
"""

from datetime import datetime, timezone

from models import case_model

VALID_STATUSES = ["Open", "Investigating", "Contained", "Closed"]
VALID_SEVERITIES = ["Low", "Medium", "High", "Critical"]


def list_cases():
    """Every case, for the cases screen."""
    return case_model.get_all_cases()


def get_case(case_id):
    """One case, or None."""
    return case_model.get_case(case_id)


def next_case_id():
    """Work out the next case ID: NC-001, then NC-002, and so on.

    Written for you, because the string handling is fiddly and not the point
    of the exercise. Read it anyway: the next TODO uses it.
    """
    cases = case_model.get_all_cases()
    highest = 0
    for case in cases:
        # "NC-007" -> split on "-" gives ["NC", "007"] -> int("007") is 7
        parts = case["case_id"].split("-")
        if len(parts) == 2 and parts[1].isdigit():
            highest = max(highest, int(parts[1]))
    # :03d means "pad with zeros to three digits", so 8 becomes "008"
    return f"NC-{highest + 1:03d}"


def now_utc():
    """The current time as ISO 8601 text in UTC, e.g. 2026-11-11T08:35:12Z.

    Everything in this project stores UTC and displays WAT. Storing local
    times is a trap: the moment evidence comes from two timezones, nothing
    lines up on the timeline.
    """
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def create_case(title, severity="Medium", owner=None, summary=None):
    """Validate the input, build the case, and save it.

    TODO 4 of 5.

    Four steps:

      1. Reject an empty title. A title of "" or "   " is not a case:

             if not title or not title.strip():
                 raise ValueError("A case needs a title")

      2. Reject a severity that is not in VALID_SEVERITIES, the same way.

      3. Build the dict, using the two helpers above:

             case = {
                 "case_id": next_case_id(),
                 "title": title.strip(),
                 "status": "Open",
                 "severity": severity,
                 "owner": owner,
                 "opened_at": now_utc(),
                 "summary": summary,
             }

      4. Hand it to case_model.create_case(case) and return the new case_id.

    Why validate here rather than in the route? Because then it is validated
    however the case arrives: from the web form, from a test, or from a script
    you write later. Validation in a route only protects that one route.
    """
    # .strip() removes spaces, so a title of "   " counts as empty.
    if not title or not title.strip():
        raise ValueError("A case needs a title")

    if severity not in VALID_SEVERITIES:
        raise ValueError(
            f"Severity must be one of: {', '.join(VALID_SEVERITIES)}"
        )

    case = {
        "case_id": next_case_id(),
        "title": title.strip(),
        "status": "Open",          # every case starts here
        "severity": severity,
        "owner": owner,
        "opened_at": now_utc(),    # stored as UTC, displayed as WAT
        "summary": summary,
    }

    case_model.create_case(case)
    return case["case_id"]


def dashboard_counts():
    """Numbers for the dashboard: total cases, and a count per status.

    TODO 5 of 5.

    Return a dict shaped like this:

        {"total": 3, "by_status": {"Open": 2, "Closed": 1}}

    Use case_model.count_cases_by_status() for the second part, and sum its
    values for the total.
    """
    by_status = case_model.count_cases_by_status()
    # Summing the counts avoids a second trip to the database for the total.
    return {"total": sum(by_status.values()), "by_status": by_status}
