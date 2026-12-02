"""
Tests for the synthetic evidence set.

These guard a property the whole project rests on: the evidence files are
exactly what MANIFEST.csv says they are, and rebuilding them on any machine
produces the same bytes.

That matters because every hash in the documentation, in endpoint-events.json
and in security-alerts.json refers to these files. If the bytes drift, every
one of those references becomes a lie, and the platform's evidence-integrity
feature is checking nothing.

Run them with the rest:

    python -m pytest -q
"""

import csv
import hashlib
from pathlib import Path

import pytest

EVIDENCE_DIR = Path(__file__).resolve().parent.parent / "evidence"
MANIFEST = EVIDENCE_DIR / "MANIFEST.csv"

# Files written as plain text, which must use Unix line endings everywhere.
# The two .csv files are excluded on purpose: Python's csv module writes \r\n
# by specification, on every platform, so they are consistent already.
TEXT_FILES = [
    "invoice.html",
    "authentication.log",
    "dns.log",
    "endpoint-events.json",
    "mailbox-audit.json",
    "security-alerts.json",
    "analyst-notes.md",
]


def manifest_rows():
    """Every row of MANIFEST.csv, as a list of dicts."""
    with open(MANIFEST, newline="", encoding="utf-8") as handle:
        return list(csv.DictReader(handle))


def test_manifest_exists():
    """Without the manifest there is nothing to check the evidence against."""
    assert MANIFEST.is_file(), (
        "evidence/MANIFEST.csv is missing. Rebuild the set with "
        "python tools/generate_evidence.py"
    )


def test_every_listed_file_is_present():
    for row in manifest_rows():
        assert (EVIDENCE_DIR / row["filename"]).is_file(), (
            f"{row['filename']} is in the manifest but not on disk"
        )


@pytest.mark.parametrize("row", manifest_rows(), ids=lambda r: r["filename"])
def test_file_matches_its_recorded_hash(row):
    """The heart of it: recompute the SHA-256 and compare.

    A failure here means the file changed after the manifest was written. In
    a real investigation that is the question evidence hashing exists to
    answer, so the test is the same check an analyst would run.
    """
    data = (EVIDENCE_DIR / row["filename"]).read_bytes()
    actual = hashlib.sha256(data).hexdigest()
    assert actual == row["sha256"], (
        f"{row['filename']} does not match the manifest.\n"
        f"  manifest: {row['sha256']}\n"
        f"  on disk:  {actual}\n"
        "Rebuild with python tools/generate_evidence.py, or find out what changed."
    )


@pytest.mark.parametrize("row", manifest_rows(), ids=lambda r: r["filename"])
def test_file_matches_its_recorded_size(row):
    """Cheap, and it names the problem more clearly than a hash mismatch."""
    actual = (EVIDENCE_DIR / row["filename"]).stat().st_size
    assert actual == int(row["size_bytes"]), (
        f"{row['filename']} is {actual} bytes, manifest says {row['size_bytes']}"
    )


@pytest.mark.parametrize("filename", TEXT_FILES)
def test_text_files_use_unix_line_endings(filename):
    """Guard against the bug that prompted these tests.

    Python on Windows turns every \\n into \\r\\n unless the file is opened
    with newline="\\n". When that happens each line gains a byte and every
    hash changes, so a set rebuilt on Windows no longer matches one built on
    Linux. generate_evidence.py pins the newline; this test proves it.
    """
    data = (EVIDENCE_DIR / filename).read_bytes()
    assert b"\r\n" not in data, (
        f"{filename} contains Windows line endings. The generator should write "
        'it with newline="\\n" so the bytes are the same on every platform.'
    )
