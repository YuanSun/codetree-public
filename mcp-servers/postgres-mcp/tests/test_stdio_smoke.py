"""Spawn the server over stdio and call it like a real MCP client would."""

import json
import os
import sys

import pytest
from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client

pytestmark = [
    pytest.mark.integration,
    pytest.mark.skipif(not os.environ.get("DATABASE_URL"), reason="DATABASE_URL not set"),
]


@pytest.mark.asyncio
async def test_tools_over_stdio():
    params = StdioServerParameters(
        command=sys.executable,
        args=["-m", "pg_mcp.server"],
        env={**os.environ},
    )
    async with stdio_client(params) as (read, write):
        async with ClientSession(read, write) as session:
            await session.initialize()
            tools = {t.name for t in (await session.list_tools()).tools}
            assert tools == {"list_tables", "describe_table", "sample_rows", "query"}

            ok = await session.call_tool("query", {"sql": "SELECT count(*) AS n FROM shop.orders"})
            assert json.loads(ok.content[0].text)["rows"][0]["n"] == 400

            bad = await session.call_tool("query", {"sql": "DROP TABLE shop.orders"})
            assert bad.isError
