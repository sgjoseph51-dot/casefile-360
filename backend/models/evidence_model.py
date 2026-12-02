"""
Database access for evidence. Reads and writes rows, nothing more.

Deciding what an evidence ID should be, what type a file is, or whether an
upload is a duplicate all belong in services/evidence_service.py. This file
only moves rows in and out of SQLite.
"""

from models.db import get_connection

# Every column except parse_error and notes, which are empty on upload.
COLUMNS = """
    evidence_id, case_id, filename, file_type, size_bytes, sha256,
    stored_path, source, acquired_at, uploaded_at, uploaded_by,
    parse_status, parse_error, notes
"""


def create_evidence(evidence):
    """Insert one evidence row from a dict. Returns its evidence_id."""
    connection = get_connection()
    try:
        connection.execute(
            """
            INSERT INTO evidence (
                evidence_id, case_id, filename, file_type, size_bytes, sha256,
                stored_path, source, acquired_at, uploaded_at, uploaded_by, parse_status
            )
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                evidence["evidence_id"],
                evidence["case_id"],
                evidence["filename"],
                evidence["file_type"],
                evidence["size_bytes"],
                evidence["sha256"],
                evidence["stored_path"],
                evidence.get("source"),
                evidence.get("acquired_at"),
                evidence["uploaded_at"],
                evidence.get("uploaded_by"),
                evidence.get("parse_status", "pending"),
            ),
        )
        connection.commit()
        return evidence["evidence_id"]
    finally:
        connection.close()


def get_evidence_for_case(case_id):
    """Every evidence row for one case, oldest first.

    Oldest first on purpose: evidence is read in the order it was collected,
    which is the opposite of the case list, where the newest matters most.
    """
    connection = get_connection()
    try:
        rows = connection.execute(
            f"SELECT {COLUMNS} FROM evidence WHERE case_id = ? ORDER BY uploaded_at, evidence_id",
            (case_id,),
        ).fetchall()
        return [dict(row) for row in rows]
    finally:
        connection.close()


def get_evidence(evidence_id):
    """One evidence row, or None."""
    connection = get_connection()
    try:
        row = connection.execute(
            f"SELECT {COLUMNS} FROM evidence WHERE evidence_id = ?",
            (evidence_id,),
        ).fetchone()
        return dict(row) if row else None
    finally:
        connection.close()


def find_by_hash(case_id, sha256):
    """The evidence row in this case with this hash, or None.

    Used to spot a file being uploaded twice. Two files with the same SHA-256
    are the same bytes, whatever they are named.
    """
    connection = get_connection()
    try:
        row = connection.execute(
            f"SELECT {COLUMNS} FROM evidence WHERE case_id = ? AND sha256 = ?",
            (case_id, sha256),
        ).fetchone()
        return dict(row) if row else None
    finally:
        connection.close()


def count_evidence(case_id=None):
    """How many evidence files exist, for one case or for all of them."""
    connection = get_connection()
    try:
        if case_id is None:
            row = connection.execute("SELECT COUNT(*) AS total FROM evidence").fetchone()
        else:
            row = connection.execute(
                "SELECT COUNT(*) AS total FROM evidence WHERE case_id = ?", (case_id,)
            ).fetchone()
        return row["total"]
    finally:
        connection.close()


def highest_evidence_number(case_id):
    """The largest NN already used in this case's NC-001-ENN ids, or 0.

    Asking the database for the maximum beats counting rows: if evidence is
    ever deleted, a count would start reusing ids that already appeared in a
    report.
    """
    connection = get_connection()
    try:
        rows = connection.execute(
            "SELECT evidence_id FROM evidence WHERE case_id = ?", (case_id,)
        ).fetchall()
        highest = 0
        for row in rows:
            # "NC-001-E03" -> split on "-E" -> ["NC-001", "03"] -> 3
            parts = row["evidence_id"].rsplit("-E", 1)
            if len(parts) == 2 and parts[1].isdigit():
                highest = max(highest, int(parts[1]))
        return highest
    finally:
        connection.close()
