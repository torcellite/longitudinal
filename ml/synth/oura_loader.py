"""Oura Ring v2 bulk CSV loaders and 1-to-1 load-time cardio enrichment."""

from __future__ import annotations

import datetime as dt
from typing import Any

import duckdb

from .parsers import parse_date, parse_ts, to_float, to_int
from .schema import (
    OURA_ACTIVITY_TO_MODALITY,
    VALID_INTENSITIES,
    VALID_RESILIENCE_LEVELS,
    VALID_SLEEP_TYPES,
    VALID_STRESS_SUMMARIES,
)


def load_oura_sleep(con: duckdb.DuckDBPyConnection, dicts: list[dict[str, str]]) -> None:
    """Load session-grain Oura sleep periods (overnight + naps) into ``sleep_periods``."""
    batch: list[tuple[Any, ...]] = []
    for row in dicts:
        day = parse_date(row.get("day"))
        stype = row.get("type", "").lower()
        if day is None or stype not in VALID_SLEEP_TYPES:
            continue
        batch.append(
            (
                day,
                parse_ts(row.get("bedtime_start")),
                parse_ts(row.get("bedtime_end")),
                stype,
                to_int(row.get("total_sleep_duration")),
                to_int(row.get("deep_sleep_duration")),
                to_int(row.get("rem_sleep_duration")),
                to_int(row.get("light_sleep_duration")),
                to_int(row.get("awake_time")),
                to_int(row.get("latency")),
                to_int(row.get("efficiency")),
                to_float(row.get("average_hrv")),
                to_int(row.get("lowest_heart_rate")),
                to_float(row.get("average_heart_rate")),
                to_float(row.get("average_breath")),
                to_int(row.get("restless_periods")),
            )
        )
    if batch:
        con.executemany(
            "INSERT INTO sleep_periods VALUES (" + ", ".join(["?"] * 16) + ")",
            batch,
        )


def parse_oura_heartrate(dicts: list[dict[str, str]]) -> list[tuple[dt.datetime, int]]:
    """Parse transient 5-minute Oura heartrate rows for load-time workout enrichment."""
    samples: list[tuple[dt.datetime, int]] = []
    for row in dicts:
        ts = parse_ts(row.get("timestamp"))
        bpm = to_int(row.get("bpm"))
        if ts is not None and bpm is not None and bpm > 0:
            samples.append((ts, bpm))
    return samples


def _parse_oura_workout(
    row: dict[str, str],
    hr_samples: list[tuple[dt.datetime, int]],
) -> dict[str, Any] | None:
    mod = OURA_ACTIVITY_TO_MODALITY.get(row.get("activity", "").lower())
    day = parse_date(row.get("day"))
    if mod is None or day is None:
        return None
    st = parse_ts(row.get("startdatetime") or row.get("start_datetime"))
    en = parse_ts(row.get("enddatetime") or row.get("end_datetime"))
    dur_s = int((en - st).total_seconds()) if (st and en and en >= st) else None
    dist_m = to_float(row.get("distance"))
    inten_raw = row.get("intensity", "").lower() or None
    inten = inten_raw if inten_raw in VALID_INTENSITIES else None

    avg_hr, max_hr = None, None
    if st and en and hr_samples:
        bpms = [bpm for ts, bpm in hr_samples if st <= ts <= en]
        if bpms:
            avg_hr = round(sum(bpms) / len(bpms), 1)
            max_hr = max(bpms)

    return {
        "date": day,
        "modality": mod,
        "duration_sec": dur_s,
        "distance_km": (dist_m / 1000.0) if dist_m is not None else None,
        "kcal": to_float(row.get("calories")),
        "intensity": inten,
        "avg_hr": avg_hr,
        "max_hr": max_hr,
    }


def _match_day_modality(
    cardio_records: list[dict[str, Any]],
    c_idxs: list[int],
    parsed_wk: list[dict[str, Any]],
    w_idxs: list[int],
) -> None:
    pairs: list[tuple[float, int, int]] = []
    for ci in c_idxs:
        crec = cardio_records[ci]
        for wi in w_idxs:
            wk = parsed_wk[wi]
            score = 0.0
            if crec["duration_sec"] is not None and wk["duration_sec"] is not None:
                score += abs(crec["duration_sec"] - wk["duration_sec"]) / 60.0
            if crec["distance_km"] is not None and wk["distance_km"] is not None:
                score += abs(crec["distance_km"] - wk["distance_km"]) * 5.0
            pairs.append((score, ci, wi))

    pairs.sort(key=lambda t: (t[0], t[1], t[2]))
    used_c: set[int] = set()
    used_w: set[int] = set()
    for _, ci, wi in pairs:
        if ci in used_c or wi in used_w:
            continue
        used_c.add(ci)
        used_w.add(wi)
        wk = parsed_wk[wi]
        cardio_records[ci]["oura_active_kcal"] = wk["kcal"]
        cardio_records[ci]["oura_intensity"] = wk["intensity"]
        cardio_records[ci]["oura_avg_hr_bpm"] = wk["avg_hr"]
        cardio_records[ci]["oura_max_hr_bpm"] = wk["max_hr"]


