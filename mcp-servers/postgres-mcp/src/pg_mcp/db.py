"""Database access: every call runs in a READ ONLY transaction."""

from __future__ import annotations

import os
from dataclasses import dataclass
from typing import Any

import psycopg
from psycopg import sql
from psycopg.rows import dict_row

from .guard import validate_read_only


@dataclass(frozen=True)
class Settings:
    database_url: str
    statement_timeout_ms: int = 5000
    max_rows: int = 200

    @classmethod
    def from_env(cls) -> "Settings":
        url = os.environ.get("DATABASE_URL")
        if not url:
            raise RuntimeError("DATABASE_URL is not set (see .env.example)")
        return cls(
            database_url=url,
            statement_timeout_ms=int(os.environ.get("PG_MCP_STATEMENT_TIMEOUT_MS", "5000")),
            max_rows=int(os.environ.get("PG_MCP_MAX_ROWS", "200")),
        )


def _connect(settings: Settings) -> psycopg.Connection:
    conn = psycopg.connect(settings.database_url, row_factory=dict_row)
    conn.read_only = True
    return conn


def _jsonable(value: Any) -> Any:
    if value is None or isinstance(value, (bool, int, float, str)):
        return value
    return str(value)  # Decimal, date, datetime, UUID, ...


def run_query(settings: Settings, query: str, max_rows: int | None = None) -> dict[str, Any]:
    """Run one validated read-only statement; cap rows and runtime."""
    cleaned = validate_read_only(query)
    limit = min(max_rows or settings.max_rows, settings.max_rows)
    with _connect(settings) as conn, conn.cursor() as cur:
        cur.execute(sql.SQL("SET LOCAL statement_timeout = {}").format(sql.Literal(settings.statement_timeout_ms)))
        cur.execute(cleaned)  # type: ignore[arg-type]
        rows = cur.fetchmany(limit + 1)
        truncated = len(rows) > limit
        rows = rows[:limit]
        return {
            "columns": [c.name for c in cur.description or []],
            "rows": [{k: _jsonable(v) for k, v in r.items()} for r in rows],
            "row_count": len(rows),
            "truncated": truncated,
        }


def list_tables(settings: Settings, schema: str = "public") -> list[dict[str, Any]]:
    with _connect(settings) as conn, conn.cursor() as cur:
        cur.execute(
            """
            SELECT table_name, table_type
            FROM information_schema.tables
            WHERE table_schema = %s
            ORDER BY table_name
            """,
            (schema,),
        )
        return cur.fetchall()


def describe_table(settings: Settings, table: str, schema: str = "public") -> list[dict[str, Any]]:
    with _connect(settings) as conn, conn.cursor() as cur:
        cur.execute(
            """
            SELECT column_name, data_type, is_nullable, column_default
            FROM information_schema.columns
            WHERE table_schema = %s AND table_name = %s
            ORDER BY ordinal_position
            """,
            (schema, table),
        )
        cols = cur.fetchall()
    if not cols:
        raise LookupError(f"Table {schema}.{table} not found or not visible to this role")
    return cols


def sample_rows(settings: Settings, table: str, schema: str = "public", n: int = 5) -> dict[str, Any]:
    describe_table(settings, table, schema)  # existence + visibility check
    n = max(1, min(n, 50))
    stmt = sql.SQL("SELECT * FROM {}.{} LIMIT {}").format(
        sql.Identifier(schema), sql.Identifier(table), sql.Literal(n)
    )
    with _connect(settings) as conn, conn.cursor() as cur:
        cur.execute(stmt)
        rows = cur.fetchall()
        return {
            "columns": [c.name for c in cur.description or []],
            "rows": [{k: _jsonable(v) for k, v in r.items()} for r in rows],
        }
