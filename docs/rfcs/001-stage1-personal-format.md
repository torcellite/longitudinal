# RFC 001: Stage 1 Personal Logging Format Specification & Tool-Call Contract

- **Status:** Proposed (Updated with Oura v2 CSV integration; ready for Human Gate 1 sign-off)
- **Milestone:** `M1: Stage 1 — Personal Logging Format`
- **Related Issue:** `#5`
- **Date:** 2026-12-21
- **Blocks:** Track A (`#6`), Track B (`#7`), Track C (`#8`), Track D (`#9`), Track E (`#10`)

---

## 1. Objective

Freeze the Stage 1 interfaces so parallel engineering tracks—synthetic data generation (`ml/synth/`), held-out golden evals (`evals/stage1/`), headless baseline/eval runner (`ml/eval/`), fine-tuning (`ml/train/`), and later the offline browser harness (`apps/web/`)—develop independently against one unambiguous contract:

1. **Multi-CSV Input Contract** covering personal spreadsheet exports **and** direct Oura v2 bulk CSV exports (100% offline, 100% synthetic examples).
2. **Normalized 11-Table Metric DuckDB Schema** with 9 native `ENUM` types & `CHECK` validation rules (strictly metric units at storage level; display unit conversion lives in the UI).
3. **Six Domain-Trap Invariants (`DT-1`–`DT-6`)** that distinguish trustworthy longitudinal analytics from naive SQL failures.
4. **Frozen Tool-Call JSON Contract (`run_sql`)** and read-only execution envelope.
5. **Frozen Eval Case JSONL Schema** for reproducible verification and Critic Audit Pack generation.

---

## 2. Stage 1 Multi-CSV Input Contract

Users upload one or more CSV exports (offline, via browser File API in Track E or from disk in native Python Track A/C). File roles are detected deterministically from normalized CSV headers (or filename hints when headers are empty). Derived summary/rollup tabs (e.g., `habit_trends*.csv`) and Oura internal metadata columns (`ParticipantID`, `ParticipantIdentifier`, `WorkoutKey`, `InsertedDate`) are ignored automatically. All numeric measurements are converted to **metric units at ingestion**; UI display preferences convert units on output.

### 2.1 Personal Tracker CSVs

| Logical Source | Representative File Pattern | Observed Structural Quirks Handled by Normalizer |
| :--- | :--- | :--- |
| **Habit Tracker** | `habit_tracker.csv` | Wide transposed matrix: metadata columns (`Category`, `Activity`, `Weekly Goal`, `Weekly Acceptable Target`, `Tracking Start Date`, optional `Tracking End Date`, `Tracking Start Col`, `Tracker Template`) followed by `N` daily `YYYY-MM-DD` columns (`TRUE`, `FALSE`, or blank). Raw `Activity` maps to `habit`. Dates **before** `Tracking Start Date` or **after** `Tracking End Date` (when set) normalize to `NULL` (untracked); blank cells inside the active tracking window normalize to `FALSE`. |
| **Body Composition** | `body_composition.csv` | Columns: `Date`, `Source`, `Total Mass (kg)`, `Lean Mass (kg)`, `Fat Mass(kg)`, `Bone Mineral Content`, `Resting Metabolic Rate`, `Comments`. Sparse longitudinal entries mixing incompatible measurement `Source`s (e.g., `DEXA-Lab` vs. `SmartScale-BIA`) plus free-text `Comments`. |
| **Body Measurements** | `body_measurements.csv` | 3-row header block: Row 0 unit note (`All measurements are in inches.`), Row 1 `Goal (...)` target row, Row 2 column names (`Date`, `Neck`, ..., `Right calf`, optional blank separator + duplicated goal-delta columns). **Goal & delta rows/columns are disregarded:** normalizer locates the true header row starting with `Date`, reads only dated `YYYY-MM-DD` rows below it, stops at the first blank separator / duplicate header, canonicalizes casing into `body_metric_enum`, and converts inches → centimeters (`× 2.54`) into `value_cm`. |
| **Mental Well-Being** | `mental_wellbeing.csv` | Columns: `Date`, `Emotion Regulation`, `Food Noise Control`, `Focus`, `Endurance`, `General Mood`. Strict case-sensitive ordered `wellbeing_level_enum` ratings (`None`, `Only had it once or twice`, `Missed it once or twice`, `Always`) plus free-text `General Mood`. |
| **Lung Exhalation** | `lung_exhalation.csv` | Columns: `Date`, `Liters / min`. Numeric peak expiratory flow readings (metric L/min). |
| **Supplements** | `supplements.csv` | One supplement/compound per column: `Date`, `<Supplement A>`, `<Supplement B>`, ..., `Other Changes`. Single-unit dosage strings (`"5 mg"`, `"320 mcg"`, `"3000 mg"`) are normalized to metric **`dose_mg`** (`mcg ÷ 1000`, `g × 1000`). |
| **Nutrition / Meals** | `nutrition.csv` (or `meals.csv`) | Columns: `Date`, `Breakfast`, `Breakfast Time`, `Lunch`, `Lunch Time`, `Snack`, `Snack Time`, `Dinner`, `Dinner Time`, optional `Overall`. Categorical `expected_nutrition` quality ratings validated against `nutrition_rating_enum` (`Limited`, `Fair`, `Good`, `Nutritious`). Header-only files cleanly create an empty `meals` table. |
| **Cardio Logs** | `running.csv`, `jump_rope.csv`, `cycling.csv` | Expected vs. actual `Distance (km)` or `Count`, `Time (hh:mm:ss)`, `Pace (mm:ss)` or `Pace per 100 (mm:ss)`, `RPE (1 - 10)`, optional `Route`. Durations and paces normalized to numeric seconds; distances stored in metric km. Enriched at load time from optional Oura workout + heartrate CSVs (see Section 2.2). |
| **Strength Routines** | `strength_*.csv` | Multi-row header & 5-row merged per-set blocks (`Weight`, `Reps`, `Volume`, `RPE`, `Expected max RPE volume`). Week headers encode status/date (`Week 10 (2026-12-16)` vs. `Week 10 (Skipped)`). Skipped columns may still contain pre-populated `Weight`/`Reps`/`Volume` while `RPE` is blank and `Expected max RPE volume` is `0`; normalizer sets `skipped = TRUE` and `date = NULL`. Weights/volumes normalized to metric `kg`. Left untouched for Oura enrichment in Stage 1. |

