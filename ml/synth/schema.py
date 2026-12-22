"""Canonical Stage 1 DuckDB schema DDL and shared normalization constants (RFC 001)."""

from __future__ import annotations

INCHES_TO_CM = 2.54
LB_TO_KG = 0.45359237

TRAIN_SEED_RANGE = range(0, 1000)
EVAL_SEED_RANGE = range(1000, 2000)

BODY_METRIC_CANONICAL: dict[str, str] = {
    "neck": "Neck",
    "shoulder": "Shoulder",
    "chest": "Chest",
    "left bicep": "Left Bicep",
    "right bicep": "Right Bicep",
    "waist": "Waist",
    "hip": "Hip",
    "left quad": "Left Quad",
    "left calf": "Left Calf",
    "right quad": "Right Quad",
    "right calf": "Right Calf",
}

OURA_ACTIVITY_TO_MODALITY: dict[str, str] = {
    "running": "running",
    "run": "running",
    "jogging": "running",
    "cycling": "cycling",
    "biking": "cycling",
    "indoor_cycling": "cycling",
    "jump_rope": "jump_rope",
    "jumping_rope": "jump_rope",
}

VALID_SLEEP_TYPES: frozenset[str] = frozenset({"long_sleep", "sleep", "rest", "late_nap"})
VALID_INTENSITIES: frozenset[str] = frozenset({"easy", "moderate", "hard"})
VALID_STRESS_SUMMARIES: frozenset[str] = frozenset({"restored", "normal", "stressful"})
VALID_RESILIENCE_LEVELS: frozenset[str] = frozenset(
    {"limited", "adequate", "solid", "strong", "exceptional"}
)

