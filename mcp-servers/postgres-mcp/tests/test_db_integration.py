"""Needs a live Postgres seeded with db/seed.sql. Skipped without DATABASE_URL."""

import os

import pytest

from pg_mcp import db
from pg_mcp.guard import UnsafeQueryError

pytestmark = [
    pytest.mark.integration,
    pytest.mark.skipif(not os.environ.get("DATABASE_URL"), reason="DATABASE_URL not set"),
]


@pytest.fixture
def settings():
    return db.Settings.from_env()


def test_list_tables(settings):
    names = {t["table_name"] for t in db.list_tables(settings, "shop")}
    assert {"customers", "products", "orders"} <= names


def test_describe_table(settings):
    cols = {c["column_name"] for c in db.describe_table(settings, "orders", "shop")}
    assert cols == {"id", "customer_id", "product_id", "quantity", "ordered_at"}


def test_describe_missing_table(settings):
    with pytest.raises(LookupError):
        db.describe_table(settings, "nope", "shop")


def test_query_aggregate(settings):
    out = db.run_query(
        settings,
        "SELECT region, count(*) AS n FROM shop.customers GROUP BY region ORDER BY region",
    )
    assert out["columns"] == ["region", "n"]
    assert sum(r["n"] for r in out["rows"]) == 50
    assert out["truncated"] is False


def test_row_cap_sets_truncated(settings):
    out = db.run_query(settings, "SELECT * FROM shop.orders", max_rows=10)
    assert out["row_count"] == 10 and out["truncated"] is True


def test_guard_blocks_before_database(settings):
    with pytest.raises(UnsafeQueryError):
        db.run_query(settings, "DELETE FROM shop.orders")


def test_database_enforces_read_only_even_if_guard_is_bypassed(settings):
    """The guard is a speed bump; the READ ONLY transaction is the boundary."""
    import psycopg

    with db._connect(settings) as conn, conn.cursor() as cur:
        with pytest.raises(psycopg.errors.ReadOnlySqlTransaction):
            cur.execute("CREATE TEMP TABLE bypass (id int)")


def test_statement_timeout(settings):
    import psycopg

    short = db.Settings(settings.database_url, statement_timeout_ms=50, max_rows=10)
    with pytest.raises(psycopg.errors.QueryCanceled):
        db.run_query(short, "SELECT pg_sleep(2)")


def test_sample_rows_caps_n(settings):
    out = db.sample_rows(settings, "orders", "shop", n=9999)
    assert len(out["rows"]) == 50
