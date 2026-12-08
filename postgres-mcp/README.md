# postgres-mcp

A small, read-only PostgreSQL MCP server. It gives an AI client four tools: `list_tables`, `describe_table`, `sample_rows`, and `query`.

This is a rewrite, not a port. An earlier private version accepted any string that started with `SELECT` and built some queries with f-strings. This one treats the model as an untrusted caller.

## Run it

```bash
createdb demo_shop && psql demo_shop -v reader_password=<choose-one> -f db/seed.sql
pip install -e . && cp .env.example .env     # set the password in DATABASE_URL
DATABASE_URL=postgresql://mcp_reader:<password>@localhost:5432/demo_shop pg-mcp
```

MCP client config (stdio):

```json
{ "mcpServers": { "postgres": { "command": "pg-mcp", "env": { "DATABASE_URL": "postgresql://mcp_reader:<password>@localhost:5432/demo_shop" } } } }
```

`db/seed.sql` builds a synthetic shop (50 customers, 12 products, 400 orders) with deterministic generated data, plus a `mcp_reader` role that only has `SELECT`.

## How a query is constrained

```mermaid
flowchart LR
    A[MCP client] -->|sql| B[guard.py<br/>single statement,<br/>SELECT-family only]
    B --> C[READ ONLY transaction<br/>statement_timeout<br/>fetchmany cap+1]
    C --> D[(Postgres<br/>role: SELECT only)]
```

| Layer | What it stops | Where |
|---|---|---|
| Static guard | Multiple statements, DML/DDL keywords, `SELECT ... INTO`, `FOR UPDATE`. Literals and comments are blanked first so `'; DROP'` inside a string is fine. | `guard.py` |
| Read-only transaction | Any write, even if the guard is bypassed | `db.py`, tested in `test_database_enforces_read_only_even_if_guard_is_bypassed` |
| Timeout and row cap | Runaway queries; default 5 s and 200 rows, `truncated: true` when capped | `db.py` |
| DB role | Reads of anything not granted | `db/seed.sql` |

## Design decisions and trade-offs

- **The guard is a speed bump, not the boundary.** A tokenizer cannot cover all of Postgres's grammar, so the read-only transaction and the role do the real work. The guard exists to give the model a fast, readable error.
- **Denylist false positives.** A bare column named `update` or `copy` is rejected; quote it (`"update"`). I chose that over missing a write inside a CTE.
- **Schema tools use `information_schema`,** so they only show what the role can see, and `sample_rows` composes identifiers with `psycopg.sql.Identifier` instead of string formatting.
- **One connection per call.** Simple and safe under stdio; a pool would help only if this ran as a shared HTTP service.

## Tests

`pytest` runs 31 unit tests without a database. With `DATABASE_URL` set to the seeded database it runs 41, including a real stdio MCP round trip, the timeout, and the row cap. CI runs all 41 against a Postgres 16 service container.

## What I'd do next

- Per-tool `EXPLAIN` cost limit to refuse plans over a threshold before running them.
- HTTP transport with auth and a connection pool for multi-user use.
- Query audit log (statement hash, duration, row count) with no result data.
