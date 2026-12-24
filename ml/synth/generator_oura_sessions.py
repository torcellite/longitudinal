"""Synthetic Oura Ring v2 session-level sleep, workout, and 5-minute heartrate CSV writers."""

from __future__ import annotations

import csv
import datetime as dt
import pathlib
import random
from dataclasses import dataclass

from .generator_oura_daily import rest_mode_dates_for_start
from .generator_workouts import CycleSpec, RunSpec


@dataclass(frozen=True)
class OuraSleepPeriodsStats:
    """Planted ground-truth summary from generated ``oura_sleep.csv`` periods."""

    long_sleep_sec: dict[dt.date, int]
    n_long_sleep: int
    n_naps: int


def _write_csv(path: pathlib.Path, header: list[str], rows: list[list[str]]) -> None:
    with path.open("w", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)
        writer.writerow(header)
        writer.writerows(rows)


def _build_main_sleep_row(
    part: str,
    i: int,
    day: dt.date,
    reg: float,
    is_rest: bool,
    rng: random.Random,
) -> tuple[list[str], int, float, int, float, float]:
    tot_sec = round((20400 + 8400 * reg + rng.gauss(0, 600)) * (0.93 if is_rest else 1.0))
    tot_sec = max(16200, min(32400, tot_sec))
    deep_sec = round(tot_sec * rng.uniform(0.18, 0.25))
    rem_sec = round(tot_sec * rng.uniform(0.20, 0.26))
    light_sec = max(0, tot_sec - deep_sec - rem_sec)
    awake_sec = round(rng.uniform(1200, 3600))
    latency_sec = round(rng.uniform(240, 1200))
    eff = max(65, min(98, round(100.0 * tot_sec / (tot_sec + awake_sec))))
    hrv = round(max(22.0, 38.0 + 28.0 * reg - (10.0 if is_rest else 0.0) + rng.gauss(0, 3.5)), 1)
    low_hr = round(max(42, 57 - 8 * reg + (5 if is_rest else 0) + rng.gauss(0, 1.5)))
    avg_hr = round(low_hr + rng.uniform(4.0, 7.5), 1)
    breath = round(14.0 + rng.gauss(0, 0.6), 2)
    restless = round(max(4, 24 - 12 * reg + rng.gauss(0, 3)))
    bed_start = dt.datetime.combine(day - dt.timedelta(days=1), dt.time(23, 15)) + dt.timedelta(
        minutes=rng.randint(-30, 45)
    )
    bed_end = bed_start + dt.timedelta(seconds=tot_sec + awake_sec)
    row = [
        part,
        f"slp_{i:04d}_main",
        day.isoformat(),
        bed_start.isoformat(),
        bed_end.isoformat(),
        "long_sleep",
        str(tot_sec),
        str(deep_sec),
        str(rem_sec),
        str(light_sec),
        str(awake_sec),
        str(latency_sec),
        str(eff),
        f"{hrv:.1f}",
        str(low_hr),
        f"{avg_hr:.1f}",
        f"{breath:.2f}",
        str(restless),
    ]
    return row, tot_sec, hrv, low_hr, avg_hr, breath


def _build_nap_row(
    part: str,
    i: int,
    day: dt.date,
    hrv: float,
    low_hr: int,
    avg_hr: float,
    breath: float,
    rng: random.Random,
) -> list[str]:
    nap_sec = rng.randint(1200, 2400)
    nap_start = dt.datetime.combine(day, dt.time(14, 15))
    nap_end = nap_start + dt.timedelta(seconds=nap_sec + 300)
    nap_type = "late_nap" if (i % 16 == 3) else "rest"
    return [
        part,
        f"slp_{i:04d}_nap",
        day.isoformat(),
        nap_start.isoformat(),
        nap_end.isoformat(),
        nap_type,
        str(nap_sec),
        "0",
        str(int(nap_sec * 0.15)),
        str(int(nap_sec * 0.85)),
        "300",
        "180",
        "82",
        f"{hrv + 3.0:.1f}",
        str(low_hr + 4),
        f"{avg_hr + 4.0:.1f}",
        f"{breath:.2f}",
        "2",
    ]


def write_oura_sleep_csv(
    out_dir: pathlib.Path,
    idx: int,
    start_dt: dt.date,
    dates: list[dt.date],
    sleep_regime: dict[dt.date, float],
    rng: random.Random,
) -> OuraSleepPeriodsStats:
    """Write ``oura_sleep.csv`` with overnight ``long_sleep`` and planted nap periods."""
    part = f"part_{idx:03d}"
    rest_mode_set = rest_mode_dates_for_start(start_dt)
    long_sleep_sec: dict[dt.date, int] = {}
    rows: list[list[str]] = []
    n_long, n_naps = 0, 0
    for i, day in enumerate(dates):
        row, tot_sec, hrv, low_hr, avg_hr, breath = _build_main_sleep_row(
            part, i, day, sleep_regime[day], day in rest_mode_set, rng
        )
        long_sleep_sec[day] = tot_sec
        n_long += 1
        rows.append(row)
        if i % 8 == 3:
            n_naps += 1
            rows.append(_build_nap_row(part, i, day, hrv, low_hr, avg_hr, breath, rng))

    _write_csv(
        out_dir / "oura_sleep.csv",
        [
            "ParticipantID",
            "id",
            "day",
            "bedtime_start",
            "bedtime_end",
            "type",
            "total_sleep_duration",
            "deep_sleep_duration",
            "rem_sleep_duration",
            "light_sleep_duration",
            "awake_time",
            "latency",
            "efficiency",
            "average_hrv",
            "lowest_heart_rate",
            "average_heart_rate",
            "average_breath",
            "restless_periods",
        ],
        rows,
    )
    return OuraSleepPeriodsStats(long_sleep_sec=long_sleep_sec, n_long_sleep=n_long, n_naps=n_naps)


