"""stdio MCP server exposing guarded, read-only Postgres tools."""

from __future__ import annotations

import logging
import sys

from mcp.server.fastmcp import FastMCP

from . import db

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s %(levelname)s %(name)s: %(message)s",
    stream=sys.stderr,  # stdout carries the MCP protocol
)
logger = logging.getLogger(__name__)

mcp = FastMCP("pg-readonly")


def _settings() -> db.Settings:
    return db.Settings.from_env()


@mcp.tool()
def list_tables(schema: str = "public") -> list[dict]:
    """List tables and views in a schema."""
    return db.list_tables(_settings(), schema)


@mcp.tool()
def describe_table(table: str, schema: str = "public") -> list[dict]:
    """Column names, types and nullability for a table."""
    return db.describe_table(_settings(), table, schema)


@mcp.tool()
def sample_rows(table: str, schema: str = "public", n: int = 5) -> dict:
    """Return up to n (max 50) rows from a table to see what the data looks like."""
    return db.sample_rows(_settings(), table, schema, n)


@mcp.tool()
def query(sql: str, max_rows: int = 100) -> dict:
    """Run one read-only SQL statement (SELECT/WITH/VALUES/TABLE/SHOW/EXPLAIN).

    Results are capped at max_rows and the statement has a server-side timeout.
    """
    return db.run_query(_settings(), sql, max_rows)


def main() -> None:
    logger.info("Starting pg-readonly MCP server (stdio)")
    mcp.run(transport="stdio")


if __name__ == "__main__":
    main()
