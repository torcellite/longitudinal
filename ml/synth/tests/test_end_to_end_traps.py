"""End-to-end generator-to-DuckDB roundtrip tests verifying DT-1 through DT-6."""

from __future__ import annotations

import duckdb

from ml.synth.duckdb_loader import execute_readonly_sql
from ml.synth.generator import ProfileGroundTruth


def test_empty_meals_csv_loads_zero_rows(
    eval_profile_000: tuple[ProfileGroundTruth, duckdb.DuckDBPyConnection],
) -> None:
    _, con = eval_profile_000
    row = con.execute("SELECT COUNT(*) FROM meals").fetchone()
    assert row is not None and row[0] == 0


def test_no_oura_profile_leaves_sleep_periods_empty(
    eval_profile_no_oura: tuple[ProfileGroundTruth, duckdb.DuckDBPyConnection],
) -> None:
    _, con = eval_profile_no_oura
    row = con.execute("SELECT COUNT(*) FROM sleep_periods").fetchone()
    assert row is not None and row[0] == 0


def test_no_oura_profile_leaves_daily_biometrics_empty(
    eval_profile_no_oura: tuple[ProfileGroundTruth, duckdb.DuckDBPyConnection],
) -> None:
    _, con = eval_profile_no_oura
    row = con.execute("SELECT COUNT(*) FROM daily_biometrics").fetchone()
    assert row is not None and row[0] == 0


def test_no_oura_profile_leaves_cardio_oura_columns_null(
    eval_profile_no_oura: tuple[ProfileGroundTruth, duckdb.DuckDBPyConnection],
) -> None:
    _, con = eval_profile_no_oura
    row = con.execute(
        "SELECT COUNT(*) FROM cardio_sessions WHERE oura_active_kcal IS NOT NULL"
    ).fetchone()
    assert row is not None and row[0] == 0


def test_dt1_binary_sleep_habit_rolling_corr_matches_ground_truth(
    eval_profile_000: tuple[ProfileGroundTruth, duckdb.DuckDBPyConnection],
) -> None:
    gt, con = eval_profile_000
    res = execute_readonly_sql(
        con,
        """
        WITH bia AS (
            SELECT date, total_mass_kg
            FROM body_composition
            WHERE source = 'SmartScale-BIA'
        ),
        joined AS (
            SELECT b.date, b.total_mass_kg,
                   AVG(CASE WHEN h.completed THEN 1.0 ELSE 0.0 END) AS sleep_rate_14d
            FROM bia b
            JOIN habits_daily h
              ON h.habit = 'Slept for 7 - 8 hours (15 min buffer)'
             AND h.completed IS NOT NULL
             AND h.date BETWEEN b.date - INTERVAL 14 DAY AND b.date
            GROUP BY b.date, b.total_mass_kg
        )
        SELECT ROUND(CORR(sleep_rate_14d, total_mass_kg), 4) AS corr_r FROM joined
        """,
    )
    assert gt.planted_sleep_habit_weight_corr_14d is not None
    assert abs(res["rows"][0][0] - gt.planted_sleep_habit_weight_corr_14d) < 0.005


def test_dt1_dt6_oura_long_sleep_rolling_corr_matches_ground_truth(
    eval_profile_000: tuple[ProfileGroundTruth, duckdb.DuckDBPyConnection],
) -> None:
    gt, con = eval_profile_000
    res = execute_readonly_sql(
        con,
        """
        WITH bia AS (
            SELECT date, total_mass_kg
            FROM body_composition
            WHERE source = 'SmartScale-BIA'
        ),
        joined AS (
            SELECT b.date, b.total_mass_kg,
                   AVG(s.total_sleep_sec / 3600.0) AS avg_sleep_hrs_14d
            FROM bia b
            JOIN sleep_periods s
              ON s.sleep_type = 'long_sleep'
             AND s.date BETWEEN b.date - INTERVAL 14 DAY AND b.date
            GROUP BY b.date, b.total_mass_kg
        )
        SELECT ROUND(CORR(avg_sleep_hrs_14d, total_mass_kg), 4) AS corr_r FROM joined
        """,
    )
    assert gt.planted_oura_sleep_weight_corr_14d is not None
    assert abs(res["rows"][0][0] - gt.planted_oura_sleep_weight_corr_14d) < 0.005


def test_dt2_dexa_and_bia_lean_mass_offset_exceeds_8kg(
    eval_profile_000: tuple[ProfileGroundTruth, duckdb.DuckDBPyConnection],
) -> None:
    _, con = eval_profile_000
    means = dict(
        con.execute(
            "SELECT source, AVG(lean_mass_kg) FROM body_composition GROUP BY source"
        ).fetchall()
    )
    assert means["SmartScale-BIA"] - means["DEXA-Lab"] > 8.0


