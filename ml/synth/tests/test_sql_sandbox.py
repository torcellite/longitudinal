"""Single-purpose unit tests for the RFC 001 Section 5 read-only SQL sandbox."""

from __future__ import annotations

import duckdb
import pytest

from ml.synth.duckdb_loader import execute_readonly_sql
from ml.synth.generator import ProfileGroundTruth


@pytest.mark.parametrize(
    "sql",
    [
        "DROP TABLE habits_daily",
        "DELETE FROM body_composition",
        "SET enable_external_access = true",
        "SELECT 1; SELECT 2",
        "SELECT * FROM read_csv('/etc/passwd')",
        "SELECT * FROM '/etc/passwd'",
        "COPY habits_daily TO '/tmp/leak.csv'",
        "",
    ],
)
def test_sandbox_blocks_disallowed_sql(
    eval_profile_with_meals: tuple[ProfileGroundTruth, duckdb.DuckDBPyConnection],
    sql: str,
) -> None:
    _, con = eval_profile_with_meals
    res = execute_readonly_sql(con, sql)
    assert res["ok"] is False


def test_sandbox_allows_replace_and_keywords_inside_string_literals(
    eval_profile_with_meals: tuple[ProfileGroundTruth, duckdb.DuckDBPyConnection],
) -> None:
    _, con = eval_profile_with_meals
    res = execute_readonly_sql(
        con,
        """
        SELECT REPLACE(source, '-', '_') AS s
        FROM body_composition
        WHERE COALESCE(comments, '') NOT ILIKE '%update%'
        LIMIT 2
        """,
    )
    assert res["ok"] is True and res["row_count"] == 2


def test_sandbox_enforces_max_rows_truncation(
    eval_profile_with_meals: tuple[ProfileGroundTruth, duckdb.DuckDBPyConnection],
) -> None:
    _, con = eval_profile_with_meals
    res = execute_readonly_sql(con, "SELECT date, habit FROM habits_daily", max_rows=5)
    assert res["ok"] is True and res["row_count"] == 5 and res["truncated"] is True