### 2.2 Oura Ring v2 Bulk CSV Exports (Direct Offline Upload)

Oura CSVs are optional—if omitted, `sleep_periods` and `daily_biometrics` initialize cleanly as empty tables and Oura enrichment columns on `cardio_sessions` remain `NULL`.

| Oura CSV Export | Target DuckDB Table | Load-Time Normalization & Enrichment Rules |
| :--- | :--- | :--- |
| **Sleep (`oura_sleep.csv`)** | `sleep_periods` | Maps session-level sleep periods (`long_sleep`, `sleep`, `rest`, `late_nap`), durations in seconds, efficiency (%), HRV (ms), lowest/average HR (bpm), breathing rate (br/min), and restless periods. |
| **Daily Summaries (`oura_daily_sleep.csv`, `oura_daily_readiness.csv`, `oura_daily_activity.csv`, `oura_daily_stress.csv`, `oura_daily_resilience.csv`, `oura_daily_spo2.csv`, `oura_daily_cardiovascular_age.csv`, `oura_vo2_max.csv`, `oura_rest_mode_period.csv`)** | `daily_biometrics` | Deterministically outer-joined on `date` (`day`) at load time into one 1-row-per-day table (avoiding multi-way daily joins for small local LLMs). Converts `equivalent_walking_distance` meters → `equiv_walking_km`; expands `rest_mode_period` date ranges into boolean `rest_mode`. |
| **Enhanced Tags (`oura_enhanced_tag.csv`)** | `daily_biometrics` (`tags`, `tag_comments`) | Expands multi-day intervals (`start_day..end_day`) across covered calendar dates, aggregates distinct normalized tag strings into `tags TEXT[]`, and concatenates non-empty tag comments into `tag_comments`. |
| **Workouts & Optional Heart Rate (`oura_workout.csv`, `oura_heartrate.csv`)** | Enriches `cardio_sessions` (load-time only) | **Deterministic 1-to-1 load-time enrichment:** Matches Oura workouts onto existing `cardio_sessions` rows by `(date, mapped_modality)` using greedy nearest `duration_sec` / `distance_km` tie-breaking to prevent Cartesian fan-out on multi-session days. If `oura_heartrate.csv` is also uploaded, computes `AVG(bpm)` and `MAX(bpm)` over `[start_datetime, end_datetime]` at load time and discards raw 5-minute HR samples afterward so no 100k-row time-series table is exposed to the LLM. Unmatched Oura-only workouts (e.g., walks) remain reflected in `daily_biometrics` (`steps`, `active_kcal`, `high_activity_sec`). |

*(Low-signal Oura metadata exports—`sleep_time`, `personal_info`, `ring_configuration`—are ignored.)*

---

## 3. Canonical Metric DuckDB Schema (9 ENUMs + 11 Tables)

Both the native Python loader (`ml/synth/duckdb_loader.py`) and the eventual browser `DuckDB-Wasm` loader (`apps/web/`) MUST materialize the exact same DDL so native and browser queries are byte-for-byte compatible.

