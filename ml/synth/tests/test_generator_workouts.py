"""Single-purpose unit tests for synthetic cardio and strength workout generators."""

from __future__ import annotations

import csv
import datetime as dt
import pathlib
import random
import re

import pytest

from ml.synth.generator_workouts import (
    CardioSpecs,
    StrengthStats,
    write_cardio_csvs,
    write_strength_csvs,
)


@pytest.fixture
def cardio_output(tmp_path: pathlib.Path) -> tuple[pathlib.Path, CardioSpecs]:
    specs = write_cardio_csvs(tmp_path, dt.date(2026, 6, 1), 180, random.Random(1000))
    return tmp_path, specs


@pytest.fixture
def strength_output(tmp_path: pathlib.Path) -> tuple[pathlib.Path, StrengthStats]:
    stats = write_strength_csvs(tmp_path, dt.date(2026, 11, 27), random.Random(1000))
    return tmp_path, stats


def test_cardio_emits_two_distinct_runs_on_multi_run_date(
    cardio_output: tuple[pathlib.Path, CardioSpecs],
) -> None:
    out_dir, specs = cardio_output
    with (out_dir / "running.csv").open(encoding="utf-8", newline="") as f:
        rows = [r for r in csv.DictReader(f) if r["Date"] == specs.multi_run_date.isoformat()]
    assert [r["Distance (km)"] for r in rows] == ["5.23", "7.85"]


def test_cardio_formats_running_durations_and_paces(
    cardio_output: tuple[pathlib.Path, CardioSpecs],
) -> None:
    out_dir, _ = cardio_output
    with (out_dir / "running.csv").open(encoding="utf-8", newline="") as f:
        rows = list(csv.DictReader(f))
    assert all(
        re.fullmatch(r"\d+:\d{2}:\d{2}", r["Time (hh:mm:ss)"])
        and re.fullmatch(r"\d{2}:\d{2}", r["Pace (mm:ss)"])
        for r in rows
    )


def test_cardio_writes_jump_rope_count_rows(
    cardio_output: tuple[pathlib.Path, CardioSpecs],
) -> None:
    out_dir, _ = cardio_output
    with (out_dir / "jump_rope.csv").open(encoding="utf-8", newline="") as f:
        rows = list(csv.DictReader(f))
    assert len(rows) == 8 and all(int(r["Count"]) in (500, 650, 1000) for r in rows)


def test_cardio_cycling_specs_count_matches_csv_rows(
    cardio_output: tuple[pathlib.Path, CardioSpecs],
) -> None:
    out_dir, specs = cardio_output
    with (out_dir / "cycling.csv").open(encoding="utf-8", newline="") as f:
        rows = list(csv.DictReader(f))
    assert len(rows) == len(specs.cyc_specs) == 6


def test_strength_writes_all_three_routine_csvs(
    strength_output: tuple[pathlib.Path, StrengthStats],
) -> None:
    out_dir, _ = strength_output
    written = {p.name for p in out_dir.glob("strength_*.csv")}
    assert written == {
        "strength_upper_body.csv",
        "strength_lower_body.csv",
        "strength_full_body.csv",
    }


def test_strength_counts_three_planted_skipped_sessions(
    strength_output: tuple[pathlib.Path, StrengthStats],
) -> None:
    _, stats = strength_output
    assert stats.n_skipped_sessions == 3


def test_strength_skipped_week_keeps_placeholder_volume_with_blank_rpe(
    strength_output: tuple[pathlib.Path, StrengthStats],
) -> None:
    out_dir, _ = strength_output
    with (out_dir / "strength_lower_body.csv").open(encoding="utf-8", newline="") as f:
        rows = list(csv.reader(f))
    skip_col = rows[1].index("Week 10 (Skipped)")
    first_block = {rows[i][2]: rows[i][skip_col] for i in range(6, 11)}
    assert (
        float(first_block["Volume"]) > 0
        and first_block["RPE"] == ""
        and first_block["Expected max RPE volume"] == "0"
    )


def test_strength_marks_only_week_7_as_max_rpe_gauge_week(
    strength_output: tuple[pathlib.Path, StrengthStats],
) -> None:
    out_dir, _ = strength_output
    with (out_dir / "strength_upper_body.csv").open(encoding="utf-8", newline="") as f:
        rows = list(csv.reader(f))
    assert rows[2][3:] == ["FALSE", "FALSE", "FALSE", "TRUE"]


def test_strength_completed_volume_exceeds_skipped_volume_trap(
    strength_output: tuple[pathlib.Path, StrengthStats],
) -> None:
    _, stats = strength_output
    assert stats.completed_volume_kg > stats.skipped_volume_kg_trap > 0
