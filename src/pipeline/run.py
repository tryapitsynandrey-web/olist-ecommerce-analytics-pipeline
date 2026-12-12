"""Build the olist schema in one transaction: tables, load, quality gate, constraints, views."""

from __future__ import annotations

from pathlib import Path

from src.core.config import REPO_ROOT
from src.pipeline.loader import load_tables, missing_files, parse_copy_file
from src.pipeline.quality import CheckResult, run_checks

SQL_DIR = REPO_ROOT / "sql"
DEFAULT_DATA_DIR = REPO_ROOT / "data" / "raw" / "olist"

EXIT_OK = 0
EXIT_QUALITY_FAILED = 1
EXIT_MISSING_DATA = 2


def _run_file(cursor, relative_path: str) -> None:
    cursor.execute((SQL_DIR / relative_path).read_text(encoding="utf-8"))


def _report(results: list[CheckResult], echo) -> None:
    for result in results:
        status = "pass" if result.passed else f"FAIL ({result.failing_rows} rows)"
        echo(f"  {result.file_name} / {result.title}: {status}")
        for row in result.sample:
            echo(f"      {row}")


def run_pipeline(conn, data_dir: Path = DEFAULT_DATA_DIR, echo=print) -> int:
    """run_pipeline — rebuild the schema; on a failed check nothing is committed.

    All CSVs are checked before the first write, and the whole build runs in
    one transaction, so a bad or partial input leaves the previous load intact.
    """
    specs = parse_copy_file(SQL_DIR / "load" / "01_bulk_insert_data.sql")
    missing = missing_files(specs, data_dir)
    if missing:
        echo(f"Missing input files in {data_dir}: {', '.join(missing)}")
        echo("Download them first: python scripts/get_data.py --download")
        return EXIT_MISSING_DATA

    with conn.cursor() as cursor:
        echo("Creating schema and tables")
        _run_file(cursor, "ddl/01_create_schema.sql")
        _run_file(cursor, "ddl/02_create_tables.sql")

        echo(f"Loading CSVs from {data_dir}")
        for table, rows in load_tables(cursor, specs, data_dir).items():
            echo(f"  {table}: {rows:,} rows")

        echo("Running data-quality checks")
        results = run_checks(cursor, sorted((SQL_DIR / "tests").glob("*.sql")))
        _report(results, echo)
        if not all(result.passed for result in results):
            conn.rollback()
            echo("Data-quality gate failed; rolled back, the database is unchanged.")
            return EXIT_QUALITY_FAILED

        echo("Adding keys, foreign keys and indexes")
        _run_file(cursor, "ddl/03_add_constraints.sql")

        echo("Creating views")
        for view in sorted((SQL_DIR / "views").glob("*.sql")):
            _run_file(cursor, f"views/{view.name}")

    conn.commit()
    echo(f"Done: {len(results)} checks passed, {len(specs)} tables loaded.")
    return EXIT_OK
