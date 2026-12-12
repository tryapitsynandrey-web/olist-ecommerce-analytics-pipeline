"""Render checks for Streamlit components with AppTest (no browser, no database)."""

from streamlit.testing.v1 import AppTest


def _trends_app(rows):
    def app(rows):
        import pandas as pd

        from src.ui.dashboard import render_trends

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
        render_trends(frame)

    return AppTest.from_function(app, kwargs={"rows": rows}).run()


def test_trends_draw_charts_when_no_single_year_qualifies_for_the_switch():
    # Two complete months in different years: no year switch, but both charts must still render.
    at = _trends_app(
        [
            ["2017-12-01", 500, 480, 80_000.0, 480, 450],
            ["2018-01-01", 600, 590, 95_000.0, 590, 560],
        ]
    )
    assert not at.exception
    assert len(at.get("plotly_chart")) == 2
    assert len(at.get("button_group")) == 0


def test_trends_show_the_year_switch_when_a_year_has_enough_months():
    rows = [[f"2018-0{m}-01", 500, 480, 80_000.0, 480, 450] for m in (1, 2, 3)]
    at = _trends_app(rows)
    assert not at.exception
    assert len(at.get("plotly_chart")) == 2
    assert len(at.get("button_group")) == 1
