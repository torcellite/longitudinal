"""Synthetic Oura Ring v2 daily summary, rest-mode, and enhanced-tag CSV writers."""

from __future__ import annotations

import csv
import datetime as dt
import pathlib
import random
from dataclasses import dataclass

REST_MODE_START_OFFSET = 132
REST_MODE_END_OFFSET = 134


@dataclass(frozen=True)
class OuraDailyStats:
    """Planted ground-truth summary from generated Oura daily CSVs."""

    n_tagged_travel_days: int
    rest_mode_dates: list[str]


def rest_mode_dates_for_start(start_dt: dt.date) -> set[dt.date]:
    """Return the planted rest-mode date set for a profile starting on ``start_dt``."""
    return {
        start_dt + dt.timedelta(days=offset)
        for offset in range(REST_MODE_START_OFFSET, REST_MODE_END_OFFSET + 1)
    }


def _write_csv(path: pathlib.Path, header: list[str], rows: list[list[str]]) -> None:
    with path.open("w", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)
        writer.writerow(header)
        writer.writerows(rows)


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


def write_oura_daily_csvs(
    out_dir: pathlib.Path,
    idx: int,
    start_dt: dt.date,
    dates: list[dt.date],
    sleep_regime: dict[dt.date, float],
    rng: random.Random,
) -> OuraDailyStats:
    """Write Oura v2 daily summary, rest-mode, enhanced-tag, and metadata CSVs."""
    part = f"part_{idx:03d}"
    travel_start = start_dt + dt.timedelta(days=95)
    travel_end = start_dt + dt.timedelta(days=100)
    rest_start = start_dt + dt.timedelta(days=REST_MODE_START_OFFSET)
    rest_end = start_dt + dt.timedelta(days=REST_MODE_END_OFFSET)
    rest_mode_set = rest_mode_dates_for_start(start_dt)

    _write_oura_scores_csvs(out_dir, part, dates, sleep_regime, rest_mode_set, rng)
    _write_oura_activity_csv(out_dir, part, dates, rest_mode_set, rng)
    _write_oura_stress_resilience_csvs(out_dir, part, dates, sleep_regime, rng)
    _write_oura_cardio_spo2_csvs(out_dir, part, dates, rng)
    _write_oura_tags_and_rest_csvs(
        out_dir, part, start_dt, travel_start, travel_end, rest_start, rest_end
    )
    return OuraDailyStats(
        n_tagged_travel_days=(travel_end - travel_start).days + 1,
        rest_mode_dates=sorted(d.isoformat() for d in rest_mode_set),
    )