def enrich_cardio_with_oura(
    cardio_records: list[dict[str, Any]],
    oura_workouts: list[dict[str, str]],
    oura_hr_samples: list[tuple[dt.datetime, int]],
) -> None:
    """Enrich staged cardio sessions 1-to-1 with Oura workout & HR summaries at load time.

    Args:
        cardio_records: Mutable list of staged personal cardio session dicts.
        oura_workouts: Parsed ``oura_workout.csv`` row dictionaries.
        oura_hr_samples: Optional transient ``(timestamp, bpm)`` tuples from ``oura_heartrate.csv``.
    """
    if not cardio_records or not oura_workouts:
        return

    parsed_wk = [
        wk for row in oura_workouts if (wk := _parse_oura_workout(row, oura_hr_samples)) is not None
    ]
    by_key_cardio: dict[tuple[dt.date, str], list[int]] = {}
    for idx, rec in enumerate(cardio_records):
        by_key_cardio.setdefault((rec["date"], rec["modality"]), []).append(idx)

    by_key_wk: dict[tuple[dt.date, str], list[int]] = {}
    for widx, wk in enumerate(parsed_wk):
        by_key_wk.setdefault((wk["date"], wk["modality"]), []).append(widx)

    for key, c_idxs in by_key_cardio.items():
        w_idxs = by_key_wk.get(key)
        if w_idxs:
            _match_day_modality(cardio_records, c_idxs, parsed_wk, w_idxs)


def _slot(by_day: dict[dt.date, dict[str, Any]], day: dt.date) -> dict[str, Any]:
    return by_day.setdefault(day, {"tags_set": [], "comments_list": []})


def _merge_scores_and_readiness(
    by_day: dict[dt.date, dict[str, Any]],
    oura_daily: dict[str, list[dict[str, str]]],
) -> None:
    for row in oura_daily.get("oura_daily_sleep", []):
        if (day := parse_date(row.get("day"))) is not None:
            _slot(by_day, day)["sleep_score"] = to_int(row.get("score"))
    for row in oura_daily.get("oura_daily_readiness", []):
        if (day := parse_date(row.get("day"))) is not None:
            entry = _slot(by_day, day)
            entry["readiness_score"] = to_int(row.get("score"))
            entry["temp_deviation_c"] = to_float(row.get("temperature_deviation"))
            entry["temp_trend_deviation_c"] = to_float(row.get("temperature_trend_deviation"))


def _merge_activity(
    by_day: dict[dt.date, dict[str, Any]],
    rows: list[dict[str, str]],
) -> None:
    for row in rows:
        day = parse_date(row.get("day"))
        if day is None:
            continue
        entry = _slot(by_day, day)
        entry["activity_score"] = to_int(row.get("score"))
        entry["steps"] = to_int(row.get("steps"))
        entry["active_kcal"] = to_int(row.get("active_calories"))
        entry["total_kcal"] = to_int(row.get("total_calories"))
        eq_m = to_float(row.get("equivalent_walking_distance"))
        entry["equiv_walking_km"] = round(eq_m / 1000.0, 3) if eq_m is not None else None
        entry["high_activity_sec"] = to_int(row.get("high_activity_time"))
        entry["medium_activity_sec"] = to_int(row.get("medium_activity_time"))
        entry["low_activity_sec"] = to_int(row.get("low_activity_time"))
        entry["sedentary_sec"] = to_int(row.get("sedentary_time"))