SCHEMA_DDL = """-- Canonical Stage 1 ENUM types (case-sensitive validation + semantic ordering)
CREATE TYPE body_metric_enum AS ENUM (
    'Neck', 'Shoulder', 'Chest',
    'Left Bicep', 'Right Bicep',
    'Waist', 'Hip',
    'Left Quad', 'Left Calf',
    'Right Quad', 'Right Calf'
);

CREATE TYPE wellbeing_level_enum AS ENUM (
    'None',
    'Only had it once or twice',
    'Missed it once or twice',
    'Always'
);

CREATE TYPE meal_type_enum AS ENUM (
    'breakfast', 'lunch', 'snack', 'dinner', 'overall'
);

CREATE TYPE nutrition_rating_enum AS ENUM (
    'Limited', 'Fair', 'Good', 'Nutritious'
);

CREATE TYPE cardio_modality_enum AS ENUM (
    'running', 'jump_rope', 'cycling'
);

CREATE TYPE workout_intensity_enum AS ENUM (
    'easy', 'moderate', 'hard'
);

CREATE TYPE sleep_type_enum AS ENUM (
    'long_sleep', 'sleep', 'rest', 'late_nap'
);

CREATE TYPE resilience_level_enum AS ENUM (
    'limited', 'adequate', 'solid', 'strong', 'exceptional'
);

CREATE TYPE stress_summary_enum AS ENUM (
    'restored', 'normal', 'stressful'
);

-- Canonical Stage 1 Tables (11 tables, 100% metric storage units)
CREATE TABLE habits_daily (
    date DATE NOT NULL,
    category TEXT NOT NULL,
    habit TEXT NOT NULL,
    weekly_goal INT,
    weekly_target INT,
    tracking_start_date DATE,
    tracking_end_date DATE, -- NULL while habit is actively tracked
    completed BOOLEAN -- NULL when date < tracking_start_date OR date > tracking_end_date
);

CREATE TABLE body_composition (
    date DATE NOT NULL,
    source TEXT NOT NULL, -- e.g. 'DEXA-Lab' vs 'SmartScale-BIA' (never mix silently)
    total_mass_kg DOUBLE CHECK (total_mass_kg > 0),
    lean_mass_kg DOUBLE CHECK (lean_mass_kg > 0),
    fat_mass_kg DOUBLE CHECK (fat_mass_kg >= 0),
    bone_mineral_kg DOUBLE CHECK (bone_mineral_kg >= 0),
    rmr_kcal INT CHECK (rmr_kcal > 0),
    comments TEXT
);

CREATE TABLE body_measurements (
    date DATE NOT NULL,
    metric body_metric_enum NOT NULL,
    value_cm DOUBLE NOT NULL CHECK (value_cm > 0)
);

CREATE TABLE mental_wellbeing (
    date DATE NOT NULL,
    emotion_reg wellbeing_level_enum,
    food_noise wellbeing_level_enum,
    focus wellbeing_level_enum,
    endurance wellbeing_level_enum,
    general_mood TEXT
);

CREATE TABLE lung_exhalation (
    date DATE NOT NULL,
    peak_flow_lpm DOUBLE NOT NULL CHECK (peak_flow_lpm > 0)
);

CREATE TABLE cardio_sessions (
    date DATE NOT NULL,
    modality cardio_modality_enum NOT NULL,
    expected_distance_km DOUBLE,
    distance_km DOUBLE,
    expected_count INT,
    count INT,
    duration_sec INT,
    pace_sec DOUBLE, -- sec per km (running/cycling) or sec per 100 (jump_rope)
    rpe INT CHECK (rpe BETWEEN 1 AND 10),
    route TEXT,
    oura_active_kcal DOUBLE CHECK (oura_active_kcal >= 0),
    oura_intensity workout_intensity_enum,
    oura_avg_hr_bpm DOUBLE CHECK (oura_avg_hr_bpm > 0),
    oura_max_hr_bpm INT CHECK (oura_max_hr_bpm > 0)
);

CREATE TABLE strength_sets (
    date DATE, -- NULL if skipped = TRUE
    routine TEXT NOT NULL, -- e.g. 'upper_body' | 'lower_body' | 'full_body'
    week_num INT NOT NULL,
    skipped BOOLEAN NOT NULL,
    max_rpe_gauge_week BOOLEAN,
    exercise TEXT NOT NULL,
    set_num INT NOT NULL,
    weight_kg DOUBLE,
    reps INT,
    volume_kg DOUBLE,
    rpe DOUBLE,
    expected_max_rpe_volume_kg DOUBLE,
    session_comments TEXT
);

CREATE TABLE supplements (
    date DATE NOT NULL,
    item TEXT NOT NULL,
    dose_mg DOUBLE NOT NULL CHECK (dose_mg >= 0),
    other_changes TEXT
);

CREATE TABLE meals (
    date DATE NOT NULL,
    meal_type meal_type_enum NOT NULL,
    meal_time TIME, -- NULL for 'overall' daily summary
    expected_nutrition nutrition_rating_enum NOT NULL
);

CREATE TABLE sleep_periods (
    date DATE NOT NULL, -- Oura 'day'
    bedtime_start TIMESTAMP,
    bedtime_end TIMESTAMP,
    sleep_type sleep_type_enum NOT NULL, -- filter 'long_sleep' for primary overnight averages
    total_sleep_sec INT CHECK (total_sleep_sec >= 0),
    deep_sleep_sec INT CHECK (deep_sleep_sec >= 0),
    rem_sleep_sec INT CHECK (rem_sleep_sec >= 0),
    light_sleep_sec INT CHECK (light_sleep_sec >= 0),
    awake_sec INT CHECK (awake_sec >= 0),
    latency_sec INT CHECK (latency_sec >= 0),
    efficiency_pct INT CHECK (efficiency_pct BETWEEN 0 AND 100),
    avg_hrv_ms DOUBLE CHECK (avg_hrv_ms >= 0),
    lowest_hr_bpm INT CHECK (lowest_hr_bpm > 0),
    avg_hr_bpm DOUBLE CHECK (avg_hr_bpm > 0),
    avg_breath_rpm DOUBLE CHECK (avg_breath_rpm > 0),
    restless_periods INT CHECK (restless_periods >= 0)
);

CREATE TABLE daily_biometrics (
    date DATE PRIMARY KEY,
    sleep_score INT CHECK (sleep_score BETWEEN 0 AND 100),
    readiness_score INT CHECK (readiness_score BETWEEN 0 AND 100),
    activity_score INT CHECK (activity_score BETWEEN 0 AND 100),
    temp_deviation_c DOUBLE,
    temp_trend_deviation_c DOUBLE,
    resilience_level resilience_level_enum,
    rest_mode BOOLEAN,
    stress_high_sec INT CHECK (stress_high_sec >= 0),
    recovery_high_sec INT CHECK (recovery_high_sec >= 0),
    stress_summary stress_summary_enum,
    steps INT CHECK (steps >= 0),
    active_kcal INT CHECK (active_kcal >= 0),
    total_kcal INT CHECK (total_kcal >= 0),
    equiv_walking_km DOUBLE CHECK (equiv_walking_km >= 0),
    high_activity_sec INT CHECK (high_activity_sec >= 0),
    medium_activity_sec INT CHECK (medium_activity_sec >= 0),
    low_activity_sec INT CHECK (low_activity_sec >= 0),
    sedentary_sec INT CHECK (sedentary_sec >= 0),
    spo2_avg_pct DOUBLE CHECK (spo2_avg_pct BETWEEN 0 AND 100),
    breathing_disturbance_index DOUBLE CHECK (breathing_disturbance_index >= 0),
    vo2_max DOUBLE CHECK (vo2_max > 0),
    vascular_age_years INT CHECK (vascular_age_years > 0),
    tags TEXT[], -- folded from Oura enhanced_tag (query via list_contains(tags, 'tag'))
    tag_comments TEXT
);
"""
