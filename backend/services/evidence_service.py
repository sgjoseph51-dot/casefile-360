"""
Evidence handling: identify a file, hash it, store it, record it.

This is the first half of the evidence journey described in
docs/architecture/architecture.md. Parsing is milestone 3; this milestone
stops once the file is safely on disk with its fingerprint recorded.

Nothing here knows about HTTP. Every function takes plain values and could be
called from a script, which is what makes the upload logic testable without a
browser.
"""

import hashlib
import re
from datetime import datetime, timezone
from pathlib import Path

import config
from models import evidence_model

# Read the file in chunks rather than all at once. A 2 GB memory image would
# otherwise have to fit in RAM before it could be hashed.
CHUNK_SIZE = 65536

# The nine files of the NexaCore evidence set, by name. Recognising them by
# name is exact where guessing from the extension is not: three different
# files here end in .json and each needs a different parser in milestone 3.
KNOWN_FILENAMES = {
    "phishing-email.eml": "email",
    "invoice.html": "html_attachment",
    "authentication.log": "auth_log",
    "dns.log": "dns_log",
    "browser-history.csv": "browser_csv",
    "endpoint-events.json": "endpoint_events",
    "mailbox-audit.json": "mailbox_audit",
    "security-alerts.json": "security_alerts",
    "analyst-notes.md": "analyst_notes",
}

# Fallback for anything not in the list above.
EXTENSION_TYPES = {
    ".eml": "email",
    ".msg": "email",
    ".log": "log",
    ".csv": "csv",
    ".json": "json",
    ".txt": "text",
    ".md": "text",
    ".html": "html",
    ".htm": "html",
    ".pcap": "packet_capture",
    ".evtx": "windows_event_log",
}

# How each type is described on screen.
TYPE_LABELS = {
    "email": "Email message",
    "html_attachment": "HTML attachment",
    "auth_log": "Authentication log",
    "dns_log": "DNS query log",
    "browser_csv": "Browser history",
    "endpoint_events": "Endpoint telemetry",
    "mailbox_audit": "Mailbox audit log",
    "security_alerts": "Security alerts",
    "analyst_notes": "Analyst notes",
    "log": "Log file",
    "csv": "CSV data",
    "json": "JSON data",
    "text": "Text file",
    "html": "HTML document",
    "packet_capture": "Packet capture",
    "windows_event_log": "Windows event log",
    "unknown": "Unrecognised",
}


def now_utc():
    """Current time as ISO 8601 text in UTC, matching the rest of the app."""
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def safe_filename(filename):
    """Reduce an uploaded name to something safe to put in a path.

    An uploaded filename is attacker-controlled. A browser can send
    "../../../etc/passwd" or "..\\..\\windows\\system32\\drivers\\etc\\hosts",
    and joining that to an upload folder writes outside it. This keeps only
    the last path segment and only characters that cannot change a path's
    meaning.

    The result is used for display and for the stored copy's suffix. The
    stored file is named after its evidence ID, so even a name that survives
    this cannot collide with another upload.
    """
    # Take the last segment, treating both separators as separators, so a
    # Windows-style path sent to a Linux server is still stripped.
    name = re.split(r"[\\/]", filename or "")[-1]
    # Keep letters, digits, dot, dash, underscore and space. Drop the rest.
    name = re.sub(r"[^A-Za-z0-9._\- ]", "_", name).strip()
    # A name of only dots would still resolve to a directory.
    if not name or set(name) <= {"."}:
        name = "unnamed"
    return name[:120]


def identify_file_type(filename):
    """Work out what kind of evidence this is, from its name.

    Returns one of the keys in TYPE_LABELS. "unknown" is a valid answer: the
    file is still stored and hashed, it simply has no parser yet.
    """
    name = safe_filename(filename).lower()
    if name in KNOWN_FILENAMES:
        return KNOWN_FILENAMES[name]
    return EXTENSION_TYPES.get(Path(name).suffix, "unknown")


def type_label(file_type):
    """The human-readable name for a type."""
    return TYPE_LABELS.get(file_type, file_type or "Unrecognised")


def hash_file(path):
    """SHA-256 of a file on disk, read in chunks.

    SHA-256 rather than MD5 or SHA-1: both of those have practical collision
    attacks, so two different files can be made to share a hash. For evidence
    that matters, because the whole point of the hash is that it changes when
    the bytes change.
    """
    digest = hashlib.sha256()
    with open(path, "rb") as handle:
        while True:
            chunk = handle.read(CHUNK_SIZE)
            if not chunk:
                break
            digest.update(chunk)
    return digest.hexdigest()


