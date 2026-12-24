"""Synthetic cardio and strength workout CSV writers (running, cycling, jump_rope, strength)."""

from __future__ import annotations

import csv
import datetime as dt
import pathlib
import random
from dataclasses import dataclass

from .generator_daily_logs import INHALER_START_OFFSET

STRENGTH_ROUTINES: dict[str, list[str]] = {
    "upper_body": ["Waiter Curl (Plate)", "Incline DB Press", "One-Arm DB Row", "Lateral Raise"],
    "lower_body": ["Squat", "Romanian Deadlift", "Bulgarian Split Squat", "Standing Calf Raise"],
    "full_body": ["Arnold Press", "Goblet Squat", "Bent-Over Row", "Farmer Carry"],
}

SYNTHETIC_ROUTES: list[str] = [
    "River Trail Loop",
    "Cedar Park 5K Path",
    "Lakeside Greenway Out-and-Back",
    "Oak Ridge Bikeway",
]

RunSpec = tuple[dt.date, float, int, int, int, str, str, str, str]
CycleSpec = tuple[dt.date, float, int, int]


@dataclass(frozen=True)
class CardioSpecs:
    """Generated running and cycling session records used for Oura workout matching."""

    run_specs: list[RunSpec]
    cyc_specs: list[CycleSpec]
    multi_run_date: dt.date


@dataclass(frozen=True)
class StrengthStats:
    """Completed vs. skipped strength volume totals for DT-3 verification."""

    n_skipped_sessions: int
    skipped_volume_kg_trap: float
    completed_volume_kg: float


def _fmt_hms(seconds: int) -> str:
    hours, rem = divmod(seconds, 3600)
    minutes, secs = divmod(rem, 60)
    return f"{hours}:{minutes:02d}:{secs:02d}"


def _fmt_ms(seconds: int) -> str:
    minutes, secs = divmod(seconds, 60)
    return f"{minutes:02d}:{secs:02d}"


def _write_csv(path: pathlib.Path, header: list[str], rows: list[list[str]]) -> None:
    with path.open("w", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)
        writer.writerow(header)
        writer.writerows(rows)


def _rolling_sleep_regime(
    sleep_regime: dict[dt.date, float] | None,
    day: dt.date,
    window_days: int = 14,
) -> float | None:
    if sleep_regime is None:
        return None
    vals = [
        sleep_regime[d]
        for delta in range(window_days + 1)
        if (d := day - dt.timedelta(days=delta)) in sleep_regime
    ]
    return sum(vals) / len(vals) if vals else None


def _sample_run_pace_and_rpe(
    day: dt.date,
    start_dt: dt.date,
    sleep_regime: dict[dt.date, float] | None,
    rng: random.Random,
) -> tuple[int, int]:
    r14 = _rolling_sleep_regime(sleep_regime, day, 14)
    if r14 is None:
        return round(rng.uniform(355, 435)), rng.randint(6, 9)
    inhaler_gain = -16.0 if (day - start_dt).days >= INHALER_START_OFFSET else 0.0
    pace_s = round(
        max(325.0, min(455.0, 405.0 - 48.0 * (r14 - 0.55) + inhaler_gain + rng.gauss(0, 7)))
    )
    rpe = max(5, min(9, round(8.0 - 2.0 * (r14 - 0.55) + rng.gauss(0, 0.6))))
    return pace_s, rpe


def _write_running_csv(
    out_dir: pathlib.Path,
    start_dt: dt.date,
    n_days: int,
    rng: random.Random,
    sleep_regime: dict[dt.date, float] | None = None,
) -> tuple[list[RunSpec], dt.date]:
    run_dates = list(reversed([start_dt + dt.timedelta(days=o) for o in range(5, n_days, 6)]))
    multi_run_date = run_dates[0]
    specs: list[RunSpec] = []
    for i, day in enumerate(run_dates):
        for s_idx in range(2 if day == multi_run_date else 1):
            is_multi = day == multi_run_date
            if is_multi:
                dist = 5.23 if s_idx == 0 else 7.85
                pace_s, rpe = (395, 8) if s_idx == 0 else (360, 9)
            else:
                dist = round(rng.uniform(4.5, 8.5), 2)
                pace_s, rpe = _sample_run_pace_and_rpe(day, start_dt, sleep_regime, rng)
            specs.append(
                (
                    day,
                    dist,
                    round(dist * pace_s),
                    pace_s,
                    rpe,
                    "5" if i < 6 else "",
                    "0:29:00" if i < 6 else "",
                    "05:48" if i < 6 else "",
                    rng.choice(SYNTHETIC_ROUTES) if i < 10 else "",
                )
            )
    _write_csv(
        out_dir / "running.csv",
        [
            "Date",
            "Expected Distance (km)",
            "Expected Time (hh:mm:ss)",
            "Expected Pace (mm:ss)",
            "Distance (km)",
            "Time (hh:mm:ss)",
            "Pace (mm:ss)",
            "RPE (1 - 10)",
            "Route",
        ],
        [
            [d.isoformat(), ed, et, ep, f"{dist:.2f}", _fmt_hms(dur), _fmt_ms(pace), str(rpe), rt]
            for d, dist, dur, pace, rpe, ed, et, ep, rt in specs
        ],
    )
    return specs, multi_run_date


