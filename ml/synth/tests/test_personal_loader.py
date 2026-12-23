"""Single-purpose unit tests for personal biometrics, habits, supplements, and meals loaders."""

from __future__ import annotations

import datetime as dt
from collections.abc import Iterator

import duckdb
import pytest

from ml.synth.personal_loader import (
    load_body_composition,
    load_body_measurements,
    load_habits,
    load_lung_exhalation,
    load_meals,
    load_mental_wellbeing,
    load_supplements,
)
from ml.synth.schema import SCHEMA_DDL


@pytest.fixture
def db_con() -> Iterator[duckdb.DuckDBPyConnection]:
    con = duckdb.connect(":memory:")
    con.execute(SCHEMA_DDL)
    try:
        yield con
    finally:
        con.close()


def test_load_habits_marks_dates_outside_active_window_null(
    db_con: duckdb.DuckDBPyConnection,
) -> None:
    hdr = [
        "Category",
        "Activity",
        "Weekly Goal",
        "Weekly Acceptable Target",
        "Tracking Start Date",
        "Tracking End Date",
        "2026-06-01",
        "2026-06-05",
        "2026-06-06",
        "2026-06-10",
    ]
    rows = [hdr, ["Essential", "Stretch", "5", "3", "2026-06-05", "2026-06-08", "", "TRUE", "", ""]]
    load_habits(db_con, rows)
    got = dict(db_con.execute("SELECT date, completed FROM habits_daily").fetchall())
    assert got == {
        dt.date(2026, 6, 1): None,
        dt.date(2026, 6, 5): True,
        dt.date(2026, 6, 6): False,
        dt.date(2026, 6, 10): None,
    }


def test_load_body_composition_inserts_dated_rows(db_con: duckdb.DuckDBPyConnection) -> None:
    hdr = ["Date", "Source", "Total Mass", "Lean", "Fat", "BMC", "RMR", "Comments"]
    rows = [hdr, ["2026-07-01", "SmartScale-BIA", "82.5", "60.1", "22.4", "", "1650", "steady"]]
    load_body_composition(db_con, rows)
    got = db_con.execute("SELECT source, total_mass_kg, comments FROM body_composition").fetchall()
    assert got == [("SmartScale-BIA", 82.5, "steady")]


def test_load_body_measurements_converts_inches_and_strips_deltas(
    db_con: duckdb.DuckDBPyConnection,
) -> None:
    rows = [
        ["", "All measurements are in inches."],
        ["Goal (18% BF)", "17", "34", "", "", ""],
        ["Date", "Left calf", "Waist", "", "Left calf", "Waist"],
        ["2026-07-01", "15.0", "36.0", "", "-2.0", "2.0"],
    ]
    load_body_measurements(db_con, rows)
    got = dict(db_con.execute("SELECT metric, value_cm FROM body_measurements").fetchall())
    assert got == {"Left Calf": 38.1, "Waist": 91.44}


def test_load_mental_wellbeing_inserts_enum_ratings(db_con: duckdb.DuckDBPyConnection) -> None:
    hdr = ["Date", "Emo", "FN", "Focus", "End", "Mood"]
    load_mental_wellbeing(db_con, [hdr, ["2026-07-01", "Always", "None", "Always", "Always", "ok"]])
    assert db_con.execute("SELECT food_noise FROM mental_wellbeing").fetchone() == ("None",)


def test_load_lung_exhalation_inserts_peak_flow(db_con: duckdb.DuckDBPyConnection) -> None:
    load_lung_exhalation(db_con, [["Date", "Liters / min"], ["2026-07-01", "425"]])
    assert db_con.execute("SELECT peak_flow_lpm FROM lung_exhalation").fetchone() == (425.0,)


def test_load_supplements_normalizes_mcg_and_mg(db_con: duckdb.DuckDBPyConnection) -> None:
    hdr = ["Date", "Creatine", "Steroid", "Other Changes"]
    load_supplements(db_con, [hdr, ["2026-07-01", "3000 mg", "320 mcg", "step down"]])
    got = dict(db_con.execute("SELECT item, dose_mg FROM supplements").fetchall())
    assert got == {"Creatine": 3000.0, "Steroid": 0.32}


def test_load_meals_sets_null_time_for_overall_rating(db_con: duckdb.DuckDBPyConnection) -> None:
    hdr = ["Date", "Breakfast", "Breakfast Time", "Overall"]
    load_meals(db_con, [hdr, ["2026-07-01", "Nutritious", "09:15", "Good"]])
    got = db_con.execute(
        "SELECT meal_type, meal_time, expected_nutrition FROM meals ORDER BY meal_type"
    ).fetchall()
    assert got == [("breakfast", dt.time(9, 15), "Nutritious"), ("overall", None, "Good")]
