"""Single-purpose unit tests for Oura Ring v2 loaders and 1-to-1 cardio enrichment."""

from __future__ import annotations

import datetime as dt
from collections.abc import Iterator
from typing import Any

import duckdb
import pytest

from ml.synth.oura_loader import (
    enrich_cardio_with_oura,
    load_daily_biometrics,
    load_oura_sleep,
    parse_oura_heartrate,
)
from ml.synth.schema import SCHEMA_DDL


@pytest.fixture
def db_con() -> Iterator[duckdb.DuckDBPyConnection]:
    con = duckdb.connect(":memory:")
    con.execute(SCHEMA_DDL)
    try:
        yield con
    finally:
        con.close()


def test_load_oura_sleep_loads_overnight_and_nap_rows(db_con: duckdb.DuckDBPyConnection) -> None:
    dicts = [
        {
            "day": "2026-07-01",
            "type": "long_sleep",
            "total_sleep_duration": "25200",
            "efficiency": "92",
        },
        {
            "day": "2026-07-01",
            "type": "late_nap",
            "total_sleep_duration": "1800",
            "efficiency": "80",
        },
        {"day": "2026-07-01", "type": "unknown_type", "total_sleep_duration": "900"},
    ]
    load_oura_sleep(db_con, dicts)
    got = db_con.execute(
        "SELECT sleep_type, total_sleep_sec FROM sleep_periods ORDER BY sleep_type"
    ).fetchall()
    assert got == [("long_sleep", 25200), ("late_nap", 1800)]


def test_parse_oura_heartrate_filters_invalid_and_nonpositive_bpm() -> None:
    dicts = [
        {"timestamp": "2026-07-01T07:05:00Z", "bpm": "155"},
        {"timestamp": "2026-07-01T07:10:00Z", "bpm": "0"},
        {"timestamp": "", "bpm": "140"},
    ]
    assert parse_oura_heartrate(dicts) == [(dt.datetime(2026, 7, 1, 7, 5, 0), 155)]


def test_enrich_cardio_matches_same_day_runs_one_to_one_without_fanout() -> None:
    cardio: list[dict[str, Any]] = [
        {
            "date": dt.date(2026, 7, 1),
            "modality": "running",
            "distance_km": 5.0,
            "duration_sec": 1800,
            "oura_active_kcal": None,
            "oura_intensity": None,
            "oura_avg_hr_bpm": None,
            "oura_max_hr_bpm": None,
        },
        {
            "date": dt.date(2026, 7, 1),
            "modality": "running",
            "distance_km": 8.0,
            "duration_sec": 2880,
            "oura_active_kcal": None,
            "oura_intensity": None,
            "oura_avg_hr_bpm": None,
            "oura_max_hr_bpm": None,
        },
    ]
    workouts = [
        {
            "activity": "running",
            "day": "2026-07-01",
            "startdatetime": "2026-07-01T07:00:00",
            "enddatetime": "2026-07-01T07:30:00",
            "distance": "5020",
            "calories": "350",
            "intensity": "moderate",
        },
        {
            "activity": "running",
            "day": "2026-07-01",
            "startdatetime": "2026-07-01T17:00:00",
            "enddatetime": "2026-07-01T17:48:00",
            "distance": "8010",
            "calories": "560",
            "intensity": "hard",
        },
        {
            "activity": "walking",
            "day": "2026-07-01",
            "startdatetime": "2026-07-01T19:00:00",
            "enddatetime": "2026-07-01T19:30:00",
            "distance": "2500",
            "calories": "150",
            "intensity": "easy",
        },
    ]
    hr = [
        (dt.datetime(2026, 7, 1, 7, 15, 0), 150),
        (dt.datetime(2026, 7, 1, 17, 20, 0), 168),
        (dt.datetime(2026, 7, 1, 17, 30, 0), 172),
    ]
    enrich_cardio_with_oura(cardio, workouts, hr)
    got = [(r["oura_intensity"], r["oura_avg_hr_bpm"], r["oura_max_hr_bpm"]) for r in cardio]
    assert got == [("moderate", 150.0, 150), ("hard", 170.0, 172)]


def test_load_daily_biometrics_outer_joins_daily_sources_and_converts_km(
    db_con: duckdb.DuckDBPyConnection,
) -> None:
    oura_daily = {
        "oura_daily_sleep": [{"day": "2026-07-01", "score": "85"}],
        "oura_daily_readiness": [
            {"day": "2026-07-01", "score": "80", "temperature_deviation": "0.1"}
        ],
        "oura_daily_activity": [
            {"day": "2026-07-01", "steps": "9000", "equivalent_walking_distance": "7500"}
        ],
        "oura_daily_stress": [{"day": "2026-07-01", "day_summary": "restored"}],
        "oura_daily_resilience": [{"day": "2026-07-01", "level": "strong"}],
    }
    load_daily_biometrics(db_con, oura_daily)
    got = db_con.execute(
        "SELECT sleep_score, readiness_score, equiv_walking_km, stress_summary, resilience_level "
        "FROM daily_biometrics"
    ).fetchone()
    assert got == (85, 80, 7.5, "restored", "strong")


def test_load_daily_biometrics_expands_multiday_rest_mode_and_deduplicates_tags(
    db_con: duckdb.DuckDBPyConnection,
) -> None:
    oura_daily = {
        "oura_rest_mode_period": [{"start_day": "2026-07-01", "end_day": "2026-07-02"}],
        "oura_enhanced_tag": [
            {
                "start_day": "2026-07-01",
                "end_day": "2026-07-02",
                "custom_name": "travel",
                "comment": "Trip",
            },
            {
                "start_day": "2026-07-01",
                "end_day": "2026-07-01",
                "custom_name": "caffeine",
                "comment": "Espresso",
            },
        ],
    }
    load_daily_biometrics(db_con, oura_daily)
    got = db_con.execute(
        "SELECT date, rest_mode, tags, tag_comments FROM daily_biometrics ORDER BY date"
    ).fetchall()
    assert got == [
        (dt.date(2026, 7, 1), True, ["caffeine", "travel"], "Trip | Espresso"),
        (dt.date(2026, 7, 2), True, ["travel"], "Trip"),
    ]
