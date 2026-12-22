"""Synthetic Oura Ring v2 workout and 5-minute heartrate CSV writers."""

from __future__ import annotations

import csv
import datetime as dt
import pathlib
import random

from .generator_workouts import CycleSpec, RunSpec


def _write_csv(path: pathlib.Path, header: list[str], rows: list[list[str]]) -> None:
    with path.open("w", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)
        writer.writerow(header)
        writer.writerows(rows)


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
