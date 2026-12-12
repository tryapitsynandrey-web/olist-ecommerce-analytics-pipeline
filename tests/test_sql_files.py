"""The SQL files the pipeline depends on parse the way the runner expects."""

from __future__ import annotations

import importlib.util
from pathlib import Path

import pytest

from analysis.utils.sql_loader import load_named_queries
from src.pipeline.loader import missing_files, parse_copy_file
from src.pipeline.quality import run_checks

ROOT = Path(__file__).resolve().parents[1]
LOAD_SQL = ROOT / "sql" / "load" / "01_bulk_insert_data.sql"


def test_load_file_covers_the_eight_tables_with_relative_paths():
    specs = parse_copy_file(LOAD_SQL)
    assert len(specs) == 8
    assert {spec.table for spec in specs} >= {"olist.orders", "olist.order_items", "olist.order_reviews"}
    assert all("/" not in spec.file_name for spec in specs)
    assert "/project/" not in LOAD_SQL.read_text()


def test_copy_spec_reads_from_stdin_with_the_file_options():
    orders = next(spec for spec in parse_copy_file(LOAD_SQL) if spec.table == "olist.orders")
    assert orders.copy_sql().startswith("COPY olist.orders(order_id,customer_id,")
    assert orders.copy_sql().endswith("FROM STDIN WITH (FORMAT csv, HEADER true, DELIMITER ',', NULL '')")


def test_unknown_statement_in_load_file_is_rejected(tmp_path):
    bad = tmp_path / "load.sql"
    bad.write_text("TRUNCATE olist.orders;\n")
    with pytest.raises(ValueError, match="load.sql:1"):
        parse_copy_file(bad)


def test_missing_files_lists_only_absent_csvs(dataset):
    (dataset / "olist_orders_dataset.csv").unlink()
    assert missing_files(parse_copy_file(LOAD_SQL), dataset) == ["olist_orders_dataset.csv"]


@pytest.mark.parametrize("path", sorted((ROOT / "sql" / "tests").glob("*.sql")), ids=lambda p: p.name)
def test_every_quality_file_has_numbered_checks(path):
    checks = load_named_queries(path)
    assert len(checks) >= 4
    assert all(sql.lstrip().upper().startswith("SELECT") for _, sql in checks)


def test_file_without_numbered_blocks_is_an_error(tmp_path):
    empty = tmp_path / "empty.sql"
    empty.write_text("-- nothing here\n")
    with pytest.raises(ValueError):
        load_named_queries(empty)


def test_quality_gate_refuses_to_pass_with_no_files():
    with pytest.raises(ValueError, match="refusing to report a pass"):
        run_checks(cursor=None, test_files=[])


def _get_data():
    spec = importlib.util.spec_from_file_location("get_data", ROOT / "scripts" / "get_data.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def test_get_data_flags_missing_and_altered_files(tmp_path):
    get_data = _get_data()
    (tmp_path / "olist_orders_dataset.csv").write_text("order_id\n")
    issues = get_data.problems(tmp_path)
    assert "checksum mismatch: olist_orders_dataset.csv" in issues
    assert "missing: olist_sellers_dataset.csv" in issues
    assert len(issues) == len(get_data.SHA256)
