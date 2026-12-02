"""
The web layer for evidence: upload, list, inspect, verify, download.

As with cases, these functions stay thin. They read the request, call a
service, and render a page.
"""

from flask import (
    Blueprint, abort, redirect, render_template, request, send_file, url_for
)

from services import case_service, evidence_service

evidence_bp = Blueprint("evidence", __name__)


@evidence_bp.route("/cases/<case_id>/evidence")
def list_evidence(case_id):
    """Everything collected for one case."""
    case = case_service.get_case(case_id)
    if case is None:
        return render_template("not_found.html", case_id=case_id), 404
    return render_template(
        "evidence.html", case=case, evidence=evidence_service.list_evidence(case_id)
    )


@evidence_bp.route("/cases/<case_id>/evidence/upload", methods=["GET", "POST"])
def upload(case_id):
    """Show the upload form, and handle a submitted file."""
    case = case_service.get_case(case_id)
    if case is None:
        return render_template("not_found.html", case_id=case_id), 404

    if request.method == "POST":
        # request.files, not request.form: a file arrives separately from the
        # text fields, and only when the form sets enctype="multipart/form-data".
        uploaded = request.files.get("evidence_file")
        if uploaded is None or not uploaded.filename:
            return render_template(
                "evidence_upload.html", case=case, error="Choose a file to upload."
            )

        try:
            stored = evidence_service.store_upload(
                case_id=case_id,
                filename=uploaded.filename,
                file_object=uploaded,
                uploaded_by=request.form.get("uploaded_by") or None,
                source=request.form.get("source") or None,
                acquired_at=request.form.get("acquired_at") or None,
            )
        except OSError as error:
            # Disk full, permission denied, path too long. Say so rather than
            # showing a stack trace.
            return render_template(
                "evidence_upload.html",
                case=case,
                error=f"The file could not be saved: {error}",
            )

        if stored.get("duplicate_of"):
            # Not an error: send the analyst to the copy already held.
            return redirect(
                url_for("evidence.detail", evidence_id=stored["duplicate_of"], duplicate=1)
            )
        return redirect(url_for("evidence.detail", evidence_id=stored["evidence_id"]))

    return render_template("evidence_upload.html", case=case)


@evidence_bp.route("/evidence/<evidence_id>")
def detail(evidence_id):
    """One piece of evidence: its metadata, its hash, and what to do with it."""
    evidence = evidence_service.get_evidence(evidence_id)
    if evidence is None:
        return render_template("not_found.html", case_id=evidence_id), 404

    case = case_service.get_case(evidence["case_id"])
    return render_template(
        "evidence_detail.html",
        evidence=evidence,
        case=case,
        # Set when the analyst was redirected here after uploading a duplicate.
        duplicate=request.args.get("duplicate") == "1",
    )


@evidence_bp.route("/evidence/<evidence_id>/verify", methods=["POST"])
def verify(evidence_id):
    """Recompute the hash and show whether the file still matches."""
    result = evidence_service.verify_evidence(evidence_id)
    if result is None:
        return render_template("not_found.html", case_id=evidence_id), 404

    evidence = evidence_service.get_evidence(evidence_id)
    return render_template(
        "evidence_detail.html",
        evidence=evidence,
        case=case_service.get_case(evidence["case_id"]),
        verification=result,
    )


@evidence_bp.route("/evidence/<evidence_id>/download")
def download(evidence_id):
    """Send the original file to the analyst, as a download.

    as_attachment=True is a security control, not a convenience. Evidence is
    hostile by definition: invoice.html in this very case redirects to a
    credential-harvesting page. Serving it inline would run the attacker's
    markup inside the investigation tool, in the analyst's session. Forcing a
    download means the browser saves the bytes instead of interpreting them.
    """
    evidence = evidence_service.get_evidence(evidence_id)
    if evidence is None:
        return render_template("not_found.html", case_id=evidence_id), 404

    path = evidence_service.absolute_path(evidence)
    if not path.exists():
        abort(404, description="The stored file is missing from disk.")

    return send_file(
        path,
        as_attachment=True,
        download_name=evidence["filename"],
        # Tell the browser not to guess a type from the contents.
        mimetype="application/octet-stream",
    )
