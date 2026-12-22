"""Synthetic personal-biometrics CSV writers (habits, body comp, measurements, nutrition)."""

from __future__ import annotations

import csv
import datetime as dt
import pathlib
import random
from dataclasses import dataclass

SLEEP_HABIT_KEY = "Slept for 7 - 8 hours (15 min buffer)"
BINGE_HABIT_KEY = "Binge Eating"

HABIT_SPECS: list[tuple[str, str, int, int, int, int | None, float]] = [
    ("Essential", "Family Time", 7, 5, 10, None, 0.85),
    ("Essential", SLEEP_HABIT_KEY, 7, 5, 35, None, 0.65),
    ("Essential", "Woke up @ 7:30 AM (15m buffer)", 7, 5, 35, None, 0.70),
    ("Essential", "Brushed & ready to sleep by 10:30 pm", 7, 7, 110, None, 0.72),
    ("Essential", "Slept @ 11:30 PM (15 min buffer)", 7, 5, 35, None, 0.66),
    ("Essential", "At or under calorie limit", 7, 5, 35, None, 0.58),
    ("Essential", "Total Screen Time <= 2 hours", 7, 5, 40, None, 0.68),
    ("Essential", "No entertainment while eating", 7, 5, 145, None, 0.45),
    ("Essential", "Morning Stretch Routine", 5, 3, 20, 115, 0.64),
    ("Essential", "Practice Journaling & Mindfulness", 7, 5, 65, None, 0.62),
    ("Essential, Exercise", "Movement", 7, 4, 0, None, 0.82),
    ("Essential, Exercise", "Walk target steps per day", 7, 5, 30, None, 0.74),
    ("Hobby, Exercise", "Strength Training", 3, 2, 20, None, 0.40),
    ("Hobby, Exercise", "Run / Jump Rope", 1, 0, 15, None, 0.22),
    ("Hobby, Exercise", "Bike", 1, 1, 70, None, 0.14),
    ("Hobby", "Read", 5, 3, 12, None, 0.60),
    ("Work", "Satisfactory Workday", 5, 4, 25, None, 0.72),
    ("Vice", "Doomscrolling", 0, 1, 15, None, 0.22),
    ("Vice", BINGE_HABIT_KEY, 0, 2, 15, None, 0.16),
    ("Mood", "Happy Day", 7, 5, 10, None, 0.75),
    ("Mood", "Medium Day", 1, 2, 10, None, 0.20),
    ("Mood", "Unhappy Day", 1, 2, 10, None, 0.05),
]

MEASUREMENT_METRICS: list[tuple[str, str, float, float]] = [
    ("Neck", "Neck", 17.0, 14.2),
    ("Shoulder", "Shoulder", 55.0, 45.5),
    ("Chest", "Chest", 48.0, 39.2),
    ("Left Bicep", "Left Bicep", 17.5, 12.1),
    ("Right Bicep", "Right Bicep", 17.5, 12.2),
    ("Waist", "Waist", 34.0, 37.8),
    ("Hip", "Hip", 41.0, 44.2),
    ("Left Quad", "Left Quad", 22.0, 25.8),
    ("Left calf", "Left Calf", 17.0, 14.2),
    ("Right quad", "Right Quad", 22.0, 26.0),
    ("Right calf", "Right Calf", 17.0, 14.3),
]

WELLBEING_LEVELS: list[str] = [
    "None",
    "Only had it once or twice",
    "Missed it once or twice",
    "Always",
]


@dataclass(frozen=True)
class HabitData:
    """Generated daily habit completion matrices and tracking bounds."""

    values: dict[str, dict[dt.date, bool | None]]
    start_dates: dict[str, str]
    end_dates: dict[str, str | None]


@dataclass(frozen=True)
class BodyCompStats:
    """Planted ground-truth statistics from generated body composition CSVs."""

    n_bia_weighins: int
    n_dexa_scans: int
    dexa_lean_offset_kg: float
    dexa_fat_offset_kg: float
    planted_hx: list[float]
    planted_ox: list[float]
    planted_y: list[float]
    binge_comment_dates: list[str]


def _write_csv(path: pathlib.Path, header: list[str], rows: list[list[str]]) -> None:
    with path.open("w", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)
        writer.writerow(header)
        writer.writerows(rows)


def _habit_prob(act: str, reg: float, base_p: float, rng: random.Random) -> float:
    if "Slept for 7 - 8 hours" in act:
        return reg
    if "Slept @ 11:30 PM" in act:
        return max(0.05, min(0.95, reg + rng.uniform(-0.08, 0.08)))
    if act == BINGE_HABIT_KEY:
        return max(0.02, min(0.65, 0.32 - 0.25 * reg))
    if act == "At or under calorie limit":
        return max(0.10, min(0.92, 0.30 + 0.50 * reg))
    return base_p


