"""Static check that a SQL string is a single read-only statement.

This is a speed bump, not the security boundary. The boundary is the
database: every query runs inside a READ ONLY transaction (see db.py) and
the recommended deployment uses a role that only has SELECT. The guard
exists to give the model a clear error early and to reject obviously
wrong input (multiple statements, DDL, DML) before it reaches the server.
"""

from __future__ import annotations

import re

ALLOWED_LEADING = {"select", "with", "values", "table", "show", "explain"}

FORBIDDEN = {
    "insert", "update", "delete", "merge", "truncate", "drop", "alter", "create",
    "grant", "revoke", "copy", "vacuum", "analyze", "reindex", "cluster", "refresh",
}

_WORD = re.compile(r"[a-z_]+")


class UnsafeQueryError(ValueError):
    """Raised when a query is not a single read-only statement."""


def _strip_literals_and_comments(sql: str) -> str:
    """Blank out string literals, quoted identifiers and comments.

    Keeps the length and the structure of everything else so keyword and
    semicolon checks cannot be fooled by text inside a literal.
    """
    out: list[str] = []
    i, n = 0, len(sql)
    while i < n:
        ch = sql[i]
        nxt = sql[i + 1] if i + 1 < n else ""
        if ch == "-" and nxt == "-":
            j = sql.find("\n", i)
            i = n if j == -1 else j
            out.append(" ")
        elif ch == "/" and nxt == "*":
            depth, i = 1, i + 2
            while i < n and depth:
                if sql.startswith("/*", i):
                    depth, i = depth + 1, i + 2
                elif sql.startswith("*/", i):
                    depth, i = depth - 1, i + 2
                else:
                    i += 1
            out.append(" ")
        elif ch in ("'", '"'):
            quote, i = ch, i + 1
            while i < n:
                if sql[i] == quote:
                    if i + 1 < n and sql[i + 1] == quote:  # doubled quote escape
                        i += 2
                        continue
                    break
                i += 1
            i += 1
            out.append(" ")
        elif ch == "$":
            m = re.match(r"\$[A-Za-z_]*\$", sql[i:])
            if m:
                tag = m.group(0)
                end = sql.find(tag, i + len(tag))
                if end == -1:
                    raise UnsafeQueryError("Unterminated dollar-quoted string")
                i = end + len(tag)
                out.append(" ")
            else:
                out.append(ch)
                i += 1
        else:
            out.append(ch)
            i += 1
    return "".join(out)


def validate_read_only(sql: str) -> str:
    """Return the cleaned statement, or raise UnsafeQueryError."""
    if not sql or not sql.strip():
        raise UnsafeQueryError("Empty query")

    stripped = _strip_literals_and_comments(sql).strip()
    body = stripped.rstrip(";").strip()
    if ";" in body:
        raise UnsafeQueryError("Only one statement is allowed")

    words = _WORD.findall(body.lower())
    if not words or words[0] not in ALLOWED_LEADING:
        raise UnsafeQueryError(
            "Query must start with SELECT, WITH, VALUES, TABLE, SHOW or EXPLAIN"
        )
    bad = FORBIDDEN.intersection(words)
    if bad:
        raise UnsafeQueryError(f"Disallowed keyword: {sorted(bad)[0].upper()}")
    if re.search(r"\binto\b", body, re.IGNORECASE) and words[0] in {"select", "with"}:
        raise UnsafeQueryError("SELECT ... INTO is not allowed")
    return sql.strip().rstrip(";")
