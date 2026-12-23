"""Single-purpose unit tests for cardio and strength workout CSV loaders."""

from __future__ import annotations

import datetime as dt
from collections.abc import Iterator

import duckdb
import pytest

from ml.synth.schema import SCHEMA_DDL
from ml.synth.workout_loader import load_strength, parse_cardio_records


@pytest.fixture
def db_con() -> Iterator[duckdb.DuckDBPyConnection]:
    con = duckdb.connect(":memory:")
    con.execute(SCHEMA_DDL)
    try:
        yield con
    finally:
        con.close()


def test_parse_cardio_records_parses_running_session() -> None:
    hdr = ["Date", "ExpD", "ExpT", "ExpP", "Dist", "Time", "Pace", "RPE", "Route"]
    row = ["2026-07-01", "5", "", "", "5.2", "0:30:00", "05:46", "8", "Trail"]
    rec = parse_cardio_records([hdr, row], "running")[0]
    assert (rec["distance_km"], rec["duration_sec"], rec["route"]) == (5.2, 1800, "Trail")


def test_parse_cardio_records_parses_jump_rope_count() -> None:
    hdr = ["Date", "ExpC", "ExpT", "ExpP", "Cnt", "Time", "Pace", "RPE"]
    row = ["2026-07-01", "500", "", "", "600", "0:18:00", "03:00", "5"]
    rec = parse_cardio_records([hdr, row], "jump_rope")[0]
    assert rec["count"] == 600


def test_parse_cardio_records_returns_empty_for_header_only_csv() -> None:
    assert parse_cardio_records([["Date", "Dist"]], "cycling") == []


def test_load_strength_flags_skipped_week_with_null_date(db_con: duckdb.DuckDBPyConnection) -> None:
    rows = [
        ["Routine Period", "2026", "Units: kg"],
        ["Exercise", "Set", "Measurements", "Week 2 (Skipped)", "Week 1 (2026-07-01)"],
        ["Squat", "1", "Weight", "50", "50"],
        ["", "", "Reps", "10", "10"],
        ["", "", "Volume", "500", "500"],
    ]
    load_strength(db_con, rows, "lower_body")
    got = db_con.execute(
        "SELECT week_num, skipped, date FROM strength_sets ORDER BY week_num"
    ).fetchall()
    assert got == [(1, False, dt.date(2026, 7, 1)), (2, True, None)]


def test_load_strength_converts_pounds_to_kilograms(db_con: duckdb.DuckDBPyConnection) -> None:
    rows = [
        ["Routine Period", "2026", "Units: lbs"],
        ["Exercise", "Set", "Measurements", "Week 1 (2026-07-01)"],
        ["Squat", "1", "Weight", "100"],
        ["", "", "Reps", "10"],
        ["", "", "Volume", "1000"],
    ]
    load_strength(db_con, rows, "lower_body")
    got = db_con.execute("SELECT weight_kg, volume_kg FROM strength_sets").fetchone()
    assert got == (45.359, 453.592)


def test_load_strength_attaches_gauge_week_and_session_comments(
    db_con: duckdb.DuckDBPyConnection,
) -> None:
    rows = [
        ["Routine Period", "2026", "Units: kg"],
        ["Exercise", "Set", "Measurements", "Week 1 (2026-07-01)"],
        ["-", "-", "Max RPE gauge week", "TRUE"],
        ["-", "-", "Comments", "Interrupted session"],
        ["Squat", "1", "Weight", "40"],
        ["", "", "Reps", "12"],
    ]
    load_strength(db_con, rows, "lower_body")
    got = db_con.execute(
        "SELECT max_rpe_gauge_week, session_comments FROM strength_sets"
    ).fetchone()
    assert got == (True, "Interrupted session")
