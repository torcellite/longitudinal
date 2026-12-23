"""Personal tracker loaders for habits, body metrics, wellbeing, lung, supplements, and meals."""

from __future__ import annotations

import datetime as dt
import re
from typing import Any

import duckdb

from .parsers import parse_date, parse_dose_mg, to_float, to_int
from .schema import BODY_METRIC_CANONICAL, INCHES_TO_CM

INCHES_NOTE_RE = re.compile(r"\b(?:inch|inches)\b", re.IGNORECASE)


def _cell(row: list[str], idx: int | None) -> str:
    if idx is None or idx >= len(row):
        return ""
    return row[idx].strip()


def _habit_indices(header: list[str]) -> tuple[dict[str, int | None], list[tuple[int, dt.date]]]:
    lower = [c.strip().lower() for c in header]
    idx_map: dict[str, int | None] = {
        "cat": lower.index("category") if "category" in lower else 0,
        "hab": (
            lower.index("habit")
            if "habit" in lower
            else (lower.index("activity") if "activity" in lower else 1)
        ),
        "wgoal": lower.index("weekly goal") if "weekly goal" in lower else None,
        "wtgt": (
            lower.index("weekly acceptable target") if "weekly acceptable target" in lower else None
        ),
        "start": lower.index("tracking start date") if "tracking start date" in lower else None,
        "end": lower.index("tracking end date") if "tracking end date" in lower else None,
    }
    date_cols = [(i, d) for i, col in enumerate(header) if (d := parse_date(col)) is not None]
    return idx_map, date_cols


def load_habits(con: duckdb.DuckDBPyConnection, rows: list[list[str]]) -> None:
    """Normalize wide habit tracker CSV rows into ``habits_daily``."""
    if len(rows) < 2:
        return
    idx, date_cols = _habit_indices(rows[0])
    batch: list[tuple[Any, ...]] = []
    for row in rows[1:]:
        hab = _cell(row, idx["hab"])
        if not hab:
            continue
        cat = _cell(row, idx["cat"])
        wgoal = to_int(_cell(row, idx["wgoal"]))
        wtgt = to_int(_cell(row, idx["wtgt"]))
        tstart = parse_date(_cell(row, idx["start"]))
        tend = parse_date(_cell(row, idx["end"]))
        for col_idx, day in date_cols:
            if (tstart is not None and day < tstart) or (tend is not None and day > tend):
                completed: bool | None = None
            else:
                completed = _cell(row, col_idx).upper() == "TRUE"
            batch.append((day, cat, hab, wgoal, wtgt, tstart, tend, completed))
    if batch:
        con.executemany("INSERT INTO habits_daily VALUES (?, ?, ?, ?, ?, ?, ?, ?)", batch)


def load_body_composition(con: duckdb.DuckDBPyConnection, rows: list[list[str]]) -> None:
    """Load body composition weigh-ins and scans into ``body_composition``."""
    if len(rows) < 2:
        return
    batch: list[tuple[Any, ...]] = []
    for row in rows[1:]:
        day = parse_date(_cell(row, 0))
        src = _cell(row, 1)
        if day is None or not src:
            continue
        batch.append(
            (
                day,
                src,
                to_float(_cell(row, 2)),
                to_float(_cell(row, 3)),
                to_float(_cell(row, 4)),
                to_float(_cell(row, 5)),
                to_int(_cell(row, 6)),
                _cell(row, 7) or None,
            )
        )
    if batch:
        con.executemany("INSERT INTO body_composition VALUES (?, ?, ?, ?, ?, ?, ?, ?)", batch)


def _extract_measurement_columns(header: list[str]) -> list[tuple[int, str]]:
    raw_cols: list[tuple[int, str]] = []
    seen: set[str] = set()
    for ci in range(1, len(header)):
        name = header[ci].strip()
        if not name or name.lower() in seen:
            break
        canon = BODY_METRIC_CANONICAL.get(name.lower())
        if canon is not None:
            seen.add(name.lower())
            raw_cols.append((ci, canon))
    return raw_cols


