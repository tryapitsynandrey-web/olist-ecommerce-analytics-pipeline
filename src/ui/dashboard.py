"""Streamlit components: KPI row, charts and a findings list built only from computed numbers."""

from __future__ import annotations

import pandas as pd
import plotly.express as px
import streamlit as st

from src.core.metrics import (
    MIN_MONTH_ORDERS,
    KpiSnapshot,
    add_ratios,
    complete_months,
    overall_on_time_rate,
    rate,
)

ACCENT = "#0072B2"
SECOND = "#E69F00"
MIN_STATE_DELIVERIES = 500
CHART_HEIGHT = 340


def _brl(value: float, decimals: int = 0) -> str:
    return f"R$ {value:,.{decimals}f}"


def _signed(value: float | None, unit: str, decimals: int = 1) -> str | None:
    return None if value is None else f"{value:+.{decimals}f}{unit}"


def _style(fig, y_title: str, x_title: str | None = None):
    fig.update_layout(
        height=CHART_HEIGHT,
        margin=dict(l=8, r=8, t=8, b=8),
        showlegend=False,
        xaxis_title=x_title,
        yaxis_title=y_title,
        hoverlabel=dict(font_size=13),
    )
    return fig


def render_kpis(snapshot: KpiSnapshot | None) -> None:
    if snapshot is None:
        st.info(f"No month has {MIN_MONTH_ORDERS} or more orders yet, so there is nothing to summarise.")
        return
    month = snapshot.month.strftime("%B %Y")
    st.subheader(f"Latest complete month: {month}")
    st.caption("Change is against the previous month. Months are purchase months.")
    cols = st.columns(4)
    cols[0].metric("Delivered GMV", _brl(snapshot.gmv), _signed(snapshot.gmv_change_pct, "%"))
    cols[1].metric(
        "Delivered orders",
        f"{snapshot.delivered_orders:,}",
        None if snapshot.delivered_orders_change is None else f"{snapshot.delivered_orders_change:+,}",
    )
    cols[2].metric(
        "Average order value",
        "n/a" if snapshot.aov is None else _brl(snapshot.aov, 2),
        _signed(snapshot.aov_change_pct, "%"),
    )
    cols[3].metric(
        "Delivered on time",
        "n/a" if snapshot.on_time_rate is None else f"{snapshot.on_time_rate:.1f}%",
        _signed(snapshot.on_time_change_pp, " pp"),
    )
    if snapshot.not_delivered_share is not None:
        st.caption(
            f"{snapshot.not_delivered_share:.1f}% of {month} orders were not delivered when the snapshot was "
            "taken (in transit, cancelled or unavailable), so GMV for the last months is a lower bound."
        )


def render_trends(monthly: pd.DataFrame) -> None:
    months = add_ratios(complete_months(monthly))
    if months.empty:
        st.info("Not enough monthly data to draw trends.")
        return
    left, right = st.columns(2)
    with left:
        st.markdown("**Delivered GMV by purchase month**")
        fig = px.bar(months, x="purchase_month", y="gmv", color_discrete_sequence=[ACCENT])
        fig.update_traces(hovertemplate="%{x|%b %Y}<br>R$ %{y:,.0f}<extra></extra>")
        st.plotly_chart(_style(fig, "GMV (R$)"), width="stretch")
    with right:
        st.markdown("**Average order value**")
        fig = px.line(months, x="purchase_month", y="aov", markers=True, color_discrete_sequence=[SECOND])
        fig.update_traces(hovertemplate="%{x|%b %Y}<br>R$ %{y:,.2f}<extra></extra>")
        st.plotly_chart(_style(fig, "AOV (R$)"), width="stretch")
    dropped = len(monthly) - len(months)
    if dropped:
        st.caption(f"{dropped} edge months with fewer than {MIN_MONTH_ORDERS} orders are left out of the charts.")


def render_breakdowns(categories: pd.DataFrame, states: pd.DataFrame) -> None:
    left, right = st.columns(2)
    with left:
        st.markdown("**Top 10 categories by delivered GMV**")
        if categories.empty:
            st.info("No category data.")
        else:
            top = categories.head(10).sort_values("gmv")
            top = top.assign(category_english=top["category_english"].str.replace("_", " "))
            fig = px.bar(top, x="gmv", y="category_english", orientation="h", color_discrete_sequence=[ACCENT])
            fig.update_traces(hovertemplate="%{y}<br>R$ %{x:,.0f}<extra></extra>")
            st.plotly_chart(_style(fig, None, "GMV (R$)"), width="stretch")
    with right:
        st.markdown("**Top 10 customer states by delivered GMV**")
        if states.empty:
            st.info("No state data.")
        else:
            top = states.head(10).sort_values("gmv")
            fig = px.bar(top, x="gmv", y="customer_state", orientation="h", color_discrete_sequence=[ACCENT])
            fig.update_traces(hovertemplate="%{y}<br>R$ %{x:,.0f}<extra></extra>")
            st.plotly_chart(_style(fig, None, "GMV (R$)"), width="stretch")


