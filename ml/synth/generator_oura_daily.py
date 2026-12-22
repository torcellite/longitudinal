"""Synthetic Oura Ring v2 sleep, daily summary, rest-mode, and enhanced-tag CSV writers."""

from __future__ import annotations

import csv
import datetime as dt
import pathlib
import random
from dataclasses import dataclass


@dataclass(frozen=True)
class OuraSleepStats:
    """Planted ground-truth summary from generated Oura sleep and daily CSVs."""

    long_sleep_sec: dict[dt.date, int]
    n_long_sleep: int
    n_naps: int
    n_tagged_travel_days: int
    rest_mode_dates: list[str]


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


def _write_oura_sleep_csv(
    out_dir: pathlib.Path,
    part: str,
    dates: list[dt.date],
    sleep_regime: dict[dt.date, float],
    rest_mode_set: set[dt.date],
    rng: random.Random,
) -> tuple[dict[dt.date, int], int, int]:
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
    return long_sleep_sec, n_long, n_naps


def _write_oura_scores_csvs(
    out_dir: pathlib.Path,
    part: str,
    dates: list[dt.date],
    sleep_regime: dict[dt.date, float],
    rest_mode_set: set[dt.date],
    rng: random.Random,
) -> None:
    sleep_rows = [
        [
            part,
            f"ds_{i}",
            d.isoformat(),
            str(max(45, min(98, round(62 + 30 * sleep_regime[d] + rng.gauss(0, 3))))),
        ]
        for i, d in enumerate(dates)
    ]
    _write_csv(
        out_dir / "oura_daily_sleep.csv", ["ParticipantID", "id", "day", "score"], sleep_rows
    )

    readiness_rows = []
    for i, day in enumerate(dates):
        is_rest = day in rest_mode_set
        r_sc = max(
            40,
            min(98, round(64 + 26 * sleep_regime[day] - (18 if is_rest else 0) + rng.gauss(0, 3))),
        )
        tdev = round((0.65 if is_rest else 0.0) + rng.gauss(0, 0.14), 2)
        ttrend = round((0.40 if is_rest else 0.0) + rng.gauss(0, 0.08), 2)
        readiness_rows.append(
            [part, f"dr_{i}", day.isoformat(), str(r_sc), f"{tdev:.2f}", f"{ttrend:.2f}"]
        )
    _write_csv(
        out_dir / "oura_daily_readiness.csv",
        [
            "ParticipantID",
            "id",
            "day",
            "score",
            "temperature_deviation",
            "temperature_trend_deviation",
        ],
        readiness_rows,
    )


def _write_oura_activity_csv(
    out_dir: pathlib.Path,
    part: str,
    dates: list[dt.date],
    rest_mode_set: set[dt.date],
    rng: random.Random,
) -> None:
    rows = []
    for i, day in enumerate(dates):
        is_rest = day in rest_mode_set
        steps = round(max(1800, (4200 if is_rest else 8800) + rng.gauss(0, 1800)))
        act_kcal = round(steps * 0.055 + rng.uniform(50, 220))
        a_sc = max(45, min(98, round(65 + steps / 400.0)))
        rows.append(
            [
                part,
                f"da_{i}",
                day.isoformat(),
                str(a_sc),
                str(steps),
                str(act_kcal),
                str(1750 + act_kcal),
                str(round(steps * 0.78)),
                str(round(rng.uniform(0, 1800)) if not is_rest else 0),
                str(round(rng.uniform(900, 3600))),
                str(round(rng.uniform(7200, 14400))),
                str(round(rng.uniform(25200, 39600))),
            ]
        )
    _write_csv(
        out_dir / "oura_daily_activity.csv",
        [
            "ParticipantID",
            "id",
            "day",
            "score",
            "steps",
            "active_calories",
            "total_calories",
            "equivalent_walking_distance",
            "high_activity_time",
            "medium_activity_time",
            "low_activity_time",
            "sedentary_time",
        ],
        rows,
    )


def _write_oura_stress_resilience_csvs(
    out_dir: pathlib.Path,
    part: str,
    dates: list[dt.date],
    sleep_regime: dict[dt.date, float],
    rng: random.Random,
) -> None:
    stress_rows, resilience_rows = [], []
    for i, day in enumerate(dates):
        reg = sleep_regime[day]
        sh = round(max(600, 6300 - 3600 * reg + rng.gauss(0, 900)))
        rh = round(max(600, 2400 + 3600 * reg + rng.gauss(0, 900)))
        summ = "restored" if rh > sh * 1.15 else ("stressful" if sh > rh * 1.25 else "normal")
        stress_rows.append([part, f"dst_{i}", day.isoformat(), str(sh), str(rh), summ])
        lvl = (
            "exceptional"
            if reg > 0.85
            else "strong"
            if reg > 0.65
            else "solid"
            if reg > 0.45
            else "adequate"
            if reg > 0.25
            else "limited"
        )
        resilience_rows.append([part, f"dres_{i}", day.isoformat(), lvl])
    _write_csv(
        out_dir / "oura_daily_stress.csv",
        ["ParticipantID", "id", "day", "stress_high", "recovery_high", "day_summary"],
        stress_rows,
    )
    _write_csv(
        out_dir / "oura_daily_resilience.csv",
        ["ParticipantID", "id", "day", "level"],
        resilience_rows,
    )