def load_body_measurements(con: duckdb.DuckDBPyConnection, rows: list[list[str]]) -> None:
    """Load body measurements into ``body_measurements``, stripping Goal/delta rows."""
    is_inches = any(INCHES_NOTE_RE.search(" ".join(r)) for r in rows[:3])
    mult = INCHES_TO_CM if is_inches else 1.0
    hdr_idx = next(
        (i for i, r in enumerate(rows[:6]) if r and r[0].strip().lower() == "date"),
        None,
    )
    if hdr_idx is None:
        return

    raw_cols = _extract_measurement_columns(rows[hdr_idx])
    batch: list[tuple[Any, ...]] = []
    for row in rows[hdr_idx + 1 :]:
        day = parse_date(_cell(row, 0))
        if day is None:
            continue
        for ci, metric in raw_cols:
            val = to_float(_cell(row, ci))
            if val is not None and val > 0:
                batch.append((day, metric, round(val * mult, 2)))
    if batch:
        con.executemany("INSERT INTO body_measurements VALUES (?, ?, ?)", batch)


def load_mental_wellbeing(con: duckdb.DuckDBPyConnection, rows: list[list[str]]) -> None:
    """Load daily qualitative wellbeing ratings and notes into ``mental_wellbeing``."""
    if len(rows) < 2:
        return
    batch: list[tuple[Any, ...]] = []
    for row in rows[1:]:
        day = parse_date(_cell(row, 0))
        if day is None:
            continue
        vals = [_cell(row, i) or None for i in range(1, 6)]
        if any(vals):
            batch.append((day, *vals))
    if batch:
        con.executemany("INSERT INTO mental_wellbeing VALUES (?, ?, ?, ?, ?, ?)", batch)


def load_lung_exhalation(con: duckdb.DuckDBPyConnection, rows: list[list[str]]) -> None:
    """Load peak expiratory flow readings (L/min) into ``lung_exhalation``."""
    if len(rows) < 2:
        return
    batch: list[tuple[Any, ...]] = []
    for row in rows[1:]:
        day = parse_date(_cell(row, 0))
        val = to_float(_cell(row, 1))
        if day is not None and val is not None:
            batch.append((day, val))
    if batch:
        con.executemany("INSERT INTO lung_exhalation VALUES (?, ?)", batch)


def load_supplements(con: duckdb.DuckDBPyConnection, rows: list[list[str]]) -> None:
    """Normalize wide supplement logs into metric milligrams in ``supplements``."""
    if len(rows) < 2:
        return
    header = rows[0]
    other_idx: int | None = None
    item_cols: list[tuple[int, str]] = []
    for ci in range(1, len(header)):
        name = header[ci].strip()
        if not name:
            continue
        if name.lower() == "other changes":
            other_idx = ci
        else:
            item_cols.append((ci, name))

    batch: list[tuple[Any, ...]] = []
    for row in rows[1:]:
        day = parse_date(_cell(row, 0))
        if day is None:
            continue
        other = _cell(row, other_idx) or None
        for ci, item in item_cols:
            dose_mg = parse_dose_mg(_cell(row, ci))
            if dose_mg is not None:
                batch.append((day, item, dose_mg, other))
    if batch:
        con.executemany("INSERT INTO supplements VALUES (?, ?, ?, ?)", batch)


def _parse_meal_time(raw: str) -> dt.time | None:
    if not raw:
        return None
    parts = raw.split(":")
    if len(parts) < 2:
        return None
    return dt.time(int(parts[0]), int(parts[1]), int(parts[2]) if len(parts) > 2 else 0)


def load_meals(con: duckdb.DuckDBPyConnection, rows: list[list[str]]) -> None:
    """Normalize categorical nutrition ratings into ``meals``."""
    if len(rows) < 2:
        return
    col_idx = {c.strip().lower(): i for i, c in enumerate(rows[0])}
    slots = [
        ("breakfast", col_idx.get("breakfast"), col_idx.get("breakfast time")),
        ("lunch", col_idx.get("lunch"), col_idx.get("lunch time")),
        ("snack", col_idx.get("snack"), col_idx.get("snack time")),
        ("dinner", col_idx.get("dinner"), col_idx.get("dinner time")),
        ("overall", col_idx.get("overall"), None),
    ]
    batch: list[tuple[Any, ...]] = []
    for row in rows[1:]:
        day = parse_date(_cell(row, 0))
        if day is None:
            continue
        for mtype, rating_i, time_i in slots:
            rating = _cell(row, rating_i)
            if rating:
                batch.append((day, mtype, _parse_meal_time(_cell(row, time_i)), rating))
    if batch:
        con.executemany("INSERT INTO meals VALUES (?, ?, ?, ?)", batch)
