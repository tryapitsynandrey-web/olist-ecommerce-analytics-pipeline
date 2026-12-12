"""
SQL file loading and statement-splitting utilities.

The analysis SQL files in ``sql/analysis/`` follow a consistent convention:
each statement is prefixed by a numbered comment delimiter of the form::

    -- 1. Query description here
    SELECT ...;

    -- 2. Next query description
    SELECT ...;

``load_queries`` reads any such file and returns a list of ready-to-execute
statement strings in declaration order, suitable for passing directly to
``pandas.read_sql``.
"""

from __future__ import annotations

import re
from pathlib import Path

# Matches numbered comment headers: "-- 1.", "-- 12.", etc. (the delimiter).
_QUERY_HEADER = re.compile(r"--\s*\d+\.\s+(.*)")

# Root of the repository, resolved relative to this file's location.
# Structure: repo_root/analysis/utils/sql_loader.py → repo_root three levels up.
_REPO_ROOT = Path(__file__).resolve().parents[2]


def get_sql_path(relative_path: str) -> Path:
    """
    Resolve a SQL file path relative to the repository root.

    Parameters
    ----------
    relative_path : str
        Path to the SQL file relative to the repository root,
        e.g. ``"sql/analysis/01_revenue_and_aov_behavior.sql"``.

    Returns
    -------
    Path
        Absolute path to the SQL file.

    Raises
    ------
    FileNotFoundError
        If the resolved path does not point to an existing file.
    """
    path = _REPO_ROOT / relative_path
    if not path.is_file():
        raise FileNotFoundError(
            f"SQL file not found: {path}\n"
            f"(Resolved from repo root: {_REPO_ROOT})"
        )
    return path


def load_named_queries(sql_path: str | Path) -> list[tuple[str, str]]:
    """load_named_queries — ``(title, sql)`` pairs for every ``-- N. Title`` block in a file.

    Raises FileNotFoundError for a missing file and ValueError when the file
    has no numbered blocks, so a renamed or empty file cannot pass silently.
    """
    sql_path = Path(sql_path)
    if not sql_path.is_file():
        raise FileNotFoundError(f"SQL file not found: {sql_path}")

    blocks: list[tuple[str, list[str]]] = []
    for line in sql_path.read_text(encoding="utf-8").splitlines():
        header = _QUERY_HEADER.match(line.strip())
        if header:
            blocks.append((header.group(1).strip(), []))
        elif blocks:
            blocks[-1][1].append(line)

    statements = []
    for title, lines in blocks:
        body = "\n".join(lines).strip().rstrip(";").strip()
        if body:
            statements.append((title, body + ";"))

    if not statements:
        raise ValueError(
            f"No SQL statements found in {sql_path}. "
            "Ensure statements are prefixed with '-- N. Description' headers."
        )
    return statements


def load_queries(sql_path: str | Path) -> list[str]:
    """load_queries — the statements of a numbered SQL file, in file order, without titles.

    >>> path = get_sql_path("sql/analysis/01_revenue_and_aov_behavior.sql")
    >>> len(load_queries(path))
    3
    """
    return [sql for _, sql in load_named_queries(sql_path)]
