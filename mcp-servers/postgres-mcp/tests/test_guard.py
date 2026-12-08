import pytest

from pg_mcp.guard import UnsafeQueryError, validate_read_only


@pytest.mark.parametrize(
    "sql",
    [
        "SELECT 1",
        "select * from shop.orders;",
        "  WITH t AS (SELECT 1 AS x) SELECT x FROM t",
        "VALUES (1), (2)",
        "TABLE shop.products",
        "SHOW search_path",
        "EXPLAIN SELECT * FROM shop.orders",
        "SELECT 'a;b' AS semicolon_in_literal",
        "SELECT 'DROP TABLE x' AS text_only",
        'SELECT "update" FROM t',
        "SELECT created_at, updated_by FROM t",
        "SELECT 1 -- DELETE FROM t",
        "SELECT /* ; DROP TABLE t */ 1",
        "SELECT $$ ; DROP TABLE t $$",
    ],
)
def test_accepts_read_only(sql):
    assert validate_read_only(sql)


@pytest.mark.parametrize(
    "sql",
    [
        "",
        "   ",
        "DROP TABLE shop.orders",
        "DELETE FROM shop.orders",
        "INSERT INTO shop.orders VALUES (1)",
        "UPDATE shop.orders SET quantity = 0",
        "SELECT 1; DROP TABLE shop.orders",
        "SELECT 1; SELECT 2",
        "WITH d AS (DELETE FROM shop.orders RETURNING *) SELECT * FROM d",
        "SELECT * INTO backup FROM shop.orders",
        "SELECT * FROM shop.orders FOR UPDATE",
        "COPY shop.orders TO '/tmp/x'",
        "SET ROLE postgres",
        "CREATE TABLE t (id int)",
        "EXPLAIN ANALYZE DELETE FROM shop.orders",
        "SELECT $x$ unterminated",
    ],
)
def test_rejects_unsafe(sql):
    with pytest.raises(UnsafeQueryError):
        validate_read_only(sql)


def test_trailing_semicolon_is_stripped():
    assert validate_read_only("SELECT 1;") == "SELECT 1"
