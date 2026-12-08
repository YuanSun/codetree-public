# mcp-servers

Four [Model Context Protocol](https://modelcontextprotocol.io) servers that give an AI client controlled access to things I use every day: a database, a notes vault, and a browser. Each one is built around the same question: *what is the smallest capability I can hand to a model, and what stops it from doing more?*

| Server | Lang | What it gives the client | Tests |
|---|---|---|---|
| [`postgres-mcp`](postgres-mcp) | Python | Schema discovery and guarded read-only SQL | 41 (31 without a DB) |
| [`obsidian-vault-retrieval`](obsidian-vault-retrieval) | Python | Semantic search over a Markdown vault (pgvector + local embeddings) | 11 (chunker and hashing only) |
| [`obsidian-mcp`](obsidian-mcp) | Python | CRUD and keyword search through Obsidian's Local REST API | 9 (HTTP mocked) |
| [`chrome-bridge`](chrome-bridge) | Node | Read and, with permission, act on browser tabs you explicitly share | 131 |

## Problem

Giving an LLM tools usually means choosing between a toy and something that can do damage. These servers sit in between. Each one has an explicit permission model, bounded output, and tests for the failure paths, not only the happy path.

## Architecture

```mermaid
flowchart LR
    C[MCP client<br/>IDE or desktop app] -- stdio --> P[postgres-mcp]
    C -- stdio --> V[vault-mcp<br/>thin wrapper]
    C -- SSE --> O[obsidian-mcp]
    C -- stdio --> B[chrome-bridge server]
    P --> DB[(Postgres<br/>READ ONLY txn)]
    V -- HTTP --> A[query API<br/>FastAPI] --> PG[(Postgres + pgvector)]
    I[indexer<br/>watch, chunk, embed] --> PG
    I --> E[local embedding model]
    O -- HTTPS --> OB[Obsidian<br/>Local REST API]
    B -- ws 127.0.0.1 --> X[Chrome extension] --> T[shared tabs only]
```

## Run the tests locally

```bash
git clone https://github.com/YuanSun/codetree-public && cd codetree-public/mcp-servers
make test                          # Python + Node; needs Python 3.11+ and Node 22
DATABASE_URL=... make test-postgres   # optional: adds the 10 Postgres integration tests
```

Setup for each server is in its own README. Every secret is read from the environment; each folder has a `.env.example`.

## Design decisions and trade-offs

- **Enforce at the lowest layer.** `postgres-mcp` validates SQL in Python, but the guarantee comes from a READ ONLY transaction and a SELECT-only role. The Python check only gives the model a clear error faster.
- **Opt-in per site, per tab, per time window.** `chrome-bridge` shares only tabs you click, turns actions off after 10 minutes, and wraps page text as untrusted data. This lowers prompt-injection risk; it doesn't remove it, and the README says so.
- **Split the heavy parts from the stdio wrapper.** In `obsidian-vault-retrieval` the indexer and API run on one machine while the MCP wrapper installs with only `mcp` and `httpx`, so a laptop client stays light.
- **Content hashing for incremental indexing.** Unchanged chunks are not re-embedded, which keeps a re-scan of a large vault cheap.
- **Local embeddings** (any OpenAI-compatible endpoint) so notes never leave the machine.

## Known gaps

- `obsidian-vault-retrieval`: the indexer, API and MCP wiring have not been run against a live Postgres and embedding server. The chunker and hashing are unit tested. Treat the rest as scaffolding.
- `chrome-bridge`: tested with a mock extension and a fake Chrome API, not inside real Chrome. The manual checklist is in `chrome-bridge/docs/verification.md`.
- `obsidian-mcp`: turns TLS verification off by default for the plugin's self-signed localhost certificate (`OBSIDIAN_VERIFY_TLS` to change).

## What I'd do next

- Run the vault indexer end to end in CI with a pgvector service container and a stub embedding server.
- A shared audit log format across servers: tool, argument hash, duration, outcome, no payloads.
- Streamable HTTP transport with auth for `postgres-mcp`.

MIT licensed.
