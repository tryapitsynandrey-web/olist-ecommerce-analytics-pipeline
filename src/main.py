"""Streamlit entry point: streamlit run src/main.py (from the repository root)."""

import streamlit as st

from src.core.data_provider import DataUnavailable, load_dashboard_data
from src.core.metrics import kpi_snapshot
from src.ui.dashboard import (
    findings,
    render_breakdowns,
    render_delivery,
    render_findings,
    render_header,
    render_kpis,
    render_monthly_table,
    render_trends,
)
from src.ui.style import apply_style

st.set_page_config(
    page_title="Olist e-commerce analytics",
    page_icon=":material/monitoring:",
    layout="wide",
    initial_sidebar_state="collapsed",
)


def main() -> None:
    apply_style()
    render_header(on_refresh=load_dashboard_data.clear)

    try:
        data = load_dashboard_data()
    except DataUnavailable as exc:
        st.error(str(exc), icon=":material/database_off:")
        st.stop()

    overview, delivery, table = st.tabs(
        [":material/dashboard: Overview", ":material/local_shipping: Delivery", ":material/table_chart: Monthly table"]
    )
    with overview:
        render_kpis(kpi_snapshot(data.monthly), data.monthly)
        render_trends(data.monthly)
        render_breakdowns(data.categories, data.states)
        render_findings(findings(data.monthly, data.categories, data.states))
    with delivery:
        render_delivery(data.monthly, data.states)
    with table:
        render_monthly_table(data.monthly)


main()
