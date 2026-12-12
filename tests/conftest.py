"""Shared fixtures: a tiny synthetic Olist-shaped dataset and an optional scratch database."""

from __future__ import annotations

import csv
import os
import uuid
from pathlib import Path

import psycopg2
import pytest

from src.core.config import connection_params

# Five orders over two months. Expected numbers are worked out in test_pipeline_db.py.
TABLES = {
    "olist_customers_dataset.csv": [
        ["customer_id", "customer_unique_id", "customer_zip_code_prefix", "customer_city", "customer_state"],
        ["c1", "u1", "01001", "sao paulo", "SP"],
        ["c2", "u2", "20001", "rio de janeiro", "RJ"],
        ["c3", "u3", "01002", "sao paulo", "SP"],
        ["c4", "u4", "30001", "belo horizonte", "MG"],
    ],
    "olist_products_dataset.csv": [
        [
            "product_id",
            "product_category_name",
            "product_name_lenght",
            "product_description_lenght",
            "product_photos_qty",
            "product_weight_g",
            "product_length_cm",
            "product_height_cm",
            "product_width_cm",
        ],
        ["p1", "cama_mesa_banho", "40", "300", "1", "500", "20", "10", "15"],
        ["p2", "beleza_saude", "35", "200", "2", "200", "10", "5", "5"],
        ["p3", "", "", "", "", "", "", "", ""],
    ],
    "olist_sellers_dataset.csv": [
        ["seller_id", "seller_zip_code_prefix", "seller_city", "seller_state"],
        ["s1", "13001", "campinas", "SP"],
    ],
    "product_category_name_translation.csv": [
        ["product_category_name", "product_category_name_english"],
        ["cama_mesa_banho", "bed_bath_table"],
        ["beleza_saude", "health_beauty"],
    ],
    "olist_orders_dataset.csv": [
        [
            "order_id",
            "customer_id",
            "order_status",
            "order_purchase_timestamp",
            "order_approved_at",
            "order_delivered_carrier_date",
            "order_delivered_customer_date",
            "order_estimated_delivery_date",
        ],
        ["o1", "c1", "delivered", "2018-01-10 10:00:00", "", "", "2018-01-20 15:30:00", "2018-01-20 00:00:00"],
        ["o2", "c2", "delivered", "2018-01-12 10:00:00", "", "", "2018-01-30 12:00:00", "2018-01-25 00:00:00"],
        ["o3", "c3", "delivered", "2018-02-03 10:00:00", "", "", "2018-02-08 12:00:00", "2018-02-20 00:00:00"],
        ["o4", "c4", "canceled", "2018-02-05 10:00:00", "", "", "", "2018-02-22 00:00:00"],
        ["o5", "c1", "delivered", "2018-02-10 10:00:00", "", "", "", "2018-02-25 00:00:00"],
    ],
    "olist_order_items_dataset.csv": [
        ["order_id", "order_item_id", "product_id", "seller_id", "shipping_limit_date", "price", "freight_value"],
        ["o1", "1", "p1", "s1", "", "100.00", "10.00"],
        ["o2", "1", "p2", "s1", "", "50.00", "5.00"],
        ["o2", "2", "p2", "s1", "", "20.00", "2.00"],
        ["o3", "1", "p1", "s1", "", "200.00", "20.00"],
        ["o4", "1", "p2", "s1", "", "30.00", "3.00"],
        ["o5", "1", "p3", "s1", "", "40.00", "4.00"],
    ],
    "olist_order_payments_dataset.csv": [
        ["order_id", "payment_sequential", "payment_type", "payment_installments", "payment_value"],
        ["o1", "1", "credit_card", "1", "110.00"],
        ["o2", "1", "boleto", "1", "77.00"],
        ["o3", "1", "credit_card", "3", "220.00"],
        ["o4", "1", "voucher", "1", "33.00"],
        ["o5", "1", "credit_card", "1", "44.00"],
    ],
    "olist_order_reviews_dataset.csv": [
        [
            "review_id",
            "order_id",
            "review_score",
            "review_comment_title",
            "review_comment_message",
            "review_creation_date",
            "review_answer_timestamp",
        ],
        ["r1", "o1", "5", "", "", "2018-01-16 00:00:00", "2018-01-17 00:00:00"],
        ["r2", "o2", "2", "", "atrasou", "2018-01-31 00:00:00", "2018-02-01 00:00:00"],
        ["r3", "o3", "4", "", "", "2018-02-09 00:00:00", "2018-02-10 00:00:00"],
    ],
}


def write_dataset(folder: Path, tables: dict[str, list[list[str]]] = TABLES) -> Path:
    folder.mkdir(parents=True, exist_ok=True)
    for name, rows in tables.items():
        with open(folder / name, "w", newline="", encoding="utf-8") as handle:
            csv.writer(handle).writerows(rows)
    return folder


@pytest.fixture
def dataset(tmp_path: Path) -> Path:
    return write_dataset(tmp_path / "olist")


@pytest.fixture
def scratch_db():
    """scratch_db — connection to a throwaway database; skipped when PostgreSQL is not reachable."""
    params = connection_params()
    try:
        admin = psycopg2.connect(**{**params, "dbname": "postgres"}, connect_timeout=3)
    except psycopg2.OperationalError:
        if os.environ.get("REQUIRE_DB") == "1":
            raise
        pytest.skip("PostgreSQL not reachable; start it with docker compose up -d --wait")
    admin.autocommit = True
    name = f"olist_test_{uuid.uuid4().hex[:8]}"
    with admin.cursor() as cursor:
        cursor.execute(f"CREATE DATABASE {name}")
    conn = psycopg2.connect(**{**params, "dbname": name})
    try:
        yield conn
    finally:
        conn.close()
        with admin.cursor() as cursor:
            cursor.execute(f"DROP DATABASE {name}")
        admin.close()
