"""Utility for loading raw SQL query files from app/db/sql/."""

import os


# Resolve the sql directory relative to this file's location:
# app/utils/sql_loader.py  →  app/db/sql/
_SQL_DIR = os.path.join(os.path.dirname(__file__), "..", "db", "sql")


def load_sql(filename: str) -> str:
    """Read a .sql file from app/db/sql/ and return its contents as a string.

    Args:
        filename: Name of the SQL file (e.g. 'search_trains.sql').

    Returns:
        The SQL query string.

    Raises:
        FileNotFoundError: If the requested file does not exist in the sql directory.
    """
    path = os.path.normpath(os.path.join(_SQL_DIR, filename))
    try:
        with open(path, "r", encoding="utf-8") as fh:
            return fh.read()
    except FileNotFoundError:
        raise FileNotFoundError(
            f"SQL file '{filename}' not found in {os.path.normpath(_SQL_DIR)}"
        )
