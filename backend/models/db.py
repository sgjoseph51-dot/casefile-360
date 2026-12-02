"""
The only file that opens a database connection.

Everything else in models/ imports get_connection() from here. Nothing
outside models/ imports this file at all.
"""

import sqlite3

from config import DATABASE_PATH, SCHEMA_PATH


def get_connection():
    """Open a connection to the SQLite database.

    Two settings worth knowing about:

    row_factory = sqlite3.Row makes rows behave like dictionaries, so you can
    write row["title"] instead of row[1]. Column numbers break the moment
    someone adds a column; names do not.

    PRAGMA foreign_keys = ON tells SQLite to actually enforce the foreign keys
    in the schema. SQLite leaves this off by default, which surprises people:
    without it you can insert evidence for a case that does not exist.
    """
    connection = sqlite3.connect(DATABASE_PATH)
    connection.row_factory = sqlite3.Row
    connection.execute("PRAGMA foreign_keys = ON")
    return connection


def init_database():
    """Create the database file and its tables, if they do not exist yet.

    Safe to run repeatedly: every CREATE TABLE in schema.sql says
    IF NOT EXISTS, so running this on an existing database changes nothing.
    """
    schema_sql = SCHEMA_PATH.read_text(encoding="utf-8")
    connection = get_connection()
    try:
        connection.executescript(schema_sql)
        connection.commit()
    finally:
        # finally means this runs whether or not the lines above raised an
        # error. An unclosed connection can leave the database file locked.
        connection.close()
    return DATABASE_PATH