def _emit_hr_samples(
    hr_rows: list[list[str]],
    part: str,
    start: dt.datetime,
    end: dt.datetime,
    base_hr: int,
    first_offset_min: int,
    rng: random.Random,
) -> None:
    cur_t = start + dt.timedelta(minutes=first_offset_min)
    while cur_t < end:
        bpm = round(base_hr + rng.uniform(-4, 6))
        hr_rows.append([part, cur_t.isoformat(), str(bpm), "workout"])
        cur_t += dt.timedelta(minutes=5)


def _build_run_workouts(
    part: str,
    run_specs: list[RunSpec],
    multi_run_date: dt.date,
    hr_rows: list[list[str]],
    rng: random.Random,
) -> list[list[str]]:
    rows: list[list[str]] = []
    seen_day_count: dict[dt.date, int] = {}
    wk_id = 0
    for i, (day, dist, dur_s, _, rpe, *_) in enumerate(run_specs):
        if day != multi_run_date and i % 5 == 4:
            continue
        slot = seen_day_count.get(day, 0)
        seen_day_count[day] = slot + 1
        st_dt = dt.datetime.combine(day, dt.time(7 + slot * 10, 0))
        en_dt = st_dt + dt.timedelta(seconds=dur_s + rng.randint(-20, 20))
        kcal = round(dist * 68.0 + rng.uniform(-15, 15), 1)
        intensity = "hard" if rpe >= 8 else ("moderate" if rpe >= 6 else "easy")
        wk_id += 1
        rows.append(
            [
                f"{part}_wk_{wk_id}",
                part,
                f"wk_{wk_id}",
                "running",
                f"{kcal:.1f}",
                day.isoformat(),
                f"{dist * 1000.0:.1f}",
                en_dt.isoformat(),
                intensity,
                "",
                "auto_detected",
                st_dt.isoformat(),
            ]
        )
        _emit_hr_samples(hr_rows, part, st_dt, en_dt, 152 if slot == 0 else 166, 2, rng)
    return rows


def _build_cycling_workouts(
    part: str,
    cyc_specs: list[CycleSpec],
    start_id: int,
    hr_rows: list[list[str]],
    rng: random.Random,
) -> list[list[str]]:
    rows: list[list[str]] = []
    wk_id = start_id
    for day, dist, dur_s, rpe in cyc_specs:
        st_dt = dt.datetime.combine(day, dt.time(9, 0))
        en_dt = st_dt + dt.timedelta(seconds=dur_s + rng.randint(-30, 30))
        intensity = "hard" if rpe >= 8 else "moderate"
        wk_id += 1
        rows.append(
            [
                f"{part}_wk_{wk_id}",
                part,
                f"wk_{wk_id}",
                "cycling",
                f"{dist * 32.0:.1f}",
                day.isoformat(),
                f"{dist * 1000.0:.1f}",
                en_dt.isoformat(),
                intensity,
                "",
                "confirmed",
                st_dt.isoformat(),
            ]
        )
        _emit_hr_samples(hr_rows, part, st_dt, en_dt, 142, 3, rng)
    return rows


def _build_unmatched_walks(part: str, start_dt: dt.date, start_id: int) -> list[list[str]]:
    rows: list[list[str]] = []
    wk_id = start_id
    for offset in (15, 45):
        wd = start_dt + dt.timedelta(days=offset)
        st_dt = dt.datetime.combine(wd, dt.time(18, 0))
        wk_id += 1
        rows.append(
            [
                f"{part}_wk_{wk_id}",
                part,
                f"wk_{wk_id}",
                "walking",
                "185.0",
                wd.isoformat(),
                "3100.0",
                (st_dt + dt.timedelta(minutes=35)).isoformat(),
                "easy",
                "Evening walk",
                "auto_detected",
                st_dt.isoformat(),
            ]
        )
    return rows


def write_oura_workouts_and_hr_csvs(
    out_dir: pathlib.Path,
    idx: int,
    start_dt: dt.date,
    run_specs: list[RunSpec],
    cyc_specs: list[CycleSpec],
    multi_run_date: dt.date,
    rng: random.Random,
) -> int:
    """Write ``oura_workout.csv`` and 5-min ``oura_heartrate.csv`` matching staged cardio."""
    part = f"part_{idx:03d}"
    hr_rows: list[list[str]] = []
    run_rows = _build_run_workouts(part, run_specs, multi_run_date, hr_rows, rng)
    cyc_rows = _build_cycling_workouts(part, cyc_specs, len(run_rows), hr_rows, rng)
    n_enriched = len(run_rows) + len(cyc_rows)
    walk_rows = _build_unmatched_walks(part, start_dt, n_enriched)

    _write_csv(
        out_dir / "oura_workout.csv",
        [
            "WorkoutKey",
            "ParticipantID",
            "ID",
            "Activity",
            "Calories",
            "Day",
            "Distance",
            "EndDatetime",
            "Intensity",
            "Label",
            "Source",
            "StartDatetime",
        ],
        [*run_rows, *cyc_rows, *walk_rows],
    )
    _write_csv(
        out_dir / "oura_heartrate.csv",
        ["ParticipantID", "timestamp", "bpm", "source"],
        hr_rows,
    )
    return n_enriched
