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


def write_wellbeing_and_lung_csvs(
    out_dir: pathlib.Path,
    start_dt: dt.date,
    dates: list[dt.date],
    habit_values: dict[str, dict[dt.date, bool | None]],
    rng: random.Random,
) -> None:
    """Write ``mental_wellbeing.csv`` and ``lung_exhalation.csv``."""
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
    lung_dates = list(
        reversed([start_dt + dt.timedelta(days=o) for o in range(110, len(dates), 6)])
    )
    write_csv(
        out_dir / "lung_exhalation.csv",
        ["Date", "Liters / min"],
        [[d.isoformat(), str(round(410 + rng.gauss(0, 35)))] for d in lung_dates],
    )


def write_supplements_csv(out_dir: pathlib.Path, dates: list[dt.date], rng: random.Random) -> None:
    """Write single-item metric ``supplements.csv``."""
    rows: list[list[str]] = []
    for i, day in enumerate(reversed(dates[-45:])):
        if i == 0:
            rows.append([day.isoformat()])
            continue
        rows.append(
            [
                day.isoformat(),
                "5 mg" if i < 35 else "10 mg",
                "160 mcg" if i < 5 else "320 mcg",
                "4.5 mcg" if i < 5 else "9 mcg",
                "3000 mg" if rng.random() < 0.92 else "",
                "210 mg" if rng.random() < 0.88 else "",
                "Stepped down evening inhaler dose" if i == 4 else "",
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
    """Write categorical ``nutrition.csv`` (header-only when ``empty_meals`` is True)."""
    rows: list[list[str]] = []
    if not empty_meals:
        for day in reversed(dates[-21:]):
            slept = bool(habit_values[SLEEP_HABIT_KEY].get(day))
            binged = bool(habit_values[BINGE_HABIT_KEY].get(day))
            bf = "Nutritious" if slept else rng.choice(["Fair", "Good"])
            lu = "Nutritious" if rng.random() < 0.75 else "Good"
            sn = "Limited" if binged else rng.choice(["Fair", "Good", "Nutritious"])
            dn = "Nutritious" if not binged else rng.choice(["Fair", "Limited"])
            ov = "Fair" if binged else ("Nutritious" if slept else "Good")
            rows.append([day.isoformat(), bf, "09:30", lu, "13:15", sn, "17:45", dn, "19:45", ov])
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