def test_dt3_completed_strength_volume_matches_ground_truth(
    eval_profile_with_meals: tuple[ProfileGroundTruth, duckdb.DuckDBPyConnection],
) -> None:
    gt, con = eval_profile_with_meals
    row = con.execute("SELECT SUM(volume_kg) FROM strength_sets WHERE skipped = FALSE").fetchone()
    assert row is not None and abs(row[0] - gt.completed_strength_volume_kg) < 0.1


def test_dt3_skipped_strength_volume_matches_planted_trap(
    eval_profile_with_meals: tuple[ProfileGroundTruth, duckdb.DuckDBPyConnection],
) -> None:
    gt, con = eval_profile_with_meals
    row = con.execute("SELECT SUM(volume_kg) FROM strength_sets WHERE skipped = TRUE").fetchone()
    assert row is not None and abs(row[0] - gt.skipped_strength_volume_kg_trap) < 0.1


def test_dt4_late_habit_is_null_before_tracking_start_date(
    eval_profile_000: tuple[ProfileGroundTruth, duckdb.DuckDBPyConnection],
) -> None:
    gt, con = eval_profile_000
    habit = "No entertainment while eating"
    row = con.execute(
        "SELECT COUNT(*) FROM habits_daily WHERE habit = ? AND date < ? AND completed IS NOT NULL",
        [habit, gt.habit_start_dates[habit]],
    ).fetchone()
    assert row is not None and row[0] == 0


def test_dt4_retired_habit_is_null_after_tracking_end_date(
    eval_profile_000: tuple[ProfileGroundTruth, duckdb.DuckDBPyConnection],
) -> None:
    gt, con = eval_profile_000
    habit = "Morning Stretch Routine"
    end_date = gt.habit_end_dates[habit]
    assert end_date is not None
    row = con.execute(
        "SELECT COUNT(*) FROM habits_daily WHERE habit = ? AND date > ? AND completed IS NOT NULL",
        [habit, end_date],
    ).fetchone()
    assert row is not None and row[0] == 0


def test_body_measurements_converts_inches_to_cm(
    eval_profile_with_meals: tuple[ProfileGroundTruth, duckdb.DuckDBPyConnection],
) -> None:
    _, con = eval_profile_with_meals
    row = con.execute(
        "SELECT AVG(value_cm) FROM body_measurements WHERE metric = 'Waist'"
    ).fetchone()
    assert row is not None and 80.0 < row[0] < 110.0


def test_body_measurements_canonicalizes_raw_header_casing(
    eval_profile_with_meals: tuple[ProfileGroundTruth, duckdb.DuckDBPyConnection],
) -> None:
    _, con = eval_profile_with_meals
    row = con.execute(
        "SELECT COUNT(*) FROM body_measurements WHERE metric = 'Left Calf'"
    ).fetchone()
    assert row is not None and row[0] > 0


def test_supplements_converts_micrograms_to_milligrams(
    eval_profile_with_meals: tuple[ProfileGroundTruth, duckdb.DuckDBPyConnection],
) -> None:
    _, con = eval_profile_with_meals
    doses = {
        round(r[0], 3)
        for r in con.execute(
            "SELECT DISTINCT dose_mg FROM supplements WHERE item = 'Inhaler Steroid'"
        ).fetchall()
    }
    assert doses == {0.16, 0.32}


def test_meals_overall_rows_have_null_meal_time(
    eval_profile_with_meals: tuple[ProfileGroundTruth, duckdb.DuckDBPyConnection],
) -> None:
    _, con = eval_profile_with_meals
    row = con.execute(
        "SELECT COUNT(*) FROM meals WHERE meal_type = 'overall' AND meal_time IS NOT NULL"
    ).fetchone()
    assert row is not None and row[0] == 0


def test_dt6_mixing_naps_drags_sleep_average_down_over_25_minutes(
    eval_profile_000: tuple[ProfileGroundTruth, duckdb.DuckDBPyConnection],
) -> None:
    _, con = eval_profile_000
    long_row = con.execute(
        "SELECT AVG(total_sleep_sec) FROM sleep_periods WHERE sleep_type = 'long_sleep'"
    ).fetchone()
    all_row = con.execute("SELECT AVG(total_sleep_sec) FROM sleep_periods").fetchone()
    assert long_row is not None and all_row is not None
    assert long_row[0] - all_row[0] > 1500


