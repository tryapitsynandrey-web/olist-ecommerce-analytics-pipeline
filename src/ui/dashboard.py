"""Streamlit components: KPI cards, charts and a findings list built only from computed numbers."""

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

MIN_MONTHS_PER_YEAR = 3
MIN_STATE_DELIVERIES = 500
CHART_HEIGHT = 320
SPARK_MONTHS = 12
ALL_TIME = "All time"
CHART_CONFIG = {"displayModeBar": False}
GMV_HOVER = "%{y}<br>R$ %{x:,.0f}<extra></extra>"


def _dark() -> bool:
    return st.context.theme.type == "dark"


def _accent() -> str:
    # Okabe-Ito blue is too dark on the dark background; sky blue from the same palette keeps 3:1.
    return "#56B4E9" if _dark() else "#0072B2"


def _second() -> str:
    # Okabe-Ito orange is under 3:1 on white; vermillion from the same palette is used there.
    return "#E69F00" if _dark() else "#D55E00"


def _brl(value: float, decimals: int = 0) -> str:
    return f"R$ {value:,.{decimals}f}"


def _signed(value: float | None, unit: str, decimals: int = 1) -> str | None:
    return None if value is None else f"{value:+.{decimals}f}{unit}"


def _style(fig, y_title: str | None, x_title: str | None = None):
    fig.update_layout(
        height=CHART_HEIGHT,
        margin=dict(l=8, r=8, t=8, b=8),
        showlegend=False,
        xaxis_title=x_title,
        yaxis_title=y_title,
        hoverlabel=dict(font_size=13),
        barcornerradius=6,
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(0,0,0,0)",
    )
    return fig


def _chart(fig, y_title: str | None, x_title: str | None = None) -> None:
    st.plotly_chart(_style(fig, y_title, x_title), width="stretch", config=CHART_CONFIG)


def periods(monthly: pd.DataFrame) -> list[str]:
    """periods — 'All time' plus every calendar year with at least MIN_MONTHS_PER_YEAR complete months."""
    years = complete_months(monthly)["purchase_month"].dt.year.value_counts()
    return [ALL_TIME, *(str(year) for year in sorted(years[years >= MIN_MONTHS_PER_YEAR].index))]


def months_for_period(monthly: pd.DataFrame, period: str | None) -> pd.DataFrame:
    """months_for_period — complete months with ratios, limited to one year unless 'All time'."""
    months = add_ratios(complete_months(monthly))
    if period in (None, ALL_TIME):
        return months
    return months[months["purchase_month"].dt.year == int(period)].reset_index(drop=True)


def render_header(on_refresh) -> None:
    left, right = st.columns([5, 1], vertical_alignment="bottom")
    with left:
        st.caption(":material/storefront: Olist marketplace · Brazil")
        st.title("E-commerce performance")
        with st.container(horizontal=True, gap="small"):
            st.badge("Public dataset", icon=":material/public:", color="blue")
            st.badge("Orders Sep 2016 – Oct 2018", icon=":material/calendar_month:", color="gray")
            st.badge("GMV = item price + freight", icon=":material/info:", color="gray")
    with right:
        st.button(
            "Refresh", icon=":material/refresh:", type="tertiary", on_click=on_refresh, help="Reload from PostgreSQL"
        )


