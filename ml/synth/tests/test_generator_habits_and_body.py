"""Single-purpose unit tests for habits, body composition, and measurements generators."""

from __future__ import annotations

import csv
import datetime as dt
import math
import pathlib
import random

import pytest

from ml.synth.generator_habits_and_body import (
    BodyCompStats,
    HabitData,
    build_and_write_habits,
    write_body_composition_csv,
    write_body_measurements_csv,
)


@pytest.fixture
def sample_dates() -> list[dt.date]:
    start = dt.date(2026, 6, 1)
    return [start + dt.timedelta(days=i) for i in range(180)]


@pytest.fixture
def generated_habits(
    tmp_path: pathlib.Path, sample_dates: list[dt.date]
) -> tuple[pathlib.Path, HabitData]:
    regime = {
        d: max(0.05, min(0.95, 0.55 + 0.35 * math.sin(2.0 * math.pi * i / 42.0)))
        for i, d in enumerate(sample_dates)
    }
    habits = build_and_write_habits(
        tmp_path, sample_dates[0], sample_dates, regime, random.Random(1000)
    )
    return tmp_path, habits


@pytest.fixture
def dense_body_comp(
    generated_habits: tuple[pathlib.Path, HabitData], sample_dates: list[dt.date]
) -> tuple[pathlib.Path, BodyCompStats]:
    out_dir, habits = generated_habits
    stats = write_body_composition_csv(
        out_dir,
        sample_dates[0],
        len(sample_dates),
        "negative",
        "dense_medium_n",
        habits.values,
        {},
        False,
        random.Random(1000),
    )
    return out_dir, stats


@pytest.fixture
def measurement_rows(tmp_path: pathlib.Path, sample_dates: list[dt.date]) -> list[list[str]]:
    write_body_measurements_csv(tmp_path, sample_dates[0], len(sample_dates), random.Random(1000))
    with (tmp_path / "body_measurements.csv").open(encoding="utf-8", newline="") as f:
        return list(csv.reader(f))


def test_habits_leaves_days_before_tracking_start_untracked(
    generated_habits: tuple[pathlib.Path, HabitData],
) -> None:
    _, habits = generated_habits
    act = "No entertainment while eating"
    start_dt = dt.date.fromisoformat(habits.start_dates[act])
    pre = [v for d, v in habits.values[act].items() if d < start_dt]
    assert pre and all(v is None for v in pre)


def test_habits_leaves_days_after_tracking_end_untracked(
    generated_habits: tuple[pathlib.Path, HabitData],
) -> None:
    _, habits = generated_habits
    act = "Morning Stretch Routine"
    end_str = habits.end_dates[act]
    assert end_str is not None
    post = [v for d, v in habits.values[act].items() if d > dt.date.fromisoformat(end_str)]
    assert post and all(v is None for v in post)


def test_habits_mood_flags_are_mutually_exclusive(
    generated_habits: tuple[pathlib.Path, HabitData], sample_dates: list[dt.date]
) -> None:
    _, habits = generated_habits
    moods = ("Happy Day", "Medium Day", "Unhappy Day")
    assert all(sum(bool(habits.values[m][d]) for m in moods) == 1 for d in sample_dates[10:])


def test_habits_writes_habit_trends_distractor_csv(
    generated_habits: tuple[pathlib.Path, HabitData],
) -> None:
    out_dir, _ = generated_habits
    with (out_dir / "habit_trends.csv").open(encoding="utf-8", newline="") as f:
        assert "Review State" in next(csv.reader(f))


def test_body_comp_dense_regime_emits_weekly_bia_weighins(
    dense_body_comp: tuple[pathlib.Path, BodyCompStats],
) -> None:
    _, stats = dense_body_comp
    assert stats.n_bia_weighins == 19


def test_body_comp_sparse_regime_emits_six_bia_weighins(
    generated_habits: tuple[pathlib.Path, HabitData], sample_dates: list[dt.date]
) -> None:
    out_dir, habits = generated_habits
    stats = write_body_composition_csv(
        out_dir,
        sample_dates[0],
        len(sample_dates),
        "null",
        "sparse_small_n",
        habits.values,
        {},
        False,
        random.Random(1001),
    )
    assert stats.n_bia_weighins == 6


def test_body_comp_plants_large_dexa_vs_bia_lean_mass_offset(
    dense_body_comp: tuple[pathlib.Path, BodyCompStats],
) -> None:
    out_dir, _ = dense_body_comp
    with (out_dir / "body_composition.csv").open(encoding="utf-8", newline="") as f:
        rows = list(csv.DictReader(f))
    bia = [float(r["Lean Mass (kg)"]) for r in rows if r["Source"] == "SmartScale-BIA"]
    dexa = [float(r["Lean Mass (kg)"]) for r in rows if r["Source"] == "DEXA-Lab"]
    assert (sum(bia) / len(bia)) - (sum(dexa) / len(dexa)) > 8.0


def test_body_measurements_emits_three_row_inch_header(
    measurement_rows: list[list[str]],
) -> None:
    hdr = (measurement_rows[0][1], measurement_rows[1][0], measurement_rows[2][0])
    assert hdr == ("All measurements are in inches.", "Goal (18% BF)", "Date")


def test_body_measurements_delta_column_matches_value_minus_goal(
    measurement_rows: list[list[str]],
) -> None:
    goal = float(measurement_rows[1][1])
    raw = float(measurement_rows[3][1])
    delta = float(measurement_rows[3][13])
    assert abs((raw - goal) - delta) < 1e-6