### Native DuckDB Schema Validation (`ENUM` & `CHECK` Constraints)
- Both native DuckDB and `DuckDB-Wasm` natively support **`CREATE TYPE ... AS ENUM (...)`** and **`CHECK (...)`** constraints at the storage layer.
- `ENUM` membership is **strictly case-sensitive** (e.g., `'waist'` is rejected with `ConversionException` when `'Waist'` is defined).
- `ENUM`s preserve **declaration order** for `ORDER BY col` and `enum_code(col)`. *Query note:* range comparisons against string literals require an explicit enum cast (e.g., `focus >= 'Missed it once or twice'::wellbeing_level_enum`), otherwise DuckDB coerces to alphabetical `VARCHAR` comparison.

```sql
-- Canonical Stage 1 ENUM types (case-sensitive validation + semantic ordering)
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
```

---

## 4. Domain-Trap Invariants (`DT-1`–`DT-6`)

Stage 1 evaluation scores both **Execution Accuracy** and **Domain-Trap Pass Rate**. Illustrative (non-exhaustive) longitudinal traps explicitly tested in Stage 1:

| Code | Trap Name | Required Analytical Behavior | Failure Mode of Naive SQL |
| :--- | :--- | :--- | :--- |
| **`DT-1`** | **Lagged Pre-Observation Window** | Relate daily habits (`habits_daily`) or daily/nightly biometrics (`sleep_periods`, `daily_biometrics`) to sparse outcomes (`body_composition`, `body_measurements`) over rolling 7-, 14-, or 30-day windows preceding each observation date (`BETWEEN bc.date - INTERVAL 14 DAY AND bc.date`). | Exact same-day `INNER JOIN` drops behavioral/physiological lag and yields noisy single-day snapshots. |
| **`DT-2`** | **Device Source Isolation** | Filter `body_composition` to a single consistent `source` (or group/stratify by `source`) before computing deltas, trends, means, or correlations. | Mixing `DEXA-Lab` and `SmartScale-BIA` produces fabricated ~10+ kg lean/fat jumps. |
| **`DT-3`** | **Skipped Session Filtering** | Filter `WHERE skipped = FALSE` (and `date IS NOT NULL`) when computing completed strength volume, set counts, or progression. | Summing `volume_kg` across all rows counts pre-populated `(Skipped)` templates as completed work. |
| **`DT-4`** | **Untracked `NULL` vs. Missed `FALSE`** | Compute habit adherence strictly over active tracked days (`WHERE completed IS NOT NULL` / `AVG(CASE WHEN completed THEN 1.0 ELSE 0.0 END)` ignoring `NULL`s outside `[tracking_start_date, tracking_end_date]`). | Treating pre-start or post-end blanks as `0` distorts adherence for newly started or retired habits. |
| **`DT-5`** | **Small-`n` Caveats & Context Notes** | Report sample size `n`, distinguish binary/ordinal proxies from continuous quantities (e.g., boolean sleep habit vs. Oura `total_sleep_sec`, or `nutrition_rating_enum` vs. exact calories), avoid causal claims when `n < 15`, and surface relevant free-text `comments`, `general_mood`, or `tag_comments` when present. | Claiming statistically significant causation from `n = 6` weigh-ins or ignoring explanatory binge/travel/illness notes. |
| **`DT-6`** | **Primary Overnight Sleep vs. Naps** | Filter `WHERE sleep_type = 'long_sleep'` when computing nightly sleep averages, efficiency, latency, lowest HR, or overnight HRV in `sleep_periods` (unless explicitly asked about naps or total 24-hour sleep including naps). | Averaging `total_sleep_sec` across all `sleep_periods` rows mixes short daytime naps (`'rest'`, `'late_nap'`, `'sleep'`) into overnight totals and drastically understates nightly sleep. |

*(Note: Goal rows and derived delta columns in `body_measurements.csv` are stripped deterministically at ingestion, and Oura `/workout` + `/heartrate` enrichment into `cardio_sessions` is resolved 1-to-1 at load time—eliminating both goal/delta confusion and multi-session workout Cartesian fan-out before SQL execution.)*

---

## 5. Frozen Tool-Call JSON Contract (`run_sql`)

To guarantee identical behavior between native Python evaluation (`ml/eval/`), bf16 LoRA training (`ml/train/`), and browser inference (`apps/web/`), the LLM interacts with DuckDB through a single strict JSON tool contract (enforced via JSON-schema / GBNF constrained decoding):

### Assistant Tool Call Payload
```json
{
  "tool": "run_sql",
  "arguments": {
    "sql": "SELECT bc.date, bc.total_mass_kg FROM body_composition bc WHERE bc.source = 'SmartScale-BIA' ORDER BY bc.date;",
    "purpose": "Fetch SmartScale-BIA weight series isolated from DEXA scans"
  }
}
```

