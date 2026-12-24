"""Deterministic Stage 1 CSV (Personal + Oura v2) -> DuckDB orchestrator.

Materializes the canonical 9-ENUM + 11-table metric DuckDB schema defined in
RFC 001 Section 3 and re-exports ``SCHEMA_DDL`` and ``execute_readonly_sql``.
"""

from __future__ import annotations

import datetime as dt
import pathlib
from collections.abc import Callable
from typing import Any

import duckdb

from .oura_loader import (
    enrich_cardio_with_oura,
    load_daily_biometrics,
    load_oura_sleep,
    parse_oura_heartrate,
)
from .parsers import classify_csv, read_csv_dicts, read_csv_rows
from .personal_loader import (
    load_body_composition,
    load_body_measurements,
    load_habits,
    load_lung_exhalation,
    load_meals,
    load_mental_wellbeing,
    load_supplements,
)
from .schema import SCHEMA_DDL
from .sql_sandbox import execute_readonly_sql
from .workout_loader import load_strength, parse_cardio_records

__all__ = ["SCHEMA_DDL", "execute_readonly_sql", "load_csv_dir_to_duckdb"]

_PersonalLoader = Callable[[duckdb.DuckDBPyConnection, list[list[str]]], None]

_DIRECT_PERSONAL_LOADERS: dict[str, _PersonalLoader] = {
    "habit_tracker": load_habits,
    "body_composition": load_body_composition,
    "body_measurements": load_body_measurements,
    "mental_wellbeing": load_mental_wellbeing,
    "lung_exhalation": load_lung_exhalation,
    "supplements": load_supplements,
    "meals": load_meals,
}

_OURA_DAILY_ROLES: frozenset[str] = frozenset(
    {
        "oura_daily_sleep",
        "oura_daily_readiness",
        "oura_daily_activity",
        "oura_daily_stress",
        "oura_daily_resilience",
        "oura_daily_spo2",
        "oura_daily_cardiovascular_age",
        "oura_vo2_max",
        "oura_rest_mode_period",
        "oura_enhanced_tag",
    }
)


def _insert_cardio_sessions(
    con: duckdb.DuckDBPyConnection,
    cardio_records: list[dict[str, Any]],
) -> None:
    if not cardio_records:
        return
    con.executemany(
        "INSERT INTO cardio_sessions VALUES (" + ", ".join(["?"] * 14) + ")",
        [
            (
                r["date"],
                r["modality"],
                r["expected_distance_km"],
                r["distance_km"],
                r["expected_count"],
                r["count"],
                r["duration_sec"],
                r["pace_sec"],
                r["rpe"],
                r["route"],
                r["oura_active_kcal"],
                r["oura_intensity"],
                r["oura_avg_hr_bpm"],
                r["oura_max_hr_bpm"],
            )
            for r in cardio_records
        ],
    )


def load_csv_dir_to_duckdb(
    csv_dir: pathlib.Path,
    db_path: str = ":memory:",
) -> duckdb.DuckDBPyConnection:
    """Load Stage 1 personal and optional Oura v2 CSVs into DuckDB.

    Args:
        csv_dir: Directory containing exported Stage 1 CSV files.
        db_path: DuckDB database path (defaults to in-memory ``":memory:"``).

    Returns:
        Open ``DuckDBPyConnection`` populated with all 11 canonical metric tables.
    """
    con = duckdb.connect(db_path)
    con.execute(SCHEMA_DDL)

    cardio_records: list[dict[str, Any]] = []
    oura_daily: dict[str, list[dict[str, str]]] = {}
    oura_workouts: list[dict[str, str]] = []
    oura_hr_samples: list[tuple[dt.datetime, int]] = []

    for path in sorted(csv_dir.glob("*.csv")):
        rows = read_csv_rows(path)
        role = classify_csv(path, rows)
        if role in _DIRECT_PERSONAL_LOADERS:
            _DIRECT_PERSONAL_LOADERS[role](con, rows)
        elif role in ("running", "jump_rope", "cycling"):
            cardio_records.extend(parse_cardio_records(rows, role))
        elif role == "strength":
            routine = path.stem.lower().removeprefix("strength_") or "routine"
            load_strength(con, rows, routine)
        elif role == "oura_sleep":
            load_oura_sleep(con, read_csv_dicts(path))
        elif role in _OURA_DAILY_ROLES:
            oura_daily.setdefault(role, []).extend(read_csv_dicts(path))
        elif role == "oura_workout":
            oura_workouts.extend(read_csv_dicts(path))
        elif role == "oura_heartrate":
            oura_hr_samples.extend(parse_oura_heartrate(read_csv_dicts(path)))

    enrich_cardio_with_oura(cardio_records, oura_workouts, oura_hr_samples)
    _insert_cardio_sessions(con, cardio_records)
    if oura_daily:
        load_daily_biometrics(con, oura_daily)
    return con