def render_kpis(snapshot: KpiSnapshot | None, monthly: pd.DataFrame) -> None:
    if snapshot is None:
        st.info(
            f"No month has {MIN_MONTH_ORDERS} or more orders yet, so there is nothing to summarise.",
            icon=":material/hourglass_empty:",
        )
        return
    month = snapshot.month.strftime("%B %Y")
    st.subheader(f"{month} at a glance")
    spark = months_for_period(monthly, ALL_TIME).tail(SPARK_MONTHS)
    with st.container(horizontal=True, gap="medium"):
        st.metric(
            "Delivered GMV",
            _brl(snapshot.gmv),
            _signed(snapshot.gmv_change_pct, "%"),
            icon=":material/payments:",
            border=True,
            chart_data=spark["gmv"],
            chart_type="area",
        )
        st.metric(
            "Delivered orders",
            f"{snapshot.delivered_orders:,}",
            None if snapshot.delivered_orders_change is None else f"{snapshot.delivered_orders_change:+,}",
            icon=":material/package_2:",
            border=True,
            chart_data=spark["delivered_orders"],
            chart_type="area",
        )
        st.metric(
            "Average order value",
            "n/a" if snapshot.aov is None else _brl(snapshot.aov, 2),
            _signed(snapshot.aov_change_pct, "%"),
            icon=":material/shopping_bag:",
            border=True,
            chart_data=spark["aov"],
            chart_type="line",
        )
        st.metric(
            "Delivered on time",
            "n/a" if snapshot.on_time_rate is None else f"{snapshot.on_time_rate:.1f}%",
            _signed(snapshot.on_time_change_pp, " pp"),
            icon=":material/schedule:",
            border=True,
            chart_data=spark["on_time_rate"],
            chart_type="line",
        )
    note = "Change is against the previous month; sparklines show the last 12 complete months."
    if snapshot.not_delivered_share is not None:
        note += (
            f" {snapshot.not_delivered_share:.1f}% of {month} orders were not delivered when the snapshot was "
            "taken (in transit, cancelled or unavailable), so GMV for the last months is a lower bound."
        )
    st.caption(note)


@st.fragment
def render_trends(monthly: pd.DataFrame) -> None:
    if complete_months(monthly).empty:
        st.info("Not enough monthly data to draw trends.", icon=":material/hourglass_empty:")
        return
    choices = periods(monthly)
    head, picker = st.columns([3, 2], vertical_alignment="bottom")
    head.subheader("Monthly trends")
    period = ALL_TIME
    if len(choices) > 1:
        period = picker.segmented_control(
            "Period", choices, default=ALL_TIME, label_visibility="collapsed", key="trend_period"
        )
        st.caption("The period applies to the two charts below; the cards above always show the latest month.")
    months = months_for_period(monthly, period)
    left, right = st.columns(2)
    with left, st.container(border=True):
        st.markdown(":material/bar_chart: **Delivered GMV by purchase month**")
        fig = px.bar(months, x="purchase_month", y="gmv", color_discrete_sequence=[_accent()])
        fig.update_traces(hovertemplate="%{x|%b %Y}<br>R$ %{y:,.0f}<extra></extra>")
        _chart(fig, "GMV (R$)")
    with right, st.container(border=True):
        st.markdown(":material/show_chart: **Average order value**")
        fig = px.line(months, x="purchase_month", y="aov", markers=True, color_discrete_sequence=[_second()])
        fig.update_traces(hovertemplate="%{x|%b %Y}<br>R$ %{y:,.2f}<extra></extra>", line_width=2.5)
        _chart(fig, "AOV (R$)")
    dropped = len(monthly) - len(complete_months(monthly))
    if dropped:
        st.caption(f"{dropped} edge months with fewer than {MIN_MONTH_ORDERS} orders are left out of the charts.")


def _ranked_bar(frame: pd.DataFrame, label: str, color: str, hover: str, x_title: str, text: str) -> None:
    fig = px.bar(frame, x=frame.columns[1], y=label, orientation="h", color_discrete_sequence=[color])
    # Value labels on the bars, so the ranking can be read without hovering.
    fig.update_traces(hovertemplate=hover, texttemplate=text, textposition="outside", cliponaxis=False)
    fig.update_xaxes(range=[0, frame[frame.columns[1]].max() * 1.25])  # room for the longest label
    _chart(fig, None, x_title)


