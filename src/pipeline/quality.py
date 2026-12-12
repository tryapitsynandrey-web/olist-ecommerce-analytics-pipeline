"""Data-quality gate: every check is a query that returns the rows breaking a rule."""

from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path

from analysis.utils.sql_loader import load_named_queries

SAMPLE_ROWS = 5


@dataclass
class CheckResult:
    """CheckResult — outcome of one numbered query in a sql/tests file."""

    file_name: str
    title: str
    failing_rows: int
    sample: list[tuple] = field(default_factory=list)

    @property
    def passed(self) -> bool:
        return self.failing_rows == 0


def run_checks(cursor, test_files: list[Path]) -> list[CheckResult]:
    """run_checks — run every check in every file; raises if there is nothing to run."""
    if not test_files:
        raise ValueError("no data-quality files given; refusing to report a pass")
    results = []
    for path in test_files:
        for title, sql in load_named_queries(path):
            query = sql.rstrip(";")
            cursor.execute(f"SELECT COUNT(*) FROM ({query}) AS failing")
            failing = cursor.fetchone()[0]
            sample = []
            if failing:
                cursor.execute(f"SELECT * FROM ({query}) AS failing LIMIT {SAMPLE_ROWS}")
                sample = cursor.fetchall()
            results.append(CheckResult(path.name, title, failing, sample))
    return results
