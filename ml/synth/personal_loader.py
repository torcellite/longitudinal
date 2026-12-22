"""Personal tracker CSV loaders normalizing Stage 1 sheets into metric DuckDB tables."""

from __future__ import annotations

import datetime as dt
import re
from typing import Any

import duckdb

from .parsers import parse_date, parse_dose_mg, parse_duration_sec, to_float, to_int
from .schema import BODY_METRIC_CANONICAL, INCHES_TO_CM, LB_TO_KG

WEEK_HDR_RE = re.compile(r"^Week\s+(\d+)\s*\(([^)]+)\)\s*$", re.IGNORECASE)
INCHES_NOTE_RE = re.compile(r"\b(?:inch|inches)\b", re.IGNORECASE)
POUNDS_NOTE_RE = re.compile(r"\b(?:lbs?|pounds?)\b", re.IGNORECASE)

STRENGTH_METRIC_KEYS: dict[str, str] = {
    "weight": "weight",
    "reps": "reps",
    "volume": "volume",
    "rpe": "rpe",
    "expected max rpe volume": "expected_max_rpe_volume",
}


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


def _parse_cardio_row(row: list[str], day: dt.date, modality: str) -> dict[str, Any]:
    pace = parse_duration_sec(_cell(row, 6))
    is_jr = modality == "jump_rope"
    return {
        "date": day,
        "modality": modality,
        "expected_distance_km": None if is_jr else to_float(_cell(row, 1)),
        "distance_km": None if is_jr else to_float(_cell(row, 4)),
        "expected_count": to_int(_cell(row, 1)) if is_jr else None,
        "count": to_int(_cell(row, 4)) if is_jr else None,
        "duration_sec": parse_duration_sec(_cell(row, 5)),
        "pace_sec": float(pace) if pace is not None else None,
        "rpe": to_int(_cell(row, 7)),
        "route": None if is_jr else (_cell(row, 8) or None),
        "oura_active_kcal": None,
        "oura_intensity": None,
        "oura_avg_hr_bpm": None,
        "oura_max_hr_bpm": None,
    }


def parse_cardio_records(rows: list[list[str]], modality: str) -> list[dict[str, Any]]:
    """Parse running, cycling, or jump_rope CSV rows into staged cardio dicts."""
    if len(rows) < 2:
        return []
    records: list[dict[str, Any]] = []
    for row in rows[1:]:
        day = parse_date(_cell(row, 0))
        if day is not None:
            records.append(_parse_cardio_row(row, day, modality))
    return records


def _parse_strength_weeks(header: list[str]) -> list[tuple[int, int, dt.date | None, bool]]:
    weeks: list[tuple[int, int, dt.date | None, bool]] = []
    for ci in range(3, len(header)):
        match = WEEK_HDR_RE.match(header[ci].strip())
        if not match:
            continue
        wk_num = int(match.group(1))
        tag = match.group(2).strip()
        if tag.lower() == "skipped":
            weeks.append((ci, wk_num, None, True))
        else:
            wk_date = parse_date(tag)
            weeks.append((ci, wk_num, wk_date, wk_date is None))
    return weeks


def _collect_strength_rows(
    data_rows: list[list[str]],
    weeks: list[tuple[int, int, dt.date | None, bool]],
) -> tuple[
    dict[int, bool | None],
    dict[int, str | None],
    list[tuple[str, int]],
    dict[tuple[str, int, int], dict[str, float | None]],
]:
    gauge_by_col: dict[int, bool | None] = {}
    comments_by_col: dict[int, str | None] = {}
    set_metrics: dict[tuple[str, int, int], dict[str, float | None]] = {}
    set_order: list[tuple[str, int]] = []
    seen_sets: set[tuple[str, int]] = set()
    cur_exercise = ""
    cur_set: int | None = None

    for row in data_rows:
        if len(row) < 3:
            continue
        c0, c1, meas_l = row[0].strip(), row[1].strip(), row[2].strip().lower()
        if c0 == "-" and c1 == "-":
            _record_strength_metadata(row, meas_l, weeks, gauge_by_col, comments_by_col)
            continue
        cur_exercise = c0 or cur_exercise
        cur_set = to_int(c1) if c1 else cur_set
        metric_key = STRENGTH_METRIC_KEYS.get(meas_l)
        if not cur_exercise or cur_set is None or metric_key is None:
            continue
        if (cur_exercise, cur_set) not in seen_sets:
            seen_sets.add((cur_exercise, cur_set))
            set_order.append((cur_exercise, cur_set))
        for ci, _, _, _ in weeks:
            set_metrics.setdefault((cur_exercise, cur_set, ci), {})[metric_key] = to_float(
                _cell(row, ci)
            )
    return gauge_by_col, comments_by_col, set_order, set_metrics


def _record_strength_metadata(
    row: list[str],
    meas_l: str,
    weeks: list[tuple[int, int, dt.date | None, bool]],
    gauge_by_col: dict[int, bool | None],
    comments_by_col: dict[int, str | None],
) -> None:
    if meas_l == "max rpe gauge week":
        for ci, _, _, _ in weeks:
            raw = _cell(row, ci).upper()
            gauge_by_col[ci] = (raw == "TRUE") if raw in ("TRUE", "FALSE") else None
    elif meas_l == "comments":
        for ci, _, _, _ in weeks:
            comments_by_col[ci] = _cell(row, ci) or None


def load_strength(con: duckdb.DuckDBPyConnection, rows: list[list[str]], routine: str) -> None:
    """Normalize merged 5-row strength routine CSV blocks into ``strength_sets``."""
    is_lb = any(POUNDS_NOTE_RE.search(" ".join(r)) for r in rows[:2])
    mult = LB_TO_KG if is_lb else 1.0
    hdr_idx = next(
        (
            i
            for i, r in enumerate(rows[:5])
            if len(r) >= 3 and r[0].strip().lower() == "exercise" and r[1].strip().lower() == "set"
        ),
        None,
    )
    if hdr_idx is None:
        return

    weeks = _parse_strength_weeks(rows[hdr_idx])
    gauge_by_col, comments_by_col, set_order, set_metrics = _collect_strength_rows(
        rows[hdr_idx + 1 :], weeks
    )
    batch: list[tuple[Any, ...]] = []
    for ci, wk_num, wk_date, is_skipped in weeks:
        for ex, snum in set_order:
            metrics = set_metrics.get((ex, snum, ci))
            if not metrics:
                continue
            reps_f = metrics.get("reps")
            w_val, v_val = metrics.get("weight"), metrics.get("volume")
            exp_val = metrics.get("expected_max_rpe_volume")
            batch.append(
                (
                    wk_date,
                    routine,
                    wk_num,
                    is_skipped,
                    gauge_by_col.get(ci),
                    ex,
                    snum,
                    round(w_val * mult, 3) if w_val is not None else None,
                    round(reps_f) if reps_f is not None else None,
                    round(v_val * mult, 3) if v_val is not None else None,
                    metrics.get("rpe"),
                    round(exp_val * mult, 3) if exp_val is not None else None,
                    comments_by_col.get(ci),
                )
            )
    if batch:
        con.executemany(
            "INSERT INTO strength_sets VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
            batch,
        )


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
