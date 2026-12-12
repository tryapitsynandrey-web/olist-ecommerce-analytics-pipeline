"""End-to-end runs of the pipeline against a scratch PostgreSQL database."""

from __future__ import annotations

import copy

import pandas as pd
import pytest

from analysis.utils.sql_loader import get_sql_path, load_queries
from src.core.data_provider import schema_ready
from src.core.metrics import kpi_snapshot
from src.pipeline.run import EXIT_MISSING_DATA, EXIT_OK, EXIT_QUALITY_FAILED, run_pipeline
from tests.conftest import TABLES, write_dataset


def _quiet(_):
    pass


def _count(conn, table: str) -> int:
    with conn.cursor() as cursor:
        cursor.execute(f"SELECT COUNT(*) FROM {table}")
        return cursor.fetchone()[0]


def _variant(tmp_path, file_name: str, extra_row: list[str]):
    tables = copy.deepcopy(TABLES)
    tables[file_name].append(extra_row)
    return write_dataset(tmp_path / "bad", tables)


def test_clean_dataset_builds_schema_and_views(scratch_db, dataset):
    assert run_pipeline(scratch_db, dataset, echo=_quiet) == EXIT_OK
    assert _count(scratch_db, "olist.orders") == 5
    assert _count(scratch_db, "olist.order_items") == 6
    assert _count(scratch_db, "olist.vw_order_fact") == 5


def test_dashboard_numbers_match_hand_calculation(scratch_db, dataset):
    run_pipeline(scratch_db, dataset, echo=_quiet)
    monthly_sql, category_sql, _ = load_queries(get_sql_path("sql/analysis/06_dashboard_inputs.sql"))
    monthly = pd.read_sql(monthly_sql, scratch_db, parse_dates=["purchase_month"])

    jan, feb = monthly.to_dict("records")
    # Jan: o1 (110, delivered on the promised day, so on time) + o2 (77, late).
    assert (jan["orders_placed"], jan["delivered_orders"], float(jan["gmv"])) == (2, 2, 187.0)
    assert (jan["deliveries_with_dates"], jan["on_time_deliveries"]) == (2, 1)
    # Feb: o3 (220, on time), o4 cancelled, o5 delivered without a delivery date.
    assert (feb["orders_placed"], feb["delivered_orders"], float(feb["gmv"])) == (3, 2, 264.0)
    assert (feb["deliveries_with_dates"], feb["on_time_deliveries"]) == (1, 1)

    snap = kpi_snapshot(monthly, min_orders=1)
    assert snap.gmv_change_pct == pytest.approx((264 - 187) / 187 * 100)
    assert snap.on_time_change_pp == pytest.approx(50.0)
    assert snap.not_delivered_share == pytest.approx(100 / 3)

    categories = pd.read_sql(category_sql, scratch_db)
    assert categories.iloc[0]["category_english"] == "bed_bath_table"
    assert "cama_mesa_banho" not in set(categories["category_english"])


def test_negative_price_fails_the_gate_and_keeps_the_previous_load(scratch_db, dataset, tmp_path):
    assert run_pipeline(scratch_db, dataset, echo=_quiet) == EXIT_OK
    bad = _variant(tmp_path, "olist_order_items_dataset.csv", ["o3", "2", "p1", "s1", "", "-5.00", "0.00"])

    lines = []
    assert run_pipeline(scratch_db, bad, echo=lines.append) == EXIT_QUALITY_FAILED
    assert any("Negative price or freight" in line and "FAIL (1 rows)" in line for line in lines)
    assert _count(scratch_db, "olist.order_items") == 6
    assert _count(scratch_db, "olist.vw_order_fact") == 5


def test_duplicate_order_is_reported_by_the_gate_not_a_key_error(scratch_db, tmp_path):
    bad = _variant(tmp_path, "olist_orders_dataset.csv", TABLES["olist_orders_dataset.csv"][1])
    lines = []
    assert run_pipeline(scratch_db, bad, echo=lines.append) == EXIT_QUALITY_FAILED
    assert any("Duplicate orders: FAIL" in line for line in lines)


def test_missing_csv_stops_before_any_write(scratch_db, dataset):
    (dataset / "olist_sellers_dataset.csv").unlink()
    lines = []
    assert run_pipeline(scratch_db, dataset, echo=lines.append) == EXIT_MISSING_DATA
    assert "olist_sellers_dataset.csv" in lines[0]
    with scratch_db.cursor() as cursor:
        cursor.execute("SELECT COUNT(*) FROM information_schema.schemata WHERE schema_name = 'olist'")
        assert cursor.fetchone()[0] == 0


def test_dashboard_sees_an_empty_database_as_not_built(scratch_db, dataset):
    assert schema_ready(scratch_db) is False
    run_pipeline(scratch_db, dataset, echo=_quiet)
    assert schema_ready(scratch_db) is True