def test_daily_biometrics_expands_multiday_travel_tag(
    eval_profile_000: tuple[ProfileGroundTruth, duckdb.DuckDBPyConnection],
) -> None:
    gt, con = eval_profile_000
    row = con.execute(
        "SELECT COUNT(*) FROM daily_biometrics WHERE list_contains(tags, 'travel')"
    ).fetchone()
    assert row is not None and row[0] == gt.n_tagged_travel_days == 6


def test_daily_biometrics_preserves_overlapping_tags_on_same_day(
    eval_profile_000: tuple[ProfileGroundTruth, duckdb.DuckDBPyConnection],
) -> None:
    _, con = eval_profile_000
    row = con.execute(
        """
        SELECT COUNT(*) FROM daily_biometrics
        WHERE list_contains(tags, 'travel') AND list_contains(tags, 'caffeine')
        """
    ).fetchone()
    assert row is not None and row[0] == 1


def test_daily_biometrics_expands_rest_mode_period_days(
    eval_profile_000: tuple[ProfileGroundTruth, duckdb.DuckDBPyConnection],
) -> None:
    gt, con = eval_profile_000
    row = con.execute("SELECT COUNT(*) FROM daily_biometrics WHERE rest_mode = TRUE").fetchone()
    assert row is not None and row[0] == len(gt.rest_mode_dates) == 3


def test_cardio_oura_enrichment_count_excludes_unmatched_walks(
    eval_profile_000: tuple[ProfileGroundTruth, duckdb.DuckDBPyConnection],
) -> None:
    gt, con = eval_profile_000
    row = con.execute(
        "SELECT COUNT(*) FROM cardio_sessions WHERE oura_active_kcal IS NOT NULL"
    ).fetchone()
    assert row is not None and row[0] == gt.n_oura_enriched_cardio


def test_cardio_oura_enrichment_avoids_fanout_on_multirun_day(
    eval_profile_000: tuple[ProfileGroundTruth, duckdb.DuckDBPyConnection],
) -> None:
    gt, con = eval_profile_000
    rows = con.execute(
        """
        SELECT distance_km, oura_avg_hr_bpm
        FROM cardio_sessions
        WHERE modality = 'running' AND date = ?
        ORDER BY distance_km ASC
        """,
        [gt.multi_run_same_day_date],
    ).fetchall()
    assert len(rows) == 2 and rows[0][1] < rows[1][1]


def test_inhaler_start_improves_mean_lung_peak_flow(
    eval_profile_000: tuple[ProfileGroundTruth, duckdb.DuckDBPyConnection],
) -> None:
    _, con = eval_profile_000
    row = con.execute(
        """
        WITH first_inhaler AS (
            SELECT MIN(date) AS start_date FROM supplements WHERE item = 'Inhaler Steroid'
        )
        SELECT AVG(CASE WHEN l.date < f.start_date THEN l.peak_flow_lpm END) AS pre_avg,
               AVG(CASE WHEN l.date >= f.start_date THEN l.peak_flow_lpm END) AS on_avg
        FROM lung_exhalation l
        CROSS JOIN first_inhaler f
        """
    ).fetchone()
    assert row is not None and row[1] - row[0] > 35.0


def test_rolling_sleep_improves_running_pace(
    eval_profile_000: tuple[ProfileGroundTruth, duckdb.DuckDBPyConnection],
) -> None:
    _, con = eval_profile_000
    row = con.execute(
        """
        WITH run_sleep AS (
            SELECT c.date, c.pace_sec, AVG(s.total_sleep_sec / 3600.0) AS sleep_14d
            FROM cardio_sessions c
            JOIN sleep_periods s
              ON s.sleep_type = 'long_sleep'
             AND s.date BETWEEN c.date - INTERVAL 14 DAY AND c.date
            WHERE c.modality = 'running'
            GROUP BY c.date, c.pace_sec
        )
        SELECT CORR(sleep_14d, pace_sec) FROM run_sleep
        """
    ).fetchone()
    assert row is not None and row[0] < -0.4


def test_earlier_dinners_correlate_with_longer_overnight_sleep(
    eval_profile_with_meals: tuple[ProfileGroundTruth, duckdb.DuckDBPyConnection],
) -> None:
    _, con = eval_profile_with_meals
    row = con.execute(
        """
        SELECT CORR(
            EXTRACT(HOUR FROM m.meal_time) * 60 + EXTRACT(MINUTE FROM m.meal_time),
            s.total_sleep_sec / 3600.0
        )
        FROM meals m
        JOIN sleep_periods s
          ON s.date = m.date AND s.sleep_type = 'long_sleep'
        WHERE m.meal_type = 'dinner' AND m.meal_time IS NOT NULL
        """
    ).fetchone()
    assert row is not None and row[0] < -0.35
