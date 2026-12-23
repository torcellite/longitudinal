"""Read-only DuckDB SQL execution sandbox enforcing RFC 001 Section 5 guardrails."""

from __future__ import annotations

import datetime as dt
import re
from typing import Any

import duckdb

FORBIDDEN_SQL_RE = re.compile(
    r"\b(INSERT|UPDATE|DELETE|DROP|ALTER|CREATE|COPY|ATTACH|DETACH|PRAGMA|EXPORT|IMPORT|"
    r"TRUNCATE|MERGE|CALL|LOAD|INSTALL|READ_CSV|READ_CSV_AUTO|READ_PARQUET|"
    r"READ_JSON|READ_JSON_AUTO|READ_TEXT|READ_BLOB|GLOB)\b",
    re.IGNORECASE,
)
FILE_SCAN_RE = re.compile(r"\b(?:FROM|JOIN)\s+'", re.IGNORECASE)
SINGLE_QUOTED_RE = re.compile(r"'(?:''|[^'])*'")


def _error_result(message: str) -> dict[str, Any]:
    return {
        "tool": "run_sql",
        "ok": False,
        "columns": [],
        "rows": [],
        "row_count": 0,
        "truncated": False,
        "error": message,
    }


def _validate_readonly_sql(cleaned: str) -> tuple[str | None, str | None]:
    if not cleaned:
        return None, "Empty SQL query"

    no_trailing = cleaned[:-1].strip() if cleaned.endswith(";") else cleaned
    stripped = re.sub(r"--[^\n]*", " ", no_trailing)
    stripped = re.sub(r"/\*.*?\*/", " ", stripped, flags=re.S).strip()

    if FILE_SCAN_RE.search(stripped):
        return None, "Direct file path scans are not permitted"

    sanitized = SINGLE_QUOTED_RE.sub("''", stripped)
    if ";" in sanitized:
        return None, "Multiple SQL statements are not allowed"

    first_word = sanitized.split(None, 1)[0].upper() if sanitized else ""
    if first_word not in ("SELECT", "WITH"):
        return None, f"Only SELECT / WITH queries are permitted (got {first_word!r})"

    bad = FORBIDDEN_SQL_RE.search(sanitized)
    if bad:
        return None, f"Forbidden SQL keyword or function: {bad.group(1)}"
    return no_trailing, None


def execute_readonly_sql(
    con: duckdb.DuckDBPyConnection,
    sql: str,
    *,
    max_rows: int = 100,
) -> dict[str, Any]:
    """Execute a single read-only SELECT or WITH SQL query per RFC 001 Section 5.

    Args:
        con: Active DuckDB connection holding the loaded Stage 1 tables.
        sql: Candidate SQL string to validate and execute.
        max_rows: Maximum result rows returned before setting ``truncated=True``.

    Returns:
        Frozen ``run_sql`` result envelope dictionary with ``ok``, ``columns``,
        ``rows``, ``row_count``, ``truncated``, and ``error``.
    """
    statement, err = _validate_readonly_sql(sql.strip())
    if err is not None or statement is None:
        return _error_result(err or "Invalid SQL query")

    try:
        cur = con.execute(statement)
        cols = [d[0] for d in (cur.description or [])]
        fetched = cur.fetchmany(max_rows + 1)
    except duckdb.Error as exc:
        return _error_result(str(exc))

    truncated = len(fetched) > max_rows
    rows = [
        [v.isoformat() if isinstance(v, (dt.date, dt.datetime, dt.time)) else v for v in row]
        for row in fetched[:max_rows]
    ]
    return {
        "tool": "run_sql",
        "ok": True,
        "columns": cols,
        "rows": rows,
        "row_count": len(rows),
        "truncated": truncated,
        "error": None,
    }