### Runtime Tool Result Envelope
```json
{
  "tool": "run_sql",
  "ok": true,
  "columns": ["date", "total_mass_kg"],
  "rows": [
    ["2026-07-15", 84.2],
    ["2026-08-01", 83.6]
  ],
  "row_count": 2,
  "truncated": false,
  "error": null
}
```

### Execution Sandbox Guardrails
- **Read-only SQL allowlist:** Only `SELECT` and `WITH ... SELECT` statements are permitted. Any statement containing DDL/DML/filesystem keywords (`INSERT`, `UPDATE`, `DELETE`, `DROP`, `ALTER`, `CREATE`, `COPY`, `ATTACH`, `DETACH`, `PRAGMA`, `EXPORT`, `IMPORT`, `READ_CSV`, `READ_PARQUET`, `READ_JSON`, `GLOB`) is rejected before execution with `ok: false`.
- **Single-statement enforcement:** Multiple semicolon-separated statements are rejected.
- **Bounded turns & payload:** Maximum `3` tool calls per user question (allowing SQL self-correction or a secondary notes lookup); result rows capped at `100` (`truncated: true` if exceeded).

---

## 6. Frozen Eval Case JSONL Schema (`evals/stage1/*.jsonl`)

Every golden evaluation case in `evals/stage1/` is one JSON object per line:

```json
{
  "id": "s1-dt1-001",
  "profile_id": "eval_000",
  "split": "eval",
  "category": "cross_sheet_lagged_correlation",
  "difficulty": "hard",
  "question": "Over my SmartScale-BIA weigh-ins, how does my 14-day rolling overnight sleep duration (from Oura) relate to my total body mass?",
  "golden_sql": "WITH bia AS (...) SELECT ...",
  "naive_trap_sql": "SELECT ... FROM body_composition bc JOIN sleep_periods sp ON bc.date = sp.date ...",
  "domain_traps": ["DT-1", "DT-2", "DT-5", "DT-6"],
  "required_caveats": ["sample_size_n", "source_isolated", "correlation_not_causation"],
  "numeric_tolerance": 0.01,
  "notes": "Planted negative correlation in eval_000; naive_trap_sql mixes DEXA, joins same-day, and includes naps."
}
```

### Seed Split Isolation Rule
- **Training synthetic profiles (`ml/synth/` → `ml/distill/`):** Seeds `0`–`999` (`train_000`..`train_199`).
- **Held-out evaluation profiles (`ml/synth/` → `evals/stage1/`):** Seeds `1000`–`1999` (`eval_000`..`eval_009`).
- No distillation script or training loader may ever read `eval_*` seeds or `evals/` JSONL files.

---

## 7. Alternatives Considered

- **DuckDB auto-inference (`read_csv_auto`) directly on raw uploads:** Rejected for Stage 1 because wide transposed habit matrices, 3-row measurement headers, and merged 5-row strength blocks cannot be parsed cleanly by generic CSV auto-detection. Deterministic Stage 1 normalization ensures reliable SQL and clean separation of presentation artifacts from observations.
- **One DuckDB table per Oura v2 endpoint (9+ separate Oura tables) & query-time workout/HR joins:** Rejected—pre-joining 1-row-per-day Oura summaries + folded `enhanced_tag` (`TEXT[]`) into `daily_biometrics`, isolating session-grain `sleep_periods`, and enriching `cardio_sessions` 1-to-1 at load time prevents Cartesian fan-out on multi-session days, avoids exposing a 100k-row `heartrate` table to small 1.5B–3B models, and keeps total schema size tight at 11 tables.
- **Calling Oura v2 API directly from the browser:** Rejected—`api.ouraring.com` blocks direct browser CORS requests and would violate `ADR-001`'s offline-after-load zero-network guarantee. Direct Oura CSV exports keep the browser 100% offline while remaining compatible with an optional external local exporter or webhook subscriber later.
- **Storing derived goal/delta columns in `body_measurements` or imperial/mixed units:** Rejected per PR #12 review—deltas are trivially derived from root measurements, and normalizing every numeric table to metric units (`cm`, `kg`, `km`, `mg`, `L/min`, `sec`, `°C`, `ms`, `bpm`) simplifies SQL generation while UI handles display-unit conversion.
- **Multiple specialized analytics tools (`correlate()`, `rolling_avg()`, `get_notes()`) instead of `run_sql`:** Deferred. A single `run_sql` tool over DuckDB maximizes expressiveness for ad-hoc longitudinal questions and keeps the fine-tuning action space minimal while remaining fully auditable in the UI.
