"""Shared CSV readers, scalar parsers, and header-driven file role classifier."""

from __future__ import annotations

import csv
import datetime as dt
import pathlib
import re

DATE_RE = re.compile(r"^\d{4}-\d{2}-\d{2}$")
DOSE_RE = re.compile(r"^\s*([0-9]+(?:\.[0-9]+)?)\s*([a-zA-Z]+)?\s*$")


def to_float(val: str | None) -> float | None:
    """Parse a stripped numeric string into a float, returning None if blank."""
    if val is None:
        return None
    stripped = val.strip()
    return float(stripped) if stripped else None


def to_int(val: str | None) -> int | None:
    """Parse a numeric string into a rounded int, returning None if blank."""
    parsed = to_float(val)
    return round(parsed) if parsed is not None else None


def parse_date(val: str | None) -> dt.date | None:
    """Parse an ISO YYYY-MM-DD date string, returning None when unmatched."""
    if not val:
        return None
    stripped = val.strip()
    return dt.date.fromisoformat(stripped) if DATE_RE.match(stripped) else None


def parse_ts(val: str | None) -> dt.datetime | None:
    """Parse an ISO timestamp string into a timezone-naive datetime."""
    if not val or not val.strip():
        return None
    normalized = val.strip().replace("Z", "+00:00")
    return dt.datetime.fromisoformat(normalized).replace(tzinfo=None)


def parse_duration_sec(val: str | None) -> int | None:
    """Parse hh:mm:ss or mm:ss duration strings into integer seconds."""
    if not val or not val.strip():
        return None
    parts = [p.strip() for p in val.strip().split(":")]
    if len(parts) == 3:
        return int(parts[0]) * 3600 + int(parts[1]) * 60 + int(parts[2])
    if len(parts) == 2:
        return int(parts[0]) * 60 + int(parts[1])
    return None


def parse_dose_mg(raw: str) -> float | None:
    """Parse single-unit dosage strings ('5 mg', '320 mcg', '3 g') into milligrams."""
    match = DOSE_RE.match(raw.strip())
    if not match:
        return None
    val = float(match.group(1))
    unit = (match.group(2) or "mg").lower()
    if unit in ("mcg", "ug"):
        return round(val / 1000.0, 6)
    if unit == "g":
        return round(val * 1000.0, 4)
    return round(val, 4)


def read_csv_rows(path: pathlib.Path) -> list[list[str]]:
    """Read all rows from a UTF-8 CSV file as lists of strings."""
    with path.open("r", encoding="utf-8", newline="") as f:
        return list(csv.reader(f))


def read_csv_dicts(path: pathlib.Path) -> list[dict[str, str]]:
    """Read a UTF-8 CSV file into dicts with lowercased, stripped keys and values."""
    with path.open("r", encoding="utf-8", newline="") as f:
        reader = csv.DictReader(f)
        return [
            {(k.strip().lower() if k else ""): (v.strip() if v else "") for k, v in row.items()}
            for row in reader
        ]


def _classify_oura_csv(fname: str, h0_set: set[str]) -> str | None:
    rules: list[tuple[bool, str]] = [
        ({"bedtime_start", "total_sleep_duration", "type"}.issubset(h0_set), "oura_sleep"),
        ({"temperature_deviation", "day"}.issubset(h0_set), "oura_daily_readiness"),
        ({"steps", "active_calories", "day"}.issubset(h0_set), "oura_daily_activity"),
        ({"stress_high", "recovery_high", "day"}.issubset(h0_set), "oura_daily_stress"),
        ({"level", "day"}.issubset(h0_set) and "resilience" in fname, "oura_daily_resilience"),
        ({"breathing_disturbance_index", "day"}.issubset(h0_set), "oura_daily_spo2"),
        ({"vascular_age", "day"}.issubset(h0_set), "oura_daily_cardiovascular_age"),
        ({"vo2_max", "day"}.issubset(h0_set), "oura_vo2_max"),
        ({"start_day", "end_day", "tag_type_code"}.issubset(h0_set), "oura_enhanced_tag"),
        (
            {"start_day", "end_day"}.issubset(h0_set) and "rest_mode" in fname,
            "oura_rest_mode_period",
        ),
        ({"day", "score"}.issubset(h0_set) and "daily_sleep" in fname, "oura_daily_sleep"),
        ({"activity", "day", "calories", "intensity"}.issubset(h0_set), "oura_workout"),
        ({"timestamp", "bpm", "source"}.issubset(h0_set), "oura_heartrate"),
        ("oura_" in fname, "ignore"),
    ]
    for matched, role in rules:
        if matched:
            return role
    return None


def _classify_personal_csv(
    fname: str, rows: list[list[str]], h0: list[str], h0_set: set[str]
) -> str:
    has_neck_header = any(
        r and r[0].strip().lower() == "date" and len(r) >= 6 and r[1].strip().lower() == "neck"
        for r in rows[:5]
    )
    has_strength_header = any(
        len(r) >= 3 and r[0].strip().lower() == "exercise" and r[1].strip().lower() == "set"
        for r in rows[:5]
    )
    rules: list[tuple[bool, str]] = [
        (
            len(h0) >= 5
            and h0[0] == "category"
            and h0[1] in ("activity", "habit")
            and "tracking start date" in h0_set,
            "habit_tracker",
        ),
        (len(h0) >= 5 and h0[0] == "category" and "review state" in h0_set, "ignore"),
        (
            len(h0) >= 5
            and h0[0] == "date"
            and h0[1] == "source"
            and any("total mass" in col for col in h0),
            "body_composition",
        ),
        (has_neck_header, "body_measurements"),
        (len(h0) >= 5 and h0[0] == "date" and "emotion regulation" in h0_set, "mental_wellbeing"),
        (len(h0) >= 2 and h0[0] == "date" and "liters / min" in h0_set, "lung_exhalation"),
        (
            len(h0) >= 5 and h0[0] == "date" and "breakfast" in h0_set and "dinner" in h0_set,
            "meals",
        ),
        (
            len(h0) >= 6 and h0[0] == "date" and any("expected count" in col for col in h0),
            "jump_rope",
        ),
        (
            len(h0) >= 6 and h0[0] == "date" and any("expected distance" in col for col in h0),
            "running" if ("route" in h0_set or "running" in fname) else "cycling",
        ),
        (has_strength_header, "strength"),
        (
            len(h0) >= 3
            and h0[0] == "date"
            and ("other changes" in h0_set or "supplement" in fname),
            "supplements",
        ),
    ]
    for matched, role in rules:
        if matched:
            return role
    return "ignore"


def classify_csv(path: pathlib.Path, rows: list[list[str]]) -> str:
    """Detect the logical Stage 1 table role for a CSV from its header and filename.

    Args:
        path: Path to the CSV file being inspected.
        rows: Parsed CSV rows (at least the header rows).

    Returns:
        Canonical role string (e.g., 'habit_tracker', 'oura_sleep', or 'ignore').
    """
    if not rows:
        return "ignore"
    fname = path.name.lower()
    if "habit_trends" in fname:
        return "ignore"

    h0 = [c.strip().lower() for c in rows[0]]
    h0_set = set(h0)
    oura_role = _classify_oura_csv(fname, h0_set)
    if oura_role is not None:
        return oura_role
    return _classify_personal_csv(fname, rows, h0, h0_set)
