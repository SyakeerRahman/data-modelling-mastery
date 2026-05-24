"""Integrity tests for the Pebble & Co warehouse.

Run with: pytest tests/
Requires: python run.py has been executed at least once.
"""

from pathlib import Path

import duckdb
import pytest

DB_PATH = Path(__file__).resolve().parent.parent / "warehouse.duckdb"


@pytest.fixture(scope="module")
def con():
    if not DB_PATH.exists():
        pytest.skip(f"{DB_PATH} not built yet. Run `python run.py` first.")
    c = duckdb.connect(str(DB_PATH), read_only=True)
    yield c
    c.close()


def test_raw_loaded(con):
    tables = {r[0] for r in con.execute(
        "SELECT table_name FROM information_schema.tables WHERE table_schema='raw'"
    ).fetchall()}
    assert tables == {"customers", "products", "stores", "orders", "order_items"}


def test_no_orphan_order_items(con):
    n = con.execute("""
        SELECT COUNT(*) FROM staging.stg_order_items oi
        LEFT JOIN staging.stg_orders o ON oi.order_id = o.order_id
        WHERE o.order_id IS NULL
    """).fetchone()[0]
    assert n == 0, f"{n} order_items reference missing orders"


def test_dim_customer_surrogate_key_unique(con):
    n = con.execute("SELECT COUNT(*) - COUNT(DISTINCT customer_sk) FROM marts.dim_customer").fetchone()[0]
    assert n == 0


def test_fact_orders_has_no_null_keys(con):
    row = con.execute("""
        SELECT
          SUM(CASE WHEN order_date_sk IS NULL THEN 1 ELSE 0 END),
          SUM(CASE WHEN customer_sk   IS NULL THEN 1 ELSE 0 END),
          SUM(CASE WHEN product_sk    IS NULL THEN 1 ELSE 0 END),
          SUM(CASE WHEN store_sk      IS NULL THEN 1 ELSE 0 END)
        FROM marts.fact_orders
    """).fetchone()
    assert all(v == 0 for v in row), f"Null FK counts in fact_orders: {row}"


def test_fact_grain_is_order_item(con):
    n_items = con.execute("SELECT COUNT(*) FROM staging.stg_order_items").fetchone()[0]
    n_fact = con.execute("SELECT COUNT(*) FROM marts.fact_orders").fetchone()[0]
    assert n_items == n_fact, "fact_orders should have one row per order_item"
