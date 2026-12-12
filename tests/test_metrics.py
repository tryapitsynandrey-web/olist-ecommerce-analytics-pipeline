"""KPI arithmetic and the findings text, without a database."""

from __future__ import annotations

import pandas as pd
import pytest

from src.core.metrics import add_ratios, complete_months, kpi_snapshot, overall_on_time_rate, pct_change
from src.ui.dashboard import ALL_TIME, findings, months_for_period, periods


def _monthly(rows):
    columns = [
        "purchase_month",
        "orders_placed",
        "delivered_orders",
        "gmv",
        "deliveries_with_dates",
        "on_time_deliveries",
    ]
    frame = pd.DataFrame(rows, columns=columns)
    frame["purchase_month"] = pd.to_datetime(frame["purchase_month"])
    return frame


MONTHLY = _monthly(
    [
        ["2018-06-01", 6200, 6100, 1_000_000.0, 6090, 5800],
        ["2018-07-01", 6300, 6150, 1_020_000.0, 6140, 5600],
        ["2018-08-01", 6500, 6350, 985_000.0, 6340, 5680],
        ["2018-09-01", 16, 1, 150.0, 1, 1],
    ]
)


@pytest.mark.parametrize("previous", [None, 0, float("nan")])
def test_pct_change_has_no_value_without_a_baseline(previous):
    assert pct_change(10, previous) is None


def test_snapshot_skips_the_fragment_month_at_the_end():
    snap = kpi_snapshot(MONTHLY)
    assert snap.month == pd.Timestamp("2018-08-01")
    assert snap.gmv_change_pct == pytest.approx((985_000 - 1_020_000) / 1_020_000 * 100)
    assert snap.delivered_orders_change == 200


def test_on_time_change_is_in_percentage_points():
    snap = kpi_snapshot(MONTHLY)
    expected = 5680 / 6340 * 100 - 5600 / 6140 * 100
    assert snap.on_time_change_pp == pytest.approx(expected)
    assert snap.not_delivered_share == pytest.approx(150 / 6500 * 100)


def test_single_complete_month_has_no_changes():
    snap = kpi_snapshot(MONTHLY.iloc[[0]])
    assert (snap.gmv_change_pct, snap.delivered_orders_change, snap.on_time_change_pp) == (None, None, None)


def test_no_complete_month_gives_no_snapshot():
    assert kpi_snapshot(MONTHLY.iloc[[3]]) is None


def test_month_with_no_dated_deliveries_has_no_on_time_rate():
    frame = _monthly([["2018-01-01", 200, 0, 0.0, 0, 0]])
    ratios = add_ratios(frame).iloc[0]
    assert ratios["aov"] is None and ratios["on_time_rate"] is None


def test_overall_on_time_rate_pools_counts_not_monthly_rates():
    months = complete_months(MONTHLY)
    assert overall_on_time_rate(months) == pytest.approx((5800 + 5600 + 5680) / (6090 + 6140 + 6340) * 100)


def test_findings_only_state_computed_facts():
    categories = pd.DataFrame({"category_english": ["health_beauty"], "orders": [10], "gmv": [301_000.0]})
    states = pd.DataFrame(
        {
            "customer_state": ["SP", "RJ"],
            "delivered_orders": [9000, 600],
            "gmv": [1_500_000.0, 400_000.0],
            "deliveries_with_dates": [9000, 600],
            "late_deliveries": [500, 90],
        }
    )
    lines = findings(MONTHLY, categories, states)
    assert lines[0] == "Peak month by delivered GMV: July 2018 (R$ 1,020,000)."
    assert "health beauty, 10.0% of delivered GMV" in lines[1]
    assert lines[-1].endswith("RJ (15.0%).")


def test_findings_are_empty_without_complete_months():
    empty = pd.DataFrame(columns=["category_english", "orders", "gmv"])
    states = pd.DataFrame(
        columns=["customer_state", "delivered_orders", "gmv", "deliveries_with_dates", "late_deliveries"]
    )
    assert findings(MONTHLY.iloc[[3]], empty, states) == []


def test_periods_skip_years_with_too_few_complete_months():
    frame = _monthly(
        [
            ["2016-10-01", 265, 260, 46_000.0, 260, 250],
            ["2017-01-01", 750, 740, 127_000.0, 740, 700],
            ["2017-02-01", 1650, 1600, 271_000.0, 1600, 1500],
            ["2017-03-01", 2500, 2450, 414_000.0, 2450, 2300],
        ]
    )
    assert periods(frame) == [ALL_TIME, "2017"]


def test_months_for_period_filters_one_year_and_keeps_ratios():
    only_2018 = months_for_period(MONTHLY, "2018")
    assert list(only_2018["purchase_month"].dt.month) == [6, 7, 8]
    assert only_2018["aov"].iloc[0] == pytest.approx(1_000_000 / 6100)
    assert len(months_for_period(MONTHLY, ALL_TIME)) == 3
