"""Single-purpose unit tests for Stage 1 scalar parsers, CSV readers, and role classifier."""

from __future__ import annotations

import datetime as dt
import pathlib

import pytest

from ml.synth.parsers import (
    classify_csv,
    parse_date,
    parse_dose_mg,
    parse_duration_sec,
    parse_ts,
    read_csv_dicts,
    read_csv_rows,
    to_float,
    to_int,
)


@pytest.mark.parametrize(
    ("raw", "expected"), [(" 42.5 ", 42.5), ("", None), ("   ", None), (None, None)]
)
def test_to_float_handles_numeric_and_blank_inputs(raw: str | None, expected: float | None) -> None:
    assert to_float(raw) == expected


@pytest.mark.parametrize(
    ("raw", "expected"), [("12.6", 13), ("12.4", 12), ("", None), (None, None)]
)
def test_to_int_rounds_numeric_and_handles_blank_inputs(
    raw: str | None, expected: int | None
) -> None:
    assert to_int(raw) == expected


def test_parse_date_parses_valid_iso_date() -> None:
    assert parse_date(" 2026-12-01 ") == dt.date(2026, 12, 1)


@pytest.mark.parametrize("raw", [None, "", "Goal (18% BF)", "12/01/2026"])
def test_parse_date_returns_none_for_non_iso_values(raw: str | None) -> None:
    assert parse_date(raw) is None


def test_parse_ts_normalizes_utc_z_timestamp_to_naive_datetime() -> None:
    assert parse_ts("2026-12-01T07:15:00Z") == dt.datetime(2026, 12, 1, 7, 15, 0)


def test_parse_ts_returns_none_for_blank_input() -> None:
    assert parse_ts("   ") is None


@pytest.mark.parametrize(
    ("raw", "expected"),
    [("1:02:03", 3723), ("05:48", 348), ("invalid", None), ("", None), (None, None)],
)
def test_parse_duration_sec_parses_hms_and_ms_formats(
    raw: str | None, expected: int | None
) -> None:
    assert parse_duration_sec(raw) == expected


@pytest.mark.parametrize(
    ("raw", "expected"),
    [
        ("5 mg", 5.0),
        ("320 mcg", 0.32),
        ("4.5 ug", 0.0045),
        ("3 g", 3000.0),
        ("210", 210.0),
        ("not-a-dose", None),
        ("", None),
    ],
)
def test_parse_dose_mg_converts_metric_units(raw: str, expected: float | None) -> None:
    assert parse_dose_mg(raw) == expected


def test_read_csv_rows_returns_raw_rows(tmp_path: pathlib.Path) -> None:
    csv_file = tmp_path / "sample.csv"
    csv_file.write_text("Date,Value\n2026-12-01,42\n", encoding="utf-8")
    assert read_csv_rows(csv_file) == [["Date", "Value"], ["2026-12-01", "42"]]


def test_read_csv_dicts_lowercases_keys_and_strips_values(tmp_path: pathlib.Path) -> None:
    csv_file = tmp_path / "sample.csv"
    csv_file.write_text(" Day , Score \n 2026-12-01 , 88 \n", encoding="utf-8")
    assert read_csv_dicts(csv_file) == [{"day": "2026-12-01", "score": "88"}]


@pytest.mark.parametrize(
    ("filename", "rows", "expected_role"),
    [
        (
            "habit_tracker.csv",
            [["Category", "Activity", "Weekly Goal", "Tracking Start Date", "2026-12-01"]],
            "habit_tracker",
        ),
        (
            "habit_trends.csv",
            [["Category", "Activity", "Weekly Goal", "Review State", "This Week"]],
            "ignore",
        ),
        (
            "body_composition.csv",
            [["Date", "Source", "Total Mass (kg)", "Lean Mass (kg)", "Fat Mass(kg)"]],
            "body_composition",
        ),
        (
            "body_measurements.csv",
            [
                ["", "All measurements are in inches."],
                ["Goal"],
                ["Date", "Neck", "Shoulder", "Chest", "Waist", "Hip"],
            ],
            "body_measurements",
        ),
        (
            "mental_wellbeing.csv",
            [["Date", "Emotion Regulation", "Food Noise Control", "Focus", "Endurance"]],
            "mental_wellbeing",
        ),
        ("lung_exhalation.csv", [["Date", "Liters / min"]], "lung_exhalation"),
        (
            "nutrition.csv",
            [["Date", "Breakfast", "Lunch", "Snack", "Dinner", "Overall"]],
            "meals",
        ),
        (
            "jump_rope.csv",
            [["Date", "Expected Count", "Expected Time", "Count", "Time", "Pace"]],
            "jump_rope",
        ),
        (
            "running.csv",
            [["Date", "Expected Distance (km)", "Time", "Distance", "Pace", "Route"]],
            "running",
        ),
        (
            "cycling.csv",
            [["Date", "Expected Distance (km)", "Time", "Distance", "Pace", "RPE"]],
            "cycling",
        ),
        (
            "strength_upper.csv",
            [
                ["Routine Period", "2026"],
                ["Exercise", "Set", "Measurements", "Week 1 (2026-12-01)"],
            ],
            "strength",
        ),
        (
            "supplements.csv",
            [["Date", "Creatine", "Other Changes"]],
            "supplements",
        ),
    ],
)
def test_classify_csv_detects_personal_tracker_roles(
    filename: str, rows: list[list[str]], expected_role: str
) -> None:
    assert classify_csv(pathlib.Path(filename), rows) == expected_role


@pytest.mark.parametrize(
    ("filename", "header", "expected_role"),
    [
        ("oura_sleep.csv", ["day", "bedtime_start", "total_sleep_duration", "type"], "oura_sleep"),
        ("oura_daily_sleep.csv", ["day", "score"], "oura_daily_sleep"),
        (
            "oura_daily_readiness.csv",
            ["day", "score", "temperature_deviation"],
            "oura_daily_readiness",
        ),
        ("oura_daily_activity.csv", ["day", "steps", "active_calories"], "oura_daily_activity"),
        ("oura_daily_stress.csv", ["day", "stress_high", "recovery_high"], "oura_daily_stress"),
        ("oura_daily_resilience.csv", ["day", "level"], "oura_daily_resilience"),
        ("oura_daily_spo2.csv", ["day", "breathing_disturbance_index"], "oura_daily_spo2"),
        (
            "oura_daily_cardiovascular_age.csv",
            ["day", "vascular_age"],
            "oura_daily_cardiovascular_age",
        ),
        ("oura_vo2_max.csv", ["day", "vo2_max"], "oura_vo2_max"),
        ("oura_enhanced_tag.csv", ["start_day", "end_day", "tag_type_code"], "oura_enhanced_tag"),
        ("oura_rest_mode_period.csv", ["start_day", "end_day"], "oura_rest_mode_period"),
        ("oura_workout.csv", ["activity", "day", "calories", "intensity"], "oura_workout"),
        ("oura_heartrate.csv", ["timestamp", "bpm", "source"], "oura_heartrate"),
        ("oura_personal_info.csv", ["id", "age", "weight", "height"], "ignore"),
    ],
)
def test_classify_csv_detects_oura_roles_and_ignores_metadata(
    filename: str, header: list[str], expected_role: str
) -> None:
    assert classify_csv(pathlib.Path(filename), [header]) == expected_role


def test_classify_csv_ignores_empty_rows() -> None:
    assert classify_csv(pathlib.Path("empty.csv"), []) == "ignore"
