"""Single-purpose unit tests for the Stage 1 DuckDB schema DDL and SQL sandbox."""

from __future__ import annotations

import pathlib
import re
from collections.abc import Iterator

import duckdb
import pytest

from ml.synth.schema import SCHEMA_DDL
from ml.synth.sql_sandbox import execute_readonly_sql

RFC_001_PATH = (
    pathlib.Path(__file__).resolve().parents[3] / "docs/rfcs/001-stage1-personal-format.md"
)


@pytest.fixture
def schema_con() -> Iterator[duckdb.DuckDBPyConnection]:
    con = duckdb.connect(":memory:")
    con.execute(SCHEMA_DDL)
    try:
        yield con
    finally:
        con.close()


def test_schema_ddl_matches_rfc_001_verbatim() -> None:
    rfc_text = RFC_001_PATH.read_text(encoding="utf-8")
    match = re.search(r"```sql\n(.*?)\n```", rfc_text, flags=re.S)
    assert match is not None
    assert SCHEMA_DDL.strip() == match.group(1).strip()


def test_schema_ddl_creates_exact_eleven_canonical_tables(
    schema_con: duckdb.DuckDBPyConnection,
) -> None:
    tables = {r[0] for r in schema_con.execute("SHOW TABLES").fetchall()}
    assert tables == {
        "habits_daily",
        "body_composition",
        "body_measurements",
        "mental_wellbeing",
        "lung_exhalation",
        "cardio_sessions",
        "strength_sets",
        "supplements",
        "meals",
        "sleep_periods",
        "daily_biometrics",
    }


def test_body_metric_enum_rejects_wrong_casing(schema_con: duckdb.DuckDBPyConnection) -> None:
    with pytest.raises(duckdb.ConversionException):
        schema_con.execute("INSERT INTO body_measurements VALUES ('2026-12-01', 'waist', 90.0)")


def test_body_measurements_check_rejects_nonpositive_value(
    schema_con: duckdb.DuckDBPyConnection,
) -> None:
    with pytest.raises(duckdb.ConstraintException):
        schema_con.execute("INSERT INTO body_measurements VALUES ('2026-12-01', 'Waist', -5.0)")


def test_wellbeing_enum_explicit_cast_preserves_declaration_order(
    schema_con: duckdb.DuckDBPyConnection,
) -> None:
    schema_con.executemany(
        "INSERT INTO mental_wellbeing (date, focus) VALUES (?, ?)",
        [
            ("2026-12-01", "None"),
            ("2026-12-02", "Only had it once or twice"),
            ("2026-12-03", "Missed it once or twice"),
            ("2026-12-04", "Always"),
        ],
    )
    res = execute_readonly_sql(
        schema_con,
        "SELECT COUNT(*) FROM mental_wellbeing "
        "WHERE focus >= 'Missed it once or twice'::wellbeing_level_enum",
    )
    assert res["ok"] is True and res["rows"] == [[2]]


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
def test_sandbox_blocks_disallowed_sql(schema_con: duckdb.DuckDBPyConnection, sql: str) -> None:
    res = execute_readonly_sql(schema_con, sql)
    assert res["ok"] is False


def test_sandbox_allows_replace_and_keywords_inside_string_literals(
    schema_con: duckdb.DuckDBPyConnection,
) -> None:
    schema_con.execute(
        "INSERT INTO body_composition (date, source, total_mass_kg, comments) "
        "VALUES ('2026-12-01', 'SmartScale-BIA', 80.5, 'no update needed')"
    )
    res = execute_readonly_sql(
        schema_con,
        """
        SELECT REPLACE(source, '-', '_') AS s
        FROM body_composition
        WHERE COALESCE(comments, '') ILIKE '%update%'
        """,
    )
    assert res["ok"] is True and res["rows"] == [["SmartScale_BIA"]]


def test_sandbox_returns_error_envelope_on_invalid_sql(
    schema_con: duckdb.DuckDBPyConnection,
) -> None:
    res = execute_readonly_sql(schema_con, "SELECT missing_col FROM body_composition")
    assert res["ok"] is False and res["error"] is not None


def test_sandbox_serializes_date_values_to_iso_strings(
    schema_con: duckdb.DuckDBPyConnection,
) -> None:
    schema_con.execute("INSERT INTO lung_exhalation VALUES ('2026-12-01', 420.0)")
    res = execute_readonly_sql(schema_con, "SELECT date, peak_flow_lpm FROM lung_exhalation")
    assert res["ok"] is True and res["rows"] == [["2026-12-01", 420.0]]


def test_sandbox_enforces_max_rows_truncation(schema_con: duckdb.DuckDBPyConnection) -> None:
    schema_con.executemany(
        "INSERT INTO lung_exhalation VALUES (?, ?)",
        [(f"2026-12-0{i}", 400.0 + i) for i in range(1, 8)],
    )
    res = execute_readonly_sql(
        schema_con, "SELECT date, peak_flow_lpm FROM lung_exhalation", max_rows=5
    )
    assert res["ok"] is True and res["row_count"] == 5 and res["truncated"] is True
