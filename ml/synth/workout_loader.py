"""Cardio and strength workout CSV loaders normalizing Stage 1 training logs into DuckDB."""

from __future__ import annotations

import datetime as dt
import re
from typing import Any

import duckdb

from .parsers import parse_date, parse_duration_sec, to_float, to_int
from .schema import LB_TO_KG

WEEK_HDR_RE = re.compile(r"^Week\s+(\d+)\s*\(([^)]+)\)\s*$", re.IGNORECASE)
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