def _merge_stress_resilience_cardio(
    by_day: dict[dt.date, dict[str, Any]],
    oura_daily: dict[str, list[dict[str, str]]],
) -> None:
    for row in oura_daily.get("oura_daily_stress", []):
        if (day := parse_date(row.get("day"))) is not None:
            entry = _slot(by_day, day)
            entry["stress_high_sec"] = to_int(row.get("stress_high"))
            entry["recovery_high_sec"] = to_int(row.get("recovery_high"))
            summ = row.get("day_summary", "").lower() or None
            entry["stress_summary"] = summ if summ in VALID_STRESS_SUMMARIES else None
    for row in oura_daily.get("oura_daily_resilience", []):
        if (day := parse_date(row.get("day"))) is not None:
            lvl = row.get("level", "").lower() or None
            _slot(by_day, day)["resilience_level"] = lvl if lvl in VALID_RESILIENCE_LEVELS else None
    for row in oura_daily.get("oura_daily_spo2", []):
        if (day := parse_date(row.get("day"))) is not None:
            entry = _slot(by_day, day)
            entry["spo2_avg_pct"] = to_float(
                row.get("spo2_percentage_average") or row.get("spo2_average")
            )
            entry["breathing_disturbance_index"] = to_float(row.get("breathing_disturbance_index"))
    for row in oura_daily.get("oura_daily_cardiovascular_age", []):
        if (day := parse_date(row.get("day"))) is not None:
            _slot(by_day, day)["vascular_age_years"] = to_int(row.get("vascular_age"))
    for row in oura_daily.get("oura_vo2_max", []):
        if (day := parse_date(row.get("day"))) is not None:
            _slot(by_day, day)["vo2_max"] = to_float(row.get("vo2_max"))


def _expand_date_span(start: dt.date | None, end: dt.date | None) -> list[dt.date]:
    effective_end = end or start
    if start is None or effective_end is None or effective_end < start:
        return []
    n_days = (effective_end - start).days + 1
    return [start + dt.timedelta(days=offset) for offset in range(n_days)]


def _merge_rest_and_tags(
    by_day: dict[dt.date, dict[str, Any]],
    oura_daily: dict[str, list[dict[str, str]]],
) -> set[dt.date]:
    rest_days: set[dt.date] = set()
    for row in oura_daily.get("oura_rest_mode_period", []):
        for day in _expand_date_span(
            parse_date(row.get("start_day")), parse_date(row.get("end_day"))
        ):
            rest_days.add(day)
            _slot(by_day, day)["rest_mode"] = True

    for row in oura_daily.get("oura_enhanced_tag", []):
        tag = (row.get("custom_name") or row.get("tag_type_code") or "").strip().lower()
        comment = row.get("comment", "").strip()
        if not tag:
            continue
        for day in _expand_date_span(
            parse_date(row.get("start_day")), parse_date(row.get("end_day"))
        ):
            entry = _slot(by_day, day)
            if tag not in entry["tags_set"]:
                entry["tags_set"].append(tag)
            if comment and comment not in entry["comments_list"]:
                entry["comments_list"].append(comment)
    return rest_days


def load_daily_biometrics(
    con: duckdb.DuckDBPyConnection,
    oura_daily: dict[str, list[dict[str, str]]],
) -> None:
    """Outer-join daily Oura v2 CSV exports and folded tags into ``daily_biometrics``."""
    by_day: dict[dt.date, dict[str, Any]] = {}
    _merge_scores_and_readiness(by_day, oura_daily)
    _merge_activity(by_day, oura_daily.get("oura_daily_activity", []))
    _merge_stress_resilience_cardio(by_day, oura_daily)
    rest_days = _merge_rest_and_tags(by_day, oura_daily)

    batch = [
        (
            day,
            entry.get("sleep_score"),
            entry.get("readiness_score"),
            entry.get("activity_score"),
            entry.get("temp_deviation_c"),
            entry.get("temp_trend_deviation_c"),
            entry.get("resilience_level"),
            day in rest_days,
            entry.get("stress_high_sec"),
            entry.get("recovery_high_sec"),
            entry.get("stress_summary"),
            entry.get("steps"),
            entry.get("active_kcal"),
            entry.get("total_kcal"),
            entry.get("equiv_walking_km"),
            entry.get("high_activity_sec"),
            entry.get("medium_activity_sec"),
            entry.get("low_activity_sec"),
            entry.get("sedentary_sec"),
            entry.get("spo2_avg_pct"),
            entry.get("breathing_disturbance_index"),
            entry.get("vo2_max"),
            entry.get("vascular_age_years"),
            sorted(entry["tags_set"]),
            " | ".join(entry["comments_list"]) if entry["comments_list"] else None,
        )
        for day, entry in sorted(by_day.items())
    ]
    if batch:
        con.executemany(
            "INSERT INTO daily_biometrics VALUES (" + ", ".join(["?"] * 25) + ")",
            batch,
        )