def _write_jump_rope_csv(out_dir: pathlib.Path, start_dt: dt.date, rng: random.Random) -> None:
    rows: list[list[str]] = []
    for day in reversed([start_dt + dt.timedelta(days=o) for o in range(40, 120, 10)]):
        cnt = rng.choice([500, 650, 1000])
        pace100 = rng.randint(150, 210)
        rpe_s = str(rng.randint(3, 6)) if rng.random() < 0.8 else ""
        dur_s = round((cnt / 100.0) * pace100)
        rows.append(
            [day.isoformat(), "", "", "", str(cnt), _fmt_hms(dur_s), _fmt_ms(pace100), rpe_s]
        )
    _write_csv(
        out_dir / "jump_rope.csv",
        [
            "Date",
            "Expected Count",
            "Expected Time (hh:mm:ss)",
            "Expected Pace per 100 (mm:ss)",
            "Count",
            "Time (hh:mm:ss)",
            "Pace per 100 (mm:ss)",
            "RPE (1 - 10)",
        ],
        rows,
    )


def _write_cycling_csv(
    out_dir: pathlib.Path,
    start_dt: dt.date,
    rng: random.Random,
) -> list[CycleSpec]:
    specs: list[CycleSpec] = []
    rows: list[list[str]] = []
    for day in reversed([start_dt + dt.timedelta(days=o) for o in range(70, 150, 14)]):
        dist = round(rng.uniform(10.0, 25.0), 2)
        pace_s = rng.randint(220, 265)
        dur_s = round(dist * pace_s)
        rpe = rng.randint(6, 8)
        specs.append((day, dist, dur_s, rpe))
        rows.append(
            [day.isoformat(), "", "", "", f"{dist:.2f}", _fmt_hms(dur_s), _fmt_ms(pace_s), str(rpe)]
        )
    _write_csv(
        out_dir / "cycling.csv",
        [
            "Date",
            "Expected Distance (km)",
            "Expected Time (hh:mm:ss)",
            "Expected Pace (mm:ss)",
            "Distance (km)",
            "Time (hh:mm:ss)",
            "Pace (mm:ss)",
            "RPE (1 - 10)",
        ],
        rows,
    )
    return specs


def write_cardio_csvs(
    out_dir: pathlib.Path,
    start_dt: dt.date,
    n_days: int,
    rng: random.Random,
    sleep_regime: dict[dt.date, float] | None = None,
) -> CardioSpecs:
    """Write ``running.csv``, ``jump_rope.csv``, and ``cycling.csv`` with a multi-run day."""
    run_specs, multi_run_date = _write_running_csv(out_dir, start_dt, n_days, rng, sleep_regime)
    _write_jump_rope_csv(out_dir, start_dt, rng)
    cyc_specs = _write_cycling_csv(out_dir, start_dt, rng)
    return CardioSpecs(run_specs=run_specs, cyc_specs=cyc_specs, multi_run_date=multi_run_date)