def _simulate_habit_matrix(
    start_dt: dt.date,
    dates: list[dt.date],
    sleep_regime: dict[dt.date, float],
    rng: random.Random,
) -> HabitData:
    values: dict[str, dict[dt.date, bool | None]] = {}
    start_dates: dict[str, str] = {}
    end_dates: dict[str, str | None] = {}

    for _, act, _, _, start_off, end_off, base_p in HABIT_SPECS:
        tstart = start_dt + dt.timedelta(days=start_off)
        tend = (start_dt + dt.timedelta(days=end_off)) if end_off is not None else None
        start_dates[act] = tstart.isoformat()
        end_dates[act] = tend.isoformat() if tend is not None else None
        values[act] = {
            d: (
                None
                if d < tstart or (tend is not None and d > tend)
                else rng.random() < _habit_prob(act, sleep_regime[d], base_p, rng)
            )
            for d in dates
        }

    for day in dates:
        if values["Happy Day"][day] is None:
            continue
        roll = rng.random()
        happy = roll < 0.72 + 0.15 * (sleep_regime[day] - 0.5)
        medium = not happy and roll < 0.93
        values["Happy Day"][day] = happy
        values["Medium Day"][day] = medium
        values["Unhappy Day"][day] = not happy and not medium
    return HabitData(values=values, start_dates=start_dates, end_dates=end_dates)


def build_and_write_habits(
    out_dir: pathlib.Path,
    start_dt: dt.date,
    dates: list[dt.date],
    sleep_regime: dict[dt.date, float],
    rng: random.Random,
) -> HabitData:
    """Generate wide ``habit_tracker.csv`` and ``habit_trends.csv`` distractor."""
    habits = _simulate_habit_matrix(start_dt, dates, sleep_regime, rng)
    end_dt = dates[-1]
    dates_desc = list(reversed(dates))
    rows: list[list[str]] = []
    for cat, act, wgoal, wtgt, start_off, end_off, _ in HABIT_SPECS:
        tstart = start_dt + dt.timedelta(days=start_off)
        tend_s = (start_dt + dt.timedelta(days=end_off)).isoformat() if end_off is not None else ""
        start_col = 8 + (end_dt - tstart).days + 1
        row = [cat, act, str(wgoal), str(wtgt), tstart.isoformat(), tend_s, str(start_col), "FALSE"]
        for day in dates_desc:
            val = habits.values[act][day]
            cell = "" if val is None else ("TRUE" if val else ("FALSE" if day == end_dt else ""))
            row.append(cell)
        rows.append(row)

    header = [
        "Category",
        "Activity",
        "Weekly Goal",
        "Weekly Acceptable Target",
        "Tracking Start Date",
        "Tracking End Date",
        "Tracking Start Col",
        "Tracker Template",
        *[d.isoformat() for d in dates_desc],
    ]
    _write_csv(out_dir / "habit_tracker.csv", header, rows)
    _write_csv(
        out_dir / "habit_trends.csv",
        [
            "Category",
            "Activity",
            "Weekly Goal",
            "Weekly Acceptable Target",
            "Review State",
            "This Week",
        ],
        [["Essential", "Family Time", "7.00", "5.00", "Steady, great job", "6.00"]],
    )
    return habits


def _rolling_habit_rate(
    habit_values: dict[str, dict[dt.date, bool | None]],
    act_name: str,
    target_date: dt.date,
    window_days: int = 14,
) -> float:
    vals = [
        1.0 if v else 0.0
        for delta in range(window_days + 1)
        if (v := habit_values[act_name].get(target_date - dt.timedelta(days=delta))) is not None
    ]
    return sum(vals) / len(vals) if vals else 0.5


def _rolling_oura_hours(
    oura_long_sleep_sec: dict[dt.date, int],
    target_date: dt.date,
    window_days: int = 14,
) -> float:
    vals = [
        oura_long_sleep_sec[d] / 3600.0
        for delta in range(window_days + 1)
        if (d := target_date - dt.timedelta(days=delta)) in oura_long_sleep_sec
    ]
    return sum(vals) / len(vals) if vals else 7.0


def _build_bia_row(
    day: dt.date,
    base_weight: float,
    effect: str,
    s14: float,
    o14: float,
    b14: float,
    rng: random.Random,
) -> tuple[tuple[dt.date, str, float, float, float, str, int, str], bool]:
    if effect == "negative":
        mass = base_weight - 2.6 * (s14 - 0.5) - 1.1 * (o14 - 7.0) + rng.gauss(0.0, 0.22)
    elif effect == "weak_negative":
        mass = base_weight - 1.2 * (s14 - 0.5) - 0.4 * (o14 - 7.0) + rng.gauss(0.0, 0.55)
    else:
        mass = base_weight + rng.gauss(0.0, 0.9)
    mass_r = round(mass, 2)
    lean = round(mass * 0.73 + rng.gauss(0.0, 0.2), 2)
    fat = round(mass - lean, 2)
    rmr = round(1650 + (lean - 60.0) * 14)
    is_binge = b14 > 0.22
    comment = (
        "Binge-y stretch with poor sleep consistency and late snacks."
        if is_binge
        else ("Steady sleep routine and strong food noise control." if s14 > 0.75 else "")
    )
    return (day, "SmartScale-BIA", mass_r, lean, fat, "", rmr, comment), is_binge


