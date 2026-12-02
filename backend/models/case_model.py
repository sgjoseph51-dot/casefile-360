"""
Database access for cases. This layer only reads and writes rows.

It does not decide anything: no validation, no generating IDs, no business
rules. Those belong in services/case_service.py. Keeping this file dull is
the point, because it means every SQL statement in the project is in models/.
"""

from models.db import get_connection


def get_all_cases():
    """Return every case, newest first.

    This one is written for you as the worked example. Read it closely,
    because the two gaps below follow the same four steps:

        1. open a connection
        2. run a SQL statement
        3. collect the result
        4. close the connection and return
    """
    connection = get_connection()
    try:
        rows = connection.execute(
            """
            SELECT case_id, title, status, severity, owner, opened_at, summary
            FROM cases
            ORDER BY opened_at DESC
            """
        ).fetchall()
        # fetchall() gives a list of sqlite3.Row objects. Converting each to a
        # plain dict means the rest of the app never has to know we used SQLite.
        return [dict(row) for row in rows]
    finally:
        connection.close()


def get_case(case_id):
    """Return one case as a dict, or None if no case has that ID.

    TODO 1 of 3.

    Follow get_all_cases() above, with three differences:

      - Add a WHERE clause: WHERE case_id = ?
      - Pass the value as a tuple, the second argument to execute():
            connection.execute(sql, (case_id,))
        The trailing comma matters. (case_id) is just a value in brackets;
        (case_id,) is a tuple with one item, which is what execute() expects.
      - Use .fetchone() instead of .fetchall(), since you want one row.
        fetchone() returns None when nothing matches, so guard for that
        before calling dict() on it.

    Why the question mark? Never build SQL by joining strings together:

        # dangerous, never do this
        connection.execute("SELECT * FROM cases WHERE case_id = '" + case_id + "'")

    If case_id came from a web form, someone could type a value that changes
    what the statement does. That is SQL injection. The ? placeholder hands
    the value to SQLite separately from the statement, so it can only ever be
    treated as a value. Expect to be asked about this in an interview.
    """
    connection = get_connection()
    try:
        row = connection.execute(
            """
            SELECT case_id, title, status, severity, owner, opened_at, summary
            FROM cases
            WHERE case_id = ?
            """,
            (case_id,),
        ).fetchone()
        # fetchone() returns None when nothing matched, and dict(None) would
        # raise TypeError, so check before converting.
        return dict(row) if row else None
    finally:
        connection.close()


def create_case(case):
    """Insert one case. Takes a dict with the keys the cases table needs.

    TODO 2 of 3.

    The statement you need:

        INSERT INTO cases (case_id, title, status, severity, owner, opened_at, summary)
        VALUES (?, ?, ?, ?, ?, ?, ?)

    Pass the seven values as a tuple in the same order, reading them out of
    the case dict: (case["case_id"], case["title"], ...).

    Two things this function must do that get_all_cases() does not:

      - Call connection.commit() after the INSERT. Without it, SQLite throws
        your change away when the connection closes. Forgetting commit() is
        the single most common reason a beginner's insert "does not work".
      - Return something useful. Return the case_id you just inserted.
    """
    connection = get_connection()
    try:
        connection.execute(
            """
            INSERT INTO cases (case_id, title, status, severity, owner, opened_at, summary)
            VALUES (?, ?, ?, ?, ?, ?, ?)
            """,
            (
                case["case_id"],
                case["title"],
                case["status"],
                case["severity"],
                case["owner"],
                case["opened_at"],
                case["summary"],
            ),
        )
        # Without commit() SQLite discards the insert when the connection
        # closes. No error is raised: the row simply never appears.
        connection.commit()
        return case["case_id"]
    finally:
        connection.close()


def count_cases_by_status():
    """Return a dict like {"Open": 2, "Investigating": 1}, for the dashboard.

    TODO 3 of 3. Leave this one until the first two work.

    The SQL does the counting for you:

        SELECT status, COUNT(*) AS total FROM cases GROUP BY status

    Then turn the rows into a dict with a comprehension:

        return {row["status"]: row["total"] for row in rows}

    Doing the count in SQL rather than in Python matters once a table is
    large: the database counts without sending you every row.
    """
    connection = get_connection()
    try:
        rows = connection.execute(
            """
            SELECT status, COUNT(*) AS total
            FROM cases
            GROUP BY status
            """
        ).fetchall()
        return {row["status"]: row["total"] for row in rows}
    finally:
        connection.close()