def render_breakdowns(categories: pd.DataFrame, states: pd.DataFrame) -> None:
    left, right = st.columns(2)
    with left, st.container(border=True):
        st.markdown(":material/category: **Top 10 categories by delivered GMV**")
        if categories.empty:
            st.info("No category data.", icon=":material/info:")
        else:
            top = categories.head(10).sort_values("gmv")
            top = pd.DataFrame({"category": top["category_english"].str.replace("_", " "), "gmv": top["gmv"]})
            _ranked_bar(top, "category", _accent(), GMV_HOVER, "GMV (R$)", "R$ %{x:.3s}")
    with right, st.container(border=True):
        st.markdown(":material/map: **Top 10 customer states by delivered GMV**")
        if states.empty:
            st.info("No state data.", icon=":material/info:")
        else:
            top = states.head(10).sort_values("gmv")[["customer_state", "gmv"]]
            _ranked_bar(
                top, "customer_state", _accent(), "%{y}<br>R$ %{x:,.0f}<extra></extra>", "GMV (R$)", "R$ %{x:.3s}"
            )


def render_findings(lines: list[str]) -> None:
    if not lines:
        return
    with st.container(border=True):
        st.markdown(":material/lightbulb: **What the data shows**")
        st.markdown("\n".join(f"- {line}" for line in lines))


def render_delivery(monthly: pd.DataFrame, states: pd.DataFrame) -> None:
    months = months_for_period(monthly, ALL_TIME)
    left, right = st.columns(2)
    with left, st.container(border=True):
        st.markdown(":material/local_shipping: **Delivered on or before the promised day**")
        fig = px.line(months, x="purchase_month", y="on_time_rate", markers=True, color_discrete_sequence=[_accent()])
        fig.update_traces(hovertemplate="%{x|%b %Y}<br>%{y:.1f}%<extra></extra>", line_width=2.5)
        fig.update_yaxes(range=[0, 100])
        _chart(fig, "On time (%)")
    with right, st.container(border=True):
        st.markdown(f":material/warning: **Late-delivery rate by state** ({MIN_STATE_DELIVERIES}+ deliveries)")
        late = _late_by_state(states)
        if late.empty:
            st.info("No state has enough deliveries yet.", icon=":material/info:")
        else:
            _ranked_bar(
                late[["customer_state", "late_rate"]],
                "customer_state",
                _second(),
                "%{y}<br>%{x:.1f}% late<extra></extra>",
                "Late deliveries (%)",
                "%{x:.1f}%",
            )
    st.caption(
        "On time means delivered on or before the estimated day shown at purchase, counted over delivered "
        "orders that have both dates; the state chart uses the same orders."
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
        lines.append(f"Across the whole period, {on_time:.1f}% of dated deliveries arrived on time.")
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
    table[["aov", "on_time_rate"]] = table[["aov", "on_time_rate"]].astype(float)
    columns = ["purchase_month", "orders_placed", "delivered_orders", "gmv", "aov", "on_time_rate"]
    head, action = st.columns([4, 1], vertical_alignment="bottom")
    head.subheader("Every purchase month")
    action.download_button(
        "CSV",
        table[columns].to_csv(index=False),  # full precision; only the on-screen GMV is rounded
        file_name="olist_monthly_kpis.csv",
        mime="text/csv",
        icon=":material/download:",
        type="secondary",
        width="stretch",
    )
    st.dataframe(
        table[columns].assign(gmv=table["gmv"].astype(float).round()),
        hide_index=True,
        width="stretch",
        height=35 * (len(table) + 1) + 3,
        column_config={
            "purchase_month": st.column_config.DateColumn("Month", format="MMM YYYY"),
            "orders_placed": st.column_config.NumberColumn("Orders placed", format="localized"),
            "delivered_orders": st.column_config.NumberColumn("Delivered", format="localized"),
            "gmv": st.column_config.NumberColumn("Delivered GMV (R$)", format="localized"),
            "aov": st.column_config.NumberColumn("AOV (R$)", format="%.2f"),
            "on_time_rate": st.column_config.ProgressColumn("On time (%)", format="%.1f%%", min_value=0, max_value=100),
        },
    )
