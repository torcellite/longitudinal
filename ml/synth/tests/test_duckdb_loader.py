"""Single-purpose unit tests for the Stage 1 DuckDB directory loader orchestrator."""

from __future__ import annotations

import pathlib
from collections.abc import Iterator

import duckdb
import pytest

from ml.synth.duckdb_loader import load_csv_dir_to_duckdb


@pytest.fixture
def personal_only_con(tmp_path: pathlib.Path) -> Iterator[duckdb.DuckDBPyConnection]:
    (tmp_path / "habit_tracker.csv").write_text(
        "Category,Activity,Weekly Goal,Weekly Acceptable Target,Tracking Start Date,2026-07-01\n"
        "Essential,Read,5,3,2026-07-01,TRUE\n",
        encoding="utf-8",
    )
    (tmp_path / "habit_trends.csv").write_text(
        "Category,Activity,Weekly Goal,Weekly Acceptable Target,Review State,This Week\n"
        "Essential,Read,5,3,Steady,5\n",
        encoding="utf-8",
    )
    (tmp_path / "running.csv").write_text(
        "Date,Expected Distance (km),Expected Time,Expected Pace,"
        "Distance (km),Time,Pace,RPE,Route\n"
        "2026-07-01,5,,,5.0,0:30:00,06:00,7,Trail\n",
        encoding="utf-8",
    )
    (tmp_path / "strength_lower_body.csv").write_text(
        "Routine Period,2026,Units: kg\n"
        "Exercise,Set,Measurements,Week 1 (2026-07-01)\n"
        "Squat,1,Weight,60\n,,Reps,10\n,,Volume,600\n",
        encoding="utf-8",
    )
    con = load_csv_dir_to_duckdb(tmp_path)
    try:
        yield con
    finally:
        con.close()


@pytest.fixture
def personal_and_oura_con(tmp_path: pathlib.Path) -> Iterator[duckdb.DuckDBPyConnection]:
    (tmp_path / "running.csv").write_text(
        "Date,Expected Distance (km),Expected Time,Expected Pace,"
        "Distance (km),Time,Pace,RPE,Route\n"
        "2026-07-01,5,,,5.0,0:30:00,06:00,7,Trail\n",
        encoding="utf-8",
    )
    (tmp_path / "oura_sleep.csv").write_text(
        "day,bedtime_start,bedtime_end,type,total_sleep_duration,efficiency\n"
        "2026-07-01,2026-06-30T23:00:00,2026-07-01T07:00:00,long_sleep,26000,91\n",
        encoding="utf-8",
    )
    (tmp_path / "oura_daily_sleep.csv").write_text(
        "day,score\n2026-07-01,88\n",
        encoding="utf-8",
    )
    (tmp_path / "oura_workout.csv").write_text(
        "activity,day,startdatetime,enddatetime,distance,calories,intensity\n"
        "running,2026-07-01,2026-07-01T07:00:00,2026-07-01T07:30:00,5010,340,moderate\n",
        encoding="utf-8",
    )
    (tmp_path / "oura_heartrate.csv").write_text(
        "timestamp,bpm,source\n2026-07-01T07:15:00,154,workout\n",
        encoding="utf-8",
    )
    (tmp_path / "oura_personal_info.csv").write_text(
        "id,age,weight,height\npi_1,32,80,1.78\n",
        encoding="utf-8",
    )
    con = load_csv_dir_to_duckdb(tmp_path)
    try:
        yield con
    finally:
        con.close()


def test_personal_only_dir_ignores_habit_trends_distractor(
    personal_only_con: duckdb.DuckDBPyConnection,
) -> None:
    row = personal_only_con.execute("SELECT COUNT(*) FROM habits_daily").fetchone()
    assert row == (1,)


def test_personal_only_dir_derives_strength_routine_from_filename(
    personal_only_con: duckdb.DuckDBPyConnection,
) -> None:
    row = personal_only_con.execute("SELECT routine FROM strength_sets").fetchone()
    assert row == ("lower_body",)


def test_personal_only_dir_leaves_oura_tables_empty(
    personal_only_con: duckdb.DuckDBPyConnection,
) -> None:
    sleep_n = personal_only_con.execute("SELECT COUNT(*) FROM sleep_periods").fetchone()
    daily_n = personal_only_con.execute("SELECT COUNT(*) FROM daily_biometrics").fetchone()
    assert (sleep_n, daily_n) == ((0,), (0,))


def test_personal_only_dir_leaves_cardio_oura_columns_null(
    personal_only_con: duckdb.DuckDBPyConnection,
) -> None:
    row = personal_only_con.execute(
        "SELECT oura_active_kcal, oura_avg_hr_bpm FROM cardio_sessions"
    ).fetchone()
    assert row == (None, None)


def test_oura_dir_populates_sleep_periods_and_daily_biometrics(
    personal_and_oura_con: duckdb.DuckDBPyConnection,
) -> None:
    sleep_n = personal_and_oura_con.execute("SELECT COUNT(*) FROM sleep_periods").fetchone()
    score = personal_and_oura_con.execute("SELECT sleep_score FROM daily_biometrics").fetchone()
    assert (sleep_n, score) == ((1,), (88,))


def test_oura_dir_enriches_cardio_sessions_with_hr_and_calories(
    personal_and_oura_con: duckdb.DuckDBPyConnection,
) -> None:
    row = personal_and_oura_con.execute(
        "SELECT oura_active_kcal, oura_intensity, oura_avg_hr_bpm FROM cardio_sessions"
    ).fetchone()
    assert row == (340.0, "moderate", 154.0)


def test_oura_dir_does_not_expose_raw_heartrate_or_personal_info_tables(
    personal_and_oura_con: duckdb.DuckDBPyConnection,
) -> None:
    tables = {r[0] for r in personal_and_oura_con.execute("SHOW TABLES").fetchall()}
    assert "oura_heartrate" not in tables and "oura_personal_info" not in tables
