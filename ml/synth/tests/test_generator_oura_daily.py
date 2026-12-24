"""Single-purpose unit tests for synthetic Oura v2 daily biometrics CSV generators."""

from __future__ import annotations

import csv
import datetime as dt
import math
import pathlib
import random

import pytest

from ml.synth.generator_oura_daily import OuraDailyStats, write_oura_daily_csvs


@pytest.fixture
def oura_daily_output(tmp_path: pathlib.Path) -> tuple[pathlib.Path, OuraDailyStats]:
    start = dt.date(2026, 6, 1)
    dates = [start + dt.timedelta(days=i) for i in range(180)]
    regime = {
        d: max(0.05, min(0.95, 0.55 + 0.35 * math.sin(2.0 * math.pi * i / 42.0)))
        for i, d in enumerate(dates)
    }
    stats = write_oura_daily_csvs(tmp_path, 0, start, dates, regime, random.Random(1000))
    return tmp_path, stats


def test_oura_daily_writes_all_daily_and_distractor_csvs(
    oura_daily_output: tuple[pathlib.Path, OuraDailyStats],
) -> None:
    out_dir, _ = oura_daily_output
    written = {p.name for p in out_dir.glob("*.csv")}
    assert written == {
        "oura_daily_sleep.csv",
        "oura_daily_readiness.csv",
        "oura_daily_activity.csv",
        "oura_daily_stress.csv",
        "oura_daily_resilience.csv",
        "oura_daily_spo2.csv",
        "oura_daily_cardiovascular_age.csv",
        "oura_vo2_max.csv",
        "oura_rest_mode_period.csv",
        "oura_enhanced_tag.csv",
        "oura_personal_info.csv",
    }


def test_oura_daily_emits_three_rest_mode_dates(
    oura_daily_output: tuple[pathlib.Path, OuraDailyStats],
) -> None:
    _, stats = oura_daily_output
    assert len(stats.rest_mode_dates) == 3


def test_oura_daily_sets_zero_high_activity_during_rest_mode(
    oura_daily_output: tuple[pathlib.Path, OuraDailyStats],
) -> None:
    out_dir, stats = oura_daily_output
    rest_set = set(stats.rest_mode_dates)
    with (out_dir / "oura_daily_activity.csv").open(encoding="utf-8", newline="") as f:
        rest_rows = [r for r in csv.DictReader(f) if r["day"] in rest_set]
    assert len(rest_rows) == 3 and all(r["high_activity_time"] == "0" for r in rest_rows)


def test_oura_daily_emits_six_day_travel_tag_interval(
    oura_daily_output: tuple[pathlib.Path, OuraDailyStats],
) -> None:
    _, stats = oura_daily_output
    assert stats.n_tagged_travel_days == 6


def test_oura_daily_overlaps_caffeine_tag_on_travel_start_day(
    oura_daily_output: tuple[pathlib.Path, OuraDailyStats],
) -> None:
    out_dir, _ = oura_daily_output
    with (out_dir / "oura_enhanced_tag.csv").open(encoding="utf-8", newline="") as f:
        rows = list(csv.DictReader(f))
    travel_start = next(r["start_day"] for r in rows if r["custom_name"] == "travel")
    caffeine_start = next(r["start_day"] for r in rows if r["custom_name"] == "caffeine")
    assert caffeine_start == travel_start


def test_oura_daily_emits_valid_stress_summary_enum_values(
    oura_daily_output: tuple[pathlib.Path, OuraDailyStats],
) -> None:
    out_dir, _ = oura_daily_output
    with (out_dir / "oura_daily_stress.csv").open(encoding="utf-8", newline="") as f:
        values = {r["day_summary"] for r in csv.DictReader(f)}
    assert values <= {"restored", "normal", "stressful"}


def test_oura_daily_emits_valid_resilience_enum_values(
    oura_daily_output: tuple[pathlib.Path, OuraDailyStats],
) -> None:
    out_dir, _ = oura_daily_output
    with (out_dir / "oura_daily_resilience.csv").open(encoding="utf-8", newline="") as f:
        values = {r["level"] for r in csv.DictReader(f)}
    assert values <= {"limited", "adequate", "solid", "strong", "exceptional"}


def test_oura_daily_emits_weekly_cardiovascular_age_rows(
    oura_daily_output: tuple[pathlib.Path, OuraDailyStats],
) -> None:
    out_dir, _ = oura_daily_output
    with (out_dir / "oura_daily_cardiovascular_age.csv").open(encoding="utf-8", newline="") as f:
        rows = list(csv.DictReader(f))
    assert len(rows) == 26


def test_oura_daily_emits_biweekly_vo2_max_rows(
    oura_daily_output: tuple[pathlib.Path, OuraDailyStats],
) -> None:
    out_dir, _ = oura_daily_output
    with (out_dir / "oura_vo2_max.csv").open(encoding="utf-8", newline="") as f:
        rows = list(csv.DictReader(f))
    assert len(rows) == 13