def _build_strength_blocks(
    r_idx: int,
    exercises: list[str],
    week_meta: list[tuple[int, str, bool, bool]],
    rng: random.Random,
) -> tuple[list[list[str]], list[float], list[float], float, float]:
    block_rows: list[list[str]] = []
    week_tot_vol = [0.0] * len(week_meta)
    week_tot_exp = [0.0] * len(week_meta)
    skipped_vol, completed_vol = 0.0, 0.0

    for ex_idx, ex in enumerate(exercises):
        base_w = 5.0 + ex_idx * 4.5 + r_idx * 2.5
        for set_num in (1, 2, 3):
            w_row = [ex if set_num == 1 else "", str(set_num), "Weight"]
            r_row, v_row = ["", "", "Reps"], ["", "", "Volume"]
            rpe_row, exp_row = ["", "", "RPE"], ["", "", "Expected max RPE volume"]
            for wi, (wk, _, is_skipped, _) in enumerate(week_meta):
                weight = round(base_w, 2)
                reps = 12 + (wk - 7) * 2 + set_num
                vol = round(weight * reps, 2)
                w_row.append(f"{weight:g}")
                r_row.append(str(reps))
                v_row.append(f"{vol:g}")
                week_tot_vol[wi] += vol
                if is_skipped:
                    rpe_row.append("")
                    exp_row.append("0")
                    skipped_vol += vol
                else:
                    rpe = rng.randint(5, 9)
                    exp_v = round(vol * (1.0 + (10 - rpe) * 0.05), 1)
                    rpe_row.append(str(rpe))
                    exp_row.append(f"{exp_v:g}")
                    week_tot_exp[wi] += exp_v
                    completed_vol += vol
            block_rows.extend([w_row, r_row, v_row, rpe_row, exp_row])
    return block_rows, week_tot_vol, week_tot_exp, skipped_vol, completed_vol


def _write_single_strength_routine(
    out_dir: pathlib.Path,
    end_dt: dt.date,
    r_idx: int,
    routine_name: str,
    exercises: list[str],
    rng: random.Random,
) -> tuple[int, float, float]:
    week_meta: list[tuple[int, str, bool, bool]] = []
    n_skipped = 0
    for wk in (10, 9, 8, 7):
        is_skipped = (routine_name == "lower_body" and wk == 10) or (
            routine_name == "full_body" and wk in (10, 9)
        )
        wk_date = end_dt - dt.timedelta(days=(10 - wk) * 7 + r_idx + 1)
        hdr = f"Week {wk} (Skipped)" if is_skipped else f"Week {wk} ({wk_date.isoformat()})"
        week_meta.append((wk, hdr, is_skipped, wk == 7))
        n_skipped += int(is_skipped)

    block_rows, wk_vol, wk_exp, skipped_vol, completed_vol = _build_strength_blocks(
        r_idx, exercises, week_meta, rng
    )
    comments = [
        "Interrupted session, kept RPE moderate."
        if (routine_name == "lower_body" and m[0] == 9)
        else ""
        for m in week_meta
    ]
    _write_csv(
        out_dir / f"strength_{routine_name}.csv",
        [
            "Routine Period",
            f"{(end_dt - dt.timedelta(days=84)).isoformat()} - {end_dt.isoformat()}",
            "Units: kg; Max RPE gauge every 4 weeks",
        ],
        [
            ["Exercise", "Set", "Measurements", *[m[1] for m in week_meta]],
            ["-", "-", "Max RPE gauge week", *["TRUE" if m[3] else "FALSE" for m in week_meta]],
            ["-", "-", "Total volume", *[f"{v:g}" for v in wk_vol]],
            ["-", "-", "Total expected max RPE volume", *[f"{v:g}" for v in wk_exp]],
            ["-", "-", "Comments", *comments],
            *block_rows,
        ],
    )
    return n_skipped, skipped_vol, completed_vol


def write_strength_csvs(
    out_dir: pathlib.Path,
    end_dt: dt.date,
    rng: random.Random,
) -> StrengthStats:
    """Write merged 5-row strength routine CSVs with planted skipped-week traps."""
    total_skipped_sess = 0
    total_skipped_vol = 0.0
    total_completed_vol = 0.0
    for r_idx, (routine_name, exercises) in enumerate(STRENGTH_ROUTINES.items()):
        n_skip, s_vol, c_vol = _write_single_strength_routine(
            out_dir, end_dt, r_idx, routine_name, exercises, rng
        )
        total_skipped_sess += n_skip
        total_skipped_vol += s_vol
        total_completed_vol += c_vol
    return StrengthStats(
        n_skipped_sessions=total_skipped_sess,
        skipped_volume_kg_trap=round(total_skipped_vol, 2),
        completed_volume_kg=round(total_completed_vol, 2),
    )