def render_delivery(monthly: pd.DataFrame, states: pd.DataFrame) -> None:
    months = add_ratios(complete_months(monthly))
    left, right = st.columns(2)
    with left:
        st.markdown("**Delivered on or before the promised date**")
        fig = px.line(months, x="purchase_month", y="on_time_rate", markers=True, color_discrete_sequence=[ACCENT])
        fig.update_traces(hovertemplate="%{x|%b %Y}<br>%{y:.1f}%<extra></extra>")
        fig.update_yaxes(range=[0, 100])
        st.plotly_chart(_style(fig, "On time (%)"), width="stretch")
    with right:
        st.markdown(f"**Late-delivery rate by state** (states with {MIN_STATE_DELIVERIES}+ deliveries)")
        late = _late_by_state(states)
        if late.empty:
            st.info("No state has enough deliveries yet.")
        else:
            fig = px.bar(late, x="late_rate", y="customer_state", orientation="h", color_discrete_sequence=[SECOND])
            fig.update_traces(hovertemplate="%{y}<br>%{x:.1f}% late<extra></extra>")
            st.plotly_chart(_style(fig, None, "Late deliveries (%)"), width="stretch")
    st.caption(
        "On time means delivered to the customer on or before the estimated date shown at purchase. "
        "Delivered orders with a missing delivery date are excluded from both numerator and denominator."
    )


def _late_by_state(states: pd.DataFrame) -> pd.DataFrame:
    eligible = states[states["deliveries_with_dates"] >= MIN_STATE_DELIVERIES].copy()
    eligible["late_rate"] = [
        rate(a, b) for a, b in zip(eligible["late_deliveries"], eligible["deliveries_with_dates"], strict=True)
    ]
    return eligible.sort_values("late_rate").tail(10)


def findings(monthly: pd.DataFrame, categories: pd.DataFrame, states: pd.DataFrame) -> list[str]:
    """findings — plain statements read off the data; no advice that the data cannot support."""
    months = complete_months(monthly)
    if months.empty:
        return []
    lines = []
    peak = months.loc[months["gmv"].idxmax()]
    lines.append(f"Peak month by delivered GMV: {peak['purchase_month']:%B %Y} ({_brl(peak['gmv'])}).")
    total_gmv = monthly["gmv"].sum()
    if not categories.empty and total_gmv:
        top = categories.iloc[0]
        lines.append(
            f"Largest category: {top['category_english'].replace('_', ' ')}, "
            f"{rate(top['gmv'], total_gmv):.1f}% of delivered GMV."
        )
    if not states.empty and total_gmv:
        top_state = states.iloc[0]
        share = rate(top_state["gmv"], total_gmv)
        lines.append(f"{top_state['customer_state']} customers account for {share:.1f}% of delivered GMV.")
    on_time = overall_on_time_rate(monthly)
    if on_time is not None:
        lines.append(f"Across the whole period, {on_time:.1f}% of delivered orders arrived on time.")
    late = _late_by_state(states)
    if not late.empty:
        worst = late.iloc[-1]
        lines.append(
            f"Highest late-delivery rate among states with {MIN_STATE_DELIVERIES}+ deliveries: "
            f"{worst['customer_state']} ({worst['late_rate']:.1f}%)."
        )
    return lines


def render_monthly_table(monthly: pd.DataFrame) -> None:
    table = add_ratios(monthly).sort_values("purchase_month", ascending=False)
    st.dataframe(
        table[["purchase_month", "orders_placed", "delivered_orders", "gmv", "aov", "on_time_rate"]],
        hide_index=True,
        width="stretch",
        column_config={
            "purchase_month": st.column_config.DateColumn("Month", format="MMM YYYY"),
            "orders_placed": st.column_config.NumberColumn("Orders placed", format="%d"),
            "delivered_orders": st.column_config.NumberColumn("Delivered", format="%d"),
            "gmv": st.column_config.NumberColumn("Delivered GMV (R$)", format="%.0f"),
            "aov": st.column_config.NumberColumn("AOV (R$)", format="%.2f"),
            "on_time_rate": st.column_config.NumberColumn("On time (%)", format="%.1f"),
        },
    )
