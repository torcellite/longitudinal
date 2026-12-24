"""Single-purpose unit tests for Oura v2 sleep, workout, and heartrate generators."""

from __future__ import annotations

import csv
import datetime as dt
import math
import pathlib
import random

import pytest

from ml.synth.generator_oura_sessions import (
    OuraSleepPeriodsStats,
    write_oura_sleep_csv,
    write_oura_workouts_and_hr_csvs,
)
from ml.synth.generator_workouts import CardioSpecs, write_cardio_csvs


@pytest.fixture
def sleep_output(tmp_path: pathlib.Path) -> tuple[pathlib.Path, OuraSleepPeriodsStats]:
    start = dt.date(2026, 6, 1)
    dates = [start + dt.timedelta(days=i) for i in range(180)]
    regime = {
        d: max(0.05, min(0.95, 0.55 + 0.35 * math.sin(2.0 * math.pi * i / 42.0)))
        for i, d in enumerate(dates)
    }
    stats = write_oura_sleep_csv(tmp_path, 0, start, dates, regime, random.Random(1000))
    return tmp_path, stats


@pytest.fixture
def workouts_output(tmp_path: pathlib.Path) -> tuple[pathlib.Path, CardioSpecs, int]:
    start = dt.date(2026, 6, 1)
    rng = random.Random(1000)
    cardio = write_cardio_csvs(tmp_path, start, 180, rng)
    n_enriched = write_oura_workouts_and_hr_csvs(
        tmp_path, 0, start, cardio.run_specs, cardio.cyc_specs, cardio.multi_run_date, rng
    )
    return tmp_path, cardio, n_enriched


def test_oura_sleep_emits_one_long_sleep_period_per_night(
    sleep_output: tuple[pathlib.Path, OuraSleepPeriodsStats],
) -> None:
    _, stats = sleep_output
    assert stats.n_long_sleep == len(stats.long_sleep_sec) == 180


def test_oura_sleep_emits_both_rest_and_late_nap_types(
    sleep_output: tuple[pathlib.Path, OuraSleepPeriodsStats],
) -> None:
    out_dir, _ = sleep_output
    with (out_dir / "oura_sleep.csv").open(encoding="utf-8", newline="") as f:
        nap_types = {r["type"] for r in csv.DictReader(f) if r["type"] != "long_sleep"}
    assert nap_types == {"rest", "late_nap"}


def test_oura_sleep_naps_pull_unfiltered_average_down_over_25_minutes(
    sleep_output: tuple[pathlib.Path, OuraSleepPeriodsStats],
) -> None:
    out_dir, _ = sleep_output
    with (out_dir / "oura_sleep.csv").open(encoding="utf-8", newline="") as f:
        rows = list(csv.DictReader(f))
    long_secs = [int(r["total_sleep_duration"]) for r in rows if r["type"] == "long_sleep"]
    all_secs = [int(r["total_sleep_duration"]) for r in rows]
    assert (sum(long_secs) / len(long_secs)) - (sum(all_secs) / len(all_secs)) > 1500


def test_oura_workouts_matches_both_runs_on_multi_run_date(
    workouts_output: tuple[pathlib.Path, CardioSpecs, int],
) -> None:
    out_dir, cardio, _ = workouts_output
    target_day = cardio.multi_run_date.isoformat()
    with (out_dir / "oura_workout.csv").open(encoding="utf-8", newline="") as f:
        runs = [
            r for r in csv.DictReader(f) if r["Day"] == target_day and r["Activity"] == "running"
        ]
    assert len(runs) == 2 and runs[0]["StartDatetime"] != runs[1]["StartDatetime"]


def test_oura_workouts_includes_two_unmatched_walks_excluded_from_enrichment_count(
    workouts_output: tuple[pathlib.Path, CardioSpecs, int],
) -> None:
    out_dir, _, n_enriched = workouts_output
    with (out_dir / "oura_workout.csv").open(encoding="utf-8", newline="") as f:
        rows = list(csv.DictReader(f))
    walks = [r for r in rows if r["Activity"] == "walking"]
    assert len(walks) == 2 and n_enriched == len(rows) - 2


def test_oura_heartrate_emits_workout_samples_for_generated_sessions(
    workouts_output: tuple[pathlib.Path, CardioSpecs, int],
) -> None:
    out_dir, _, _ = workouts_output
    with (out_dir / "oura_heartrate.csv").open(encoding="utf-8", newline="") as f:
        rows = list(csv.DictReader(f))
    assert rows and all(r["source"] == "workout" and 120 <= int(r["bpm"]) <= 185 for r in rows)


def test_oura_heartrate_assigns_higher_bpm_to_second_same_day_run(
    workouts_output: tuple[pathlib.Path, CardioSpecs, int],
) -> None:
    out_dir, cardio, _ = workouts_output
    prefix = cardio.multi_run_date.isoformat()
    with (out_dir / "oura_heartrate.csv").open(encoding="utf-8", newline="") as f:
        day_rows = [r for r in csv.DictReader(f) if r["timestamp"].startswith(prefix)]
    morning = [int(r["bpm"]) for r in day_rows if r["timestamp"][11:13] < "12"]
    evening = [int(r["bpm"]) for r in day_rows if r["timestamp"][11:13] >= "12"]
    assert (sum(evening) / len(evening)) > (sum(morning) / len(morning))