def write_body_composition_csv(
    out_dir: pathlib.Path,
    start_dt: dt.date,
    n_days: int,
    sleep_weight_effect: str,
    weighin_regime: str,
    habit_values: dict[str, dict[dt.date, bool | None]],
    oura_long_sleep_sec: dict[dt.date, int],
    include_oura: bool,
    rng: random.Random,
) -> BodyCompStats:
    """Write ``body_composition.csv`` with planted 14-day sleep signal and DEXA offset."""
    base_weight = rng.uniform(76.0, 88.0)
    dexa_lean_off, dexa_fat_off = -11.5, 9.0
    bia_offs, dexa_offs = (
        ([55, 75, 98, 120, 145, 168], [48])
        if weighin_regime == "sparse_small_n"
        else (list(range(50, n_days, 7)), [46, 130])
    )

    bc_rows: list[tuple[dt.date, str, float, float, float, str, int, str]] = []
    planted_hx, planted_ox, planted_y, binge_dates = [], [], [], []
    for off in bia_offs:
        day = start_dt + dt.timedelta(days=off)
        s14 = _rolling_habit_rate(habit_values, SLEEP_HABIT_KEY, day, 14)
        o14 = _rolling_oura_hours(oura_long_sleep_sec, day, 14) if include_oura else 6.0 + 2.0 * s14
        b14 = _rolling_habit_rate(habit_values, BINGE_HABIT_KEY, day, 14)
        row, is_binge = _build_bia_row(day, base_weight, sleep_weight_effect, s14, o14, b14, rng)
        bc_rows.append(row)
        planted_hx.append(s14)
        planted_ox.append(o14)
        planted_y.append(row[2])
        if is_binge:
            binge_dates.append(day.isoformat())

    for off in dexa_offs:
        day = start_dt + dt.timedelta(days=off)
        mass_r = round(base_weight + rng.gauss(0.0, 0.4), 2)
        d_lean = round(mass_r * 0.73 + dexa_lean_off, 2)
        d_fat = round(mass_r * 0.27 + dexa_fat_off, 2)
        bmc = round(mass_r - d_lean - d_fat, 2)
        bc_rows.append(
            (
                day,
                "DEXA-Lab",
                mass_r,
                d_lean,
                d_fat,
                f"{bmc:.2f}",
                round(1420 + rng.gauss(0, 15)),
                "Baseline clinical DEXA scan.",
            )
        )

    bc_rows.sort(key=lambda r: r[0], reverse=True)
    header = [
        "Date",
        "Source",
        "Total Mass (kg)",
        "Lean Mass (kg)",
        "Fat Mass(kg)",
        "Bone Mineral Content",
        "Resting Metabolic Rate",
        "Comments",
    ]
    rows_str = [
        [d.isoformat(), src, f"{tot:.2f}", f"{ln:.2f}", f"{ft:.2f}", bmc, str(rmr), cm]
        for d, src, tot, ln, ft, bmc, rmr, cm in bc_rows
    ]
    _write_csv(out_dir / "body_composition.csv", header, rows_str)
    return BodyCompStats(
        len(bia_offs),
        len(dexa_offs),
        dexa_lean_off,
        dexa_fat_off,
        planted_hx,
        planted_ox,
        planted_y,
        binge_dates,
    )


def write_body_measurements_csv(
    out_dir: pathlib.Path,
    start_dt: dt.date,
    n_days: int,
    rng: random.Random,
) -> None:
    """Write 3-row-header ``body_measurements.csv`` (inches + Goal + delta columns)."""
    bm_dates = list(reversed([start_dt + dt.timedelta(days=o) for o in range(25, n_days, 24)]))
    raw_headers = [m[0] for m in MEASUREMENT_METRICS]
    rows: list[list[str]] = [
        [
            "Goal (18% BF)",
            *[f"{m[2]:g}" for m in MEASUREMENT_METRICS],
            "",
            *[""] * len(MEASUREMENT_METRICS),
        ],
        ["Date", *raw_headers, "", *raw_headers],
    ]
    for i, day in enumerate(bm_dates):
        progress = (len(bm_dates) - 1 - i) / max(1, len(bm_dates) - 1)
        raw_vals, deltas = [], []
        for _, _, goal, start_v in MEASUREMENT_METRICS:
            cur = round(start_v + 0.15 * progress * (goal - start_v) + rng.gauss(0, 0.15), 2)
            raw_vals.append(f"{cur:.2f}")
            deltas.append(f"{round(cur - goal, 2):.2f}")
        rows.append([day.isoformat(), *raw_vals, "", *deltas])
    _write_csv(out_dir / "body_measurements.csv", ["", "All measurements are in inches."], rows)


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

    _write_csv(
        out_dir / "mental_wellbeing.csv",
        ["Date", "Emotion Regulation", "Food Noise Control", "Focus", "Endurance", "General Mood"],
        wb_rows,
    )
    lung_dates = list(
        reversed([start_dt + dt.timedelta(days=o) for o in range(110, len(dates), 6)])
    )
    _write_csv(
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
    _write_csv(out_dir / "supplements.csv", header, rows)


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
    _write_csv(out_dir / "nutrition.csv", header, rows)
