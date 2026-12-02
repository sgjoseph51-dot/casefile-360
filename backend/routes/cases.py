"""
The web layer for cases: turn an HTTP request into a service call, then
render a page.

Routes stay thin on purpose. If one grows past about fifteen lines, the extra
work almost always belongs in a service.
"""

from flask import Blueprint, redirect, render_template, request, url_for

from services import case_service, evidence_service

# A Blueprint is Flask's way of grouping related routes in their own file.
# Without it, every route in the project would have to live in app.py.
# app.py registers this blueprint, and these URLs become part of the app.
cases_bp = Blueprint("cases", __name__)


@cases_bp.route("/")
def dashboard():
    """The home page: counts and a list of cases."""
    # The route composes the two services rather than having one call the
    # other: cases and evidence stay independent of each other.
    counts = case_service.dashboard_counts()
    counts["evidence"] = evidence_service.evidence_counts()["evidence"]
    cases = case_service.list_cases()
    return render_template("dashboard.html", counts=counts, cases=cases)


@cases_bp.route("/cases")
def list_cases():
    """The full case list."""
    cases = case_service.list_cases()
    return render_template("cases.html", cases=cases)


@cases_bp.route("/cases/new", methods=["GET", "POST"])
def new_case():
    """Show the new-case form, and handle it when submitted.

    One URL, two methods. GET means the browser is asking for the form.
    POST means the user has filled it in and pressed the button. Without
    methods=["GET", "POST"], Flask allows GET only and the submit fails
    with "405 Method Not Allowed".

    TODO 6 of 7: handle the POST.

      - request.form is a dict of what the user typed, keyed by the name
        attribute in the HTML input. Read title, severity, owner and summary:

            title = request.form.get("title", "")

        .get() with a default avoids a crash when a field is missing.

      - Call case_service.create_case(...) inside a try block, because it
        raises ValueError when the input is invalid:

            try:
                case_id = case_service.create_case(title, severity, owner, summary)
            except ValueError as error:
                return render_template("case_new.html", error=str(error))

      - On success, redirect rather than rendering a page:

            return redirect(url_for("cases.detail", case_id=case_id))

        Redirecting after a successful POST means a page refresh does not
        submit the form a second time. url_for() builds the URL from the
        function name, so the link still works if the URL ever changes.
    """
    if request.method == "POST":
        # request.form is keyed by the name attribute on each HTML input.
        # .get() with a default avoids KeyError if a field is missing.
        title = request.form.get("title", "")
        severity = request.form.get("severity", "Medium")
        # An empty text box submits "", which should be stored as NULL,
        # not as an empty string. "or None" does that conversion.
        owner = request.form.get("owner") or None
        summary = request.form.get("summary") or None

        try:
            case_id = case_service.create_case(title, severity, owner, summary)
        except ValueError as error:
            # Redisplay the form with the message, rather than crashing.
            return render_template("case_new.html", error=str(error))

        # Redirect after a successful POST so refreshing the page does not
        # submit the form a second time.
        return redirect(url_for("cases.detail", case_id=case_id))
    return render_template("case_new.html")


@cases_bp.route("/cases/<case_id>")
def detail(case_id):
    """One case.

    The angle brackets in the URL make case_id a variable: a request for
    /cases/NC-001 calls this function with case_id="NC-001".

    TODO 7 of 7.

      - Fetch the case with case_service.get_case(case_id).
      - If it is None, return a not-found page with a 404 status code:

            return render_template("not_found.html", case_id=case_id), 404

        That number is the HTTP status. Returning 200 for a page that says
        "not found" misleads browsers, search engines and your own tests.
      - Otherwise render case_detail.html with the case.
    """
    case = case_service.get_case(case_id)
    if case is None:
        # The 404 is the HTTP status code. Returning 200 with a page that
        # says "not found" misleads browsers, crawlers and tests alike.
        return render_template("not_found.html", case_id=case_id), 404
    return render_template("case_detail.html", case=case)