def next_evidence_id(case_id):
    """The next evidence ID for a case: NC-001-E01, NC-001-E02, and so on."""
    highest = evidence_model.highest_evidence_number(case_id)
    return f"{case_id}-E{highest + 1:02d}"


def store_upload(case_id, filename, file_object, uploaded_by=None,
                 source=None, acquired_at=None):
    """Save an uploaded file, hash it, and record it. Returns the new row.

    The order matters. The file is written first, then hashed from disk, and
    only then recorded. Hashing what was actually written rather than what was
    received means the stored hash describes the stored file, so a later
    verification is checking something real.

    If the same bytes are already in this case, nothing is stored: the
    existing row is returned with a "duplicate" marker. Uploading the same
    file twice is a normal mistake, and a second copy under a second ID would
    put the same event on the timeline twice.
    """
    display_name = safe_filename(filename)
    file_type = identify_file_type(display_name)

    config.UPLOAD_DIR.mkdir(parents=True, exist_ok=True)

    # Write to a temporary name first, so a failure partway through cannot
    # leave a half-written file sitting under a real evidence ID.
    staging_path = config.UPLOAD_DIR / f"incoming-{datetime.now().timestamp()}.tmp"
    file_object.save(str(staging_path))

    try:
        sha256 = hash_file(staging_path)
        size_bytes = staging_path.stat().st_size

        existing = evidence_model.find_by_hash(case_id, sha256)
        if existing:
            staging_path.unlink()
            existing["duplicate_of"] = existing["evidence_id"]
            return existing

        evidence_id = next_evidence_id(case_id)
        # Name the stored copy after the evidence ID, keeping the original
        # suffix so it still opens in the right program. Two uploads called
        # "export.log" therefore cannot overwrite one another.
        stored_path = config.UPLOAD_DIR / f"{evidence_id}{Path(display_name).suffix}"
        staging_path.replace(stored_path)
    except Exception:
        if staging_path.exists():
            staging_path.unlink()
        raise

    evidence = {
        "evidence_id": evidence_id,
        "case_id": case_id,
        "filename": display_name,
        "file_type": file_type,
        "size_bytes": size_bytes,
        "sha256": sha256,
        # Store the path relative to the repo, so the database still makes
        # sense if the project folder moves or is opened on another machine.
        "stored_path": str(stored_path.relative_to(config.BASE_DIR).as_posix()),
        "source": source,
        "acquired_at": acquired_at,
        "uploaded_at": now_utc(),
        "uploaded_by": uploaded_by,
        "parse_status": "pending",
    }
    evidence_model.create_evidence(evidence)
    return evidence


def list_evidence(case_id):
    """Evidence for one case, each row carrying its display label."""
    rows = evidence_model.get_evidence_for_case(case_id)
    for row in rows:
        row["type_label"] = type_label(row["file_type"])
    return rows


def get_evidence(evidence_id):
    """One evidence row with its label, or None."""
    row = evidence_model.get_evidence(evidence_id)
    if row:
        row["type_label"] = type_label(row["file_type"])
    return row


def absolute_path(evidence):
    """Where an evidence row's stored copy actually lives."""
    return config.BASE_DIR / evidence["stored_path"]


def verify_evidence(evidence_id):
    """Recompute the hash and compare it with the one recorded at upload.

    This is the question evidence hashing exists to answer: are these still
    the bytes we received? Returns a dict with the verdict and both hashes, so
    a mismatch can show what it was and what it now is.
    """
    evidence = get_evidence(evidence_id)
    if evidence is None:
        return None

    path = absolute_path(evidence)
    if not path.exists():
        return {
            "status": "missing",
            "message": "The stored file is gone from disk.",
            "recorded": evidence["sha256"],
            "actual": None,
            "checked_at": now_utc(),
        }

    actual = hash_file(path)
    matches = actual == evidence["sha256"]
    return {
        "status": "verified" if matches else "mismatch",
        "message": (
            "The file is unchanged since upload."
            if matches
            else "The file no longer matches the hash recorded at upload."
        ),
        "recorded": evidence["sha256"],
        "actual": actual,
        "checked_at": now_utc(),
    }


def evidence_counts(case_id=None):
    """Totals for the dashboard."""
    return {"evidence": evidence_model.count_evidence(case_id)}
