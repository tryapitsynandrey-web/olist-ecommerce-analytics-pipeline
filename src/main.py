"""Streamlit entry point: streamlit run src/main.py (from the repository root)."""

import streamlit as st

from src.core.data_provider import DataUnavailable, load_dashboard_data
from src.core.metrics import kpi_snapshot
from src.ui.dashboard import (
    findings,
    render_breakdowns,
    render_delivery,
    render_kpis,
    render_monthly_table,
    render_trends,
)

st.set_page_config(page_title="Olist e-commerce analytics", layout="wide", initial_sidebar_state="collapsed")


def main() -> None:
    st.title("Olist e-commerce analytics")
    st.caption(
        "Public Olist dataset (Brazil, orders from September 2016 to October 2018), loaded into PostgreSQL. "
        "GMV is item price plus freight on delivered orders, counted in the month the order was placed."
    )

    try:
        data = load_dashboard_data()
    except DataUnavailable as exc:
        st.error(str(exc))
        st.stop()

    overview, delivery, table = st.tabs(["Overview", "Delivery", "Monthly table"])
    with overview:
        render_kpis(kpi_snapshot(data.monthly))
        render_trends(data.monthly)
        render_breakdowns(data.categories, data.states)
        lines = findings(data.monthly, data.categories, data.states)
        if lines:
            st.markdown("**What the data shows**")
            st.markdown("\n".join(f"- {line}" for line in lines))
    with delivery:
        render_delivery(data.monthly, data.states)
    with table:
        render_monthly_table(data.monthly)


main()