def _write_oura_cardio_spo2_csvs(
    out_dir: pathlib.Path,
    part: str,
    dates: list[dt.date],
    rng: random.Random,
) -> None:
    spo2_rows, cv_rows, vo2_rows = [], [], []
    for i, day in enumerate(dates):
        spo2 = round(min(100.0, max(94.0, 97.6 + rng.gauss(0, 0.6))), 2)
        bdi = round(max(0.0, 1.5 + rng.gauss(0, 0.8)), 2)
        spo2_rows.append([part, f"spo2_{i}", day.isoformat(), f"{spo2:.2f}", f"{bdi:.2f}"])
        if i % 7 == 0:
            cv_rows.append([part, day.isoformat(), str(31 - (1 if i > 100 else 0))])
        if i % 14 == 0:
            vo2_rows.append(
                [
                    part,
                    f"vo2_{i}",
                    day.isoformat(),
                    f"{round(43.0 + 0.015 * i + rng.gauss(0, 0.3), 1):.1f}",
                ]
            )
    _write_csv(
        out_dir / "oura_daily_spo2.csv",
        ["ParticipantID", "id", "day", "spo2_percentage_average", "breathing_disturbance_index"],
        spo2_rows,
    )
    _write_csv(
        out_dir / "oura_daily_cardiovascular_age.csv",
        ["ParticipantID", "day", "vascular_age"],
        cv_rows,
    )
    _write_csv(out_dir / "oura_vo2_max.csv", ["ParticipantID", "id", "day", "vo2_max"], vo2_rows)


def _write_oura_tags_and_rest_csvs(
    out_dir: pathlib.Path,
    part: str,
    start_dt: dt.date,
    travel_start: dt.date,
    travel_end: dt.date,
    rest_start: dt.date,
    rest_end: dt.date,
) -> None:
    _write_csv(
        out_dir / "oura_rest_mode_period.csv",
        ["ParticipantID", "id", "start_day", "end_day"],
        [[part, "rm_1", rest_start.isoformat(), rest_end.isoformat()]],
    )
    tag_rows = [
        [
            part,
            "tag_1",
            travel_start.isoformat(),
            travel_end.isoformat(),
            "tag_generic_travel",
            "travel",
            "Work conference trip",
        ],
        [
            part,
            "tag_ov",
            travel_start.isoformat(),
            travel_start.isoformat(),
            "tag_generic_caffeine",
            "caffeine",
            "Late airport espresso",
        ],
    ]
    for offset in (25, 62, 118, 155):
        tag_day = (start_dt + dt.timedelta(days=offset)).isoformat()
        tag_rows.append(
            [
                part,
                f"tag_lm_{offset}",
                tag_day,
                tag_day,
                "tag_sleep_late_meal",
                "late_meal",
                "Dinner after 21:00",
            ]
        )
    _write_csv(
        out_dir / "oura_enhanced_tag.csv",
        ["ParticipantID", "id", "start_day", "end_day", "tag_type_code", "custom_name", "comment"],
        tag_rows,
    )
    _write_csv(
        out_dir / "oura_personal_info.csv",
        ["id", "age", "weight", "height", "biological_sex"],
        [["pi_1", "32", "82", "1.78", "male"]],
    )


def write_oura_sleep_and_daily_csvs(
    out_dir: pathlib.Path,
    idx: int,
    start_dt: dt.date,
    dates: list[dt.date],
    sleep_regime: dict[dt.date, float],
    rng: random.Random,
) -> OuraSleepStats:
    """Write all Oura v2 sleep, daily summary, rest-mode, and enhanced-tag CSVs."""
    part = f"part_{idx:03d}"
    travel_start, travel_end = start_dt + dt.timedelta(days=95), start_dt + dt.timedelta(days=100)
    rest_start, rest_end = start_dt + dt.timedelta(days=132), start_dt + dt.timedelta(days=134)
    rest_mode_set = {
        rest_start + dt.timedelta(days=k) for k in range((rest_end - rest_start).days + 1)
    }

    long_sleep_sec, n_long, n_naps = _write_oura_sleep_csv(
        out_dir, part, dates, sleep_regime, rest_mode_set, rng
    )
    _write_oura_scores_csvs(out_dir, part, dates, sleep_regime, rest_mode_set, rng)
    _write_oura_activity_csv(out_dir, part, dates, rest_mode_set, rng)
    _write_oura_stress_resilience_csvs(out_dir, part, dates, sleep_regime, rng)
    _write_oura_cardio_spo2_csvs(out_dir, part, dates, rng)
    _write_oura_tags_and_rest_csvs(
        out_dir, part, start_dt, travel_start, travel_end, rest_start, rest_end
    )
    return OuraSleepStats(
        long_sleep_sec=long_sleep_sec,
        n_long_sleep=n_long,
        n_naps=n_naps,
        n_tagged_travel_days=(travel_end - travel_start).days + 1,
        rest_mode_dates=sorted(d.isoformat() for d in rest_mode_set),
    )
