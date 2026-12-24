"""Synthetic CSV writers for daily wellbeing, lung exhalation, supplements, and nutrition."""

from __future__ import annotations

import datetime as dt
import pathlib
import random

from .generator_habits_and_body import BINGE_HABIT_KEY, SLEEP_HABIT_KEY, write_csv

WELLBEING_LEVELS: list[str] = [
    "None",
    "Only had it once or twice",
    "Missed it once or twice",
    "Always",
]

INHALER_START_OFFSET = 90
INHALER_STEPDOWN_OFFSET = 155


def _fmt_hhmm(total_minutes: int) -> str:
    clamped = max(0, min(23 * 60 + 59, total_minutes))
    hours, minutes = divmod(clamped, 60)
    return f"{hours:02d}:{minutes:02d}"


def _sample_meal_times(slept: bool, binged: bool, rng: random.Random) -> tuple[str, str, str, str]:
    erratic = (not slept) or binged
    bf_m = round(rng.gauss(10 * 60 + 10, 35) if erratic else rng.gauss(8 * 60 + 30, 10))
    lu_m = round(rng.gauss(14 * 60 + 15, 35) if erratic else rng.gauss(12 * 60 + 45, 10))
    sn_m = round(rng.gauss(18 * 60 + 15, 30) if erratic else rng.gauss(16 * 60 + 30, 12))
    dn_m = round(rng.gauss(21 * 60 + 10, 35) if erratic else rng.gauss(19 * 60 + 0, 12))
    return _fmt_hhmm(bf_m), _fmt_hhmm(lu_m), _fmt_hhmm(sn_m), _fmt_hhmm(dn_m)


def _lung_peak_flow(day_offset: int, rng: random.Random) -> int:
    if day_offset < INHALER_START_OFFSET:
        base = 395.0
    elif day_offset < INHALER_STEPDOWN_OFFSET:
        base = 455.0
    else:
        base = 450.0
    return round(base + rng.gauss(0, 14))


def write_wellbeing_and_lung_csvs(
    out_dir: pathlib.Path,
    start_dt: dt.date,
    dates: list[dt.date],
    habit_values: dict[str, dict[dt.date, bool | None]],
    rng: random.Random,
) -> None:
    """Write ``mental_wellbeing.csv`` and inhaler-responsive ``lung_exhalation.csv``."""
    wb_rows: list[list[str]] = []
    for i, day in enumerate(reversed(dates[-30:])):
        slept = bool(habit_values[SLEEP_HABIT_KEY].get(day))
        binged = bool(habit_values[BINGE_HABIT_KEY].get(day))
        emo = WELLBEING_LEVELS[3] if slept else WELLBEING_LEVELS[2]
        fnc = (
            WELLBEING_LEVELS[0]
            if (binged and i % 3 == 0)
            else WELLBEING_LEVELS[1]
            if binged
            else WELLBEING_LEVELS[3]
            if slept
            else WELLBEING_LEVELS[2]
        )
        foc = WELLBEING_LEVELS[3] if slept else WELLBEING_LEVELS[2]
        endur = WELLBEING_LEVELS[3] if slept else rng.choice(WELLBEING_LEVELS[1:3])
        mood = (
            "Exhausted from poor sleep; struggled with late cravings."
            if (not slept and binged)
            else (
                "Solid focus and steady energy throughout the day."
                if slept and rng.random() < 0.35
                else ""
            )
        )
        wb_rows.append([day.isoformat(), emo, fnc, foc, endur, mood])

    write_csv(
        out_dir / "mental_wellbeing.csv",
        ["Date", "Emotion Regulation", "Food Noise Control", "Focus", "Endurance", "General Mood"],
        wb_rows,
    )
    lung_offsets = list(reversed(range(50, len(dates), 6)))
    lung_rows = [
        [(start_dt + dt.timedelta(days=off)).isoformat(), str(_lung_peak_flow(off, rng))]
        for off in lung_offsets
    ]
    write_csv(out_dir / "lung_exhalation.csv", ["Date", "Liters / min"], lung_rows)


def write_supplements_csv(out_dir: pathlib.Path, dates: list[dt.date], rng: random.Random) -> None:
    """Write single-item metric ``supplements.csv`` with inhaler step-down period."""
    start_dt = dates[0]
    supp_dates = list(reversed(dates[INHALER_START_OFFSET:]))
    rows: list[list[str]] = []
    for i, day in enumerate(supp_dates):
        if i == 0:
            rows.append([day.isoformat()])
            continue
        day_off = (day - start_dt).days
        stepped_down = day_off >= INHALER_STEPDOWN_OFFSET
        rows.append(
            [
                day.isoformat(),
                "5 mg" if i < 35 else "10 mg",
                "160 mcg" if stepped_down else "320 mcg",
                "4.5 mcg" if stepped_down else "9 mcg",
                "3000 mg" if rng.random() < 0.92 else "",
                "210 mg" if rng.random() < 0.88 else "",
                "Stepped down evening inhaler dose" if day_off == INHALER_STEPDOWN_OFFSET else "",
            ]
        )
    header = [
        "Date",
        "Allergy Relief",
        "Inhaler Steroid",
        "Inhaler Bronchodilator",
        "Creatine",
        "Magnesium Glycinate",
        "Other Changes",
    ]
    write_csv(out_dir / "supplements.csv", header, rows)


def write_nutrition_csv(
    out_dir: pathlib.Path,
    dates: list[dt.date],
    habit_values: dict[str, dict[dt.date, bool | None]],
    empty_meals: bool,
    rng: random.Random,
) -> None:
    """Write categorical ``nutrition.csv`` with realistic sleep-coupled meal-time variance."""
    rows: list[list[str]] = []
    if not empty_meals:
        for day in reversed(dates[-42:]):
            slept = bool(habit_values[SLEEP_HABIT_KEY].get(day))
            binged = bool(habit_values[BINGE_HABIT_KEY].get(day))
            bf = "Nutritious" if slept else rng.choice(["Fair", "Good"])
            lu = "Nutritious" if rng.random() < 0.75 else "Good"
            sn = "Limited" if binged else rng.choice(["Fair", "Good", "Nutritious"])
            dn = "Nutritious" if not binged else rng.choice(["Fair", "Limited"])
            ov = "Fair" if binged else ("Nutritious" if slept else "Good")
            bf_t, lu_t, sn_t, dn_t = _sample_meal_times(slept, binged, rng)
            rows.append([day.isoformat(), bf, bf_t, lu, lu_t, sn, sn_t, dn, dn_t, ov])
    header = [
        "Date",
        "Breakfast",
        "Breakfast Time",
        "Lunch",
        "Lunch Time",
        "Snack",
        "Snack Time",
        "Dinner",
        "Dinner Time",
        "Overall",
    ]
    write_csv(out_dir / "nutrition.csv", header, rows)
