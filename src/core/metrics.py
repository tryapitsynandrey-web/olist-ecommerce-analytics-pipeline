"""KPI arithmetic for the dashboard, kept free of Streamlit so it can be tested."""

from __future__ import annotations

from dataclasses import dataclass

import pandas as pd

# Months with fewer orders than this (Sep 2016 - Dec 2016, Sep 2018 onwards) are
# fragments at the edges of the snapshot, not trading months.
MIN_MONTH_ORDERS = 100


def pct_change(current: float, previous: float | None) -> float | None:
    """pct_change — percentage change, or None when there is no usable baseline."""
    if previous is None or pd.isna(previous) or previous == 0:
        return None
    return (current - previous) / previous * 100


def rate(part: float, whole: float) -> float | None:
    """rate — part / whole as a percentage, None for an empty denominator."""
    return None if not whole else part / whole * 100


def complete_months(monthly: pd.DataFrame, min_orders: int = MIN_MONTH_ORDERS) -> pd.DataFrame:
    """complete_months — rows of the monthly KPI frame with at least min_orders orders placed."""
    return monthly[monthly["orders_placed"] >= min_orders].sort_values("purchase_month").reset_index(drop=True)


def add_ratios(monthly: pd.DataFrame) -> pd.DataFrame:
    """add_ratios — AOV, on-time rate and not-delivered share for each month."""
    out = monthly.copy()
    out["aov"] = [g / n if n else None for g, n in zip(out["gmv"], out["delivered_orders"], strict=True)]
    out["on_time_rate"] = [
        rate(a, b) for a, b in zip(out["on_time_deliveries"], out["deliveries_with_dates"], strict=True)
    ]
    out["not_delivered_share"] = [
        rate(p - d, p) for p, d in zip(out["orders_placed"], out["delivered_orders"], strict=True)
    ]
    return out


@dataclass(frozen=True)
class KpiSnapshot:
    """KpiSnapshot — latest complete month against the month before it."""

    month: pd.Timestamp
    gmv: float
    gmv_change_pct: float | None
    delivered_orders: int
    delivered_orders_change: int | None
    aov: float | None
    aov_change_pct: float | None
    on_time_rate: float | None
    on_time_change_pp: float | None
    not_delivered_share: float | None


def kpi_snapshot(monthly: pd.DataFrame, min_orders: int = MIN_MONTH_ORDERS) -> KpiSnapshot | None:
    """kpi_snapshot — headline KPIs, or None when no month has enough orders."""
    months = add_ratios(complete_months(monthly, min_orders))
    if months.empty:
        return None
    last = months.iloc[-1]
    prev = months.iloc[-2] if len(months) > 1 else None

    def prior(column: str):
        return None if prev is None else prev[column]

    on_time_change = None
    if prev is not None and last["on_time_rate"] is not None and prev["on_time_rate"] is not None:
        on_time_change = last["on_time_rate"] - prev["on_time_rate"]

    return KpiSnapshot(
        month=pd.Timestamp(last["purchase_month"]),
        gmv=float(last["gmv"]),
        gmv_change_pct=pct_change(last["gmv"], prior("gmv")),
        delivered_orders=int(last["delivered_orders"]),
        delivered_orders_change=None if prev is None else int(last["delivered_orders"] - prev["delivered_orders"]),
        aov=last["aov"],
        aov_change_pct=pct_change(last["aov"], prior("aov")) if last["aov"] is not None else None,
        on_time_rate=last["on_time_rate"],
        on_time_change_pp=on_time_change,
        not_delivered_share=last["not_delivered_share"],
    )


def overall_on_time_rate(monthly: pd.DataFrame) -> float | None:
    """overall_on_time_rate — on-time share across every month in the frame."""
    return rate(monthly["on_time_deliveries"].sum(), monthly["deliveries_with_dates"].sum())
