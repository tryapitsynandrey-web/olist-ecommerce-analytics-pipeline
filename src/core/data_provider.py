"""Data access for the dashboard: runs sql/analysis/06_dashboard_inputs.sql and caches the frames."""

from __future__ import annotations

import warnings
from dataclasses import dataclass

import pandas as pd
import psycopg2
import streamlit as st

from analysis.utils.sql_loader import get_sql_path, load_queries
from src.core.config import connection_params

DASHBOARD_SQL = "sql/analysis/06_dashboard_inputs.sql"


class DataUnavailable(Exception):
    """DataUnavailable — the database is unreachable or the pipeline has not been run."""


@dataclass(frozen=True)
class DashboardData:
    monthly: pd.DataFrame
    categories: pd.DataFrame
    states: pd.DataFrame


def schema_ready(conn) -> bool:
    """schema_ready — True once the pipeline has created the views the dashboard reads."""
    with conn.cursor() as cursor:
        cursor.execute("SELECT to_regclass('olist.vw_order_fact') IS NOT NULL")
        return cursor.fetchone()[0]


@st.cache_data(ttl=3600, show_spinner="Loading data from PostgreSQL")
def load_dashboard_data() -> DashboardData:
    """load_dashboard_data — the three dashboard frames, or DataUnavailable with a readable reason."""
    monthly_sql, category_sql, state_sql = load_queries(get_sql_path(DASHBOARD_SQL))
    params = connection_params()
    try:
        conn = psycopg2.connect(**params, connect_timeout=5)
    except psycopg2.OperationalError as exc:
        raise DataUnavailable(
            f"Cannot reach PostgreSQL at {params['host']}:{params['port']}/{params['dbname']}. "
            "Start it with `docker compose up -d --wait`."
        ) from exc
    try:
        if not schema_ready(conn):
            raise DataUnavailable("The olist schema is empty. Build it with `python -m src.pipeline`.")
        with warnings.catch_warnings():
            # pandas warns about raw DBAPI connections; psycopg2 works for read_sql.
            warnings.simplefilter("ignore", UserWarning)
            monthly = pd.read_sql(monthly_sql, conn, parse_dates=["purchase_month"])
            categories = pd.read_sql(category_sql, conn)
            states = pd.read_sql(state_sql, conn)
    finally:
        conn.close()
    return DashboardData(monthly, categories, states)
