# RFC 001: Stage 1 Personal Logging Format Specification & Tool-Call Contract

- **Status:** Proposed (Ready for Human Gate 1 review)
- **Milestone:** `M1: Stage 1 — Personal Logging Format`
- **Related Issue:** `#5`
- **Date:** 2026-12-21
- **Blocks:** Track A (`#6`), Track B (`#7`), Track C (`#8`), Track D (`#9`), Track E (`#10`)

---

## 1. Objective

Freeze the Stage 1 interfaces so parallel engineering tracks—synthetic data generation (`ml/synth/`), held-out golden evals (`evals/stage1/`), headless baseline/eval runner (`ml/eval/`), fine-tuning (`ml/train/`), and later the offline browser harness (`apps/web/`)—develop independently against one unambiguous contract:

1. **Multi-CSV Input Contract** capturing real-world longitudinal tracker quirks (100% synthetic examples).
2. **Normalized 9-Table DuckDB Schema** & deterministic normalization rules.
3. **Six Domain-Trap Invariants (`DT-1`–`DT-6`)** that distinguish trustworthy longitudinal analytics from naive SQL failures.
4. **Frozen Tool-Call JSON Contract (`run_sql`)** and read-only execution envelope.
5. **Frozen Eval Case JSONL Schema** for reproducible verification and Critic Audit Pack generation.

---

## 2. Stage 1 Multi-CSV Input Contract

Users upload one or more CSV exports (offline, via browser File API in Track E or from disk in native Python Track A/C). File roles are detected deterministically from normalized CSV headers (or filename hints when headers are empty). Derived summary/rollup tabs (e.g., `habit_trends*.csv`) are automatically ignored to prevent double-counting.

| Logical Source | Representative File Pattern | Observed Structural Quirks Handled by Normalizer |
| :--- | :--- | :--- |
| **Habit Tracker** | `habit_tracker.csv` | Wide transposed matrix: 7 metadata columns (`Category`, `Activity`, `Weekly Goal`, `Weekly Acceptable Target`, `Tracking Start Date`, `Tracking Start Col`, `Tracker Template`) followed by `N` daily `YYYY-MM-DD` columns (`TRUE`, `FALSE`, or blank). Blank cells **before** `Tracking Start Date` normalize to `NULL` (untracked); blank cells **on/after** `Tracking Start Date` normalize to `FALSE`. |
| **Body Composition** | `body_composition.csv` | Columns: `Date`, `Source`, `Total Mass (kg)`, `Lean Mass (kg)`, `Fat Mass(kg)`, `Bone Mineral Content`, `Resting Metabolic Rate`, `Comments`. Sparse longitudinal entries mixing incompatible measurement `Source`s (e.g., `DEXA-Lab` vs. `SmartScale-BIA`) plus free-text `Comments`. |
| **Body Measurements** | `body_measurements.csv` | 3-row header block: Row 0 unit note (`All measurements are in inches.`), Row 1 `Goal (18% BF)` targets, Row 2 column names (`Date`, `Neck`, ..., `Right calf`, blank separator, repeated `Neck`..`Right calf` for goal deltas). Normalizer melts raw values, targets, and deltas into clean long rows. |
| **Mental Well-Being** | `mental_wellbeing.csv` | Columns: `Date`, `Emotion Regulation`, `Food Noise Control`, `Focus`, `Endurance`, `General Mood`. Ordered categorical strings (`Always`, `Missed it once or twice`, `Only had it once or twice`, `Never`) plus free-text `General Mood`. |
| **Lung Exhalation** | `lung_exhalation.csv` | Columns: `Date`, `Liters / min`. Numeric peak expiratory flow readings. |
| **Supplements** | `supplements.csv` | Columns: `Date`, `<Supplement A>`, `<Supplement B>`, ..., `Other Changes`. Dosage strings with units (e.g., `"5 mg"`, `"3000 mg"`, `"160 / 4.5 mcg"`). Melted into `(date, item, dose_raw, dose_num, unit, other_changes)`. |
| **Meals** | `meals.csv` | Columns: `Date`, `Breakfast`, `Breakfast Time`, `Lunch`, `Lunch Time`, `Snack`, `Snack Time`, `Dinner`, `Dinner Time`. May contain 0 data rows (header-only); normalizer creates an empty `meals` table cleanly. |
| **Cardio Logs** | `running.csv`, `jump_rope.csv`, `cycling.csv` | Expected vs. actual `Distance (km)` or `Count`, `Time (hh:mm:ss)`, `Pace (mm:ss)` or `Pace per 100 (mm:ss)`, `RPE (1 - 10)`, optional `Route`. Durations and paces normalized to numeric seconds. |
| **Strength Routines** | `strength_*.csv` | Multi-row header & 5-row merged per-set blocks (`Weight`, `Reps`, `Volume`, `RPE`, `Expected max RPE volume`). Week headers encode status/date (`Week 10 (2026-12-16)` vs. `Week 10 (Skipped)`). Skipped columns may still contain pre-populated `Weight`/`Reps`/`Volume` while `RPE` is blank and `Expected max RPE volume` is `0`; normalizer sets `skipped = TRUE` and `date = NULL`. |

---

## 3. Canonical DuckDB Schema (9 Tables)

Both the native Python loader (`ml/synth/duckdb_loader.py`) and the eventual browser `DuckDB-Wasm` loader (`apps/web/`) MUST materialize the exact same DDL so native and browser queries are byte-for-byte compatible:

```sql
CREATE TABLE habits_daily (
    date DATE NOT NULL,
    category TEXT NOT NULL,
    activity TEXT NOT NULL,
    weekly_goal INT,
    weekly_target INT,
    tracking_start_date DATE,
    completed BOOLEAN -- NULL when date < tracking_start_date; TRUE/FALSE otherwise
);

CREATE TABLE body_composition (
    date DATE NOT NULL,
    source TEXT NOT NULL, -- e.g. 'DEXA-Lab' vs 'SmartScale-BIA' (never mix silently)
    total_mass_kg DOUBLE,
    lean_mass_kg DOUBLE,
    fat_mass_kg DOUBLE,
    bone_mineral_kg DOUBLE,
    rmr_kcal INT,
    comments TEXT
);

CREATE TABLE body_measurements (
    date DATE NOT NULL,
    metric TEXT NOT NULL, -- e.g. 'Waist', 'Chest', 'Right Bicep'
    value_in DOUBLE,
    goal_in DOUBLE,
    delta_in DOUBLE
);

CREATE TABLE mental_wellbeing (
    date DATE NOT NULL,
    emotion_reg TEXT,
    food_noise TEXT,
    focus TEXT,
    endurance TEXT,
    general_mood TEXT
);

CREATE TABLE lung_exhalation (
    date DATE NOT NULL,
    peak_flow_lpm DOUBLE
);

CREATE TABLE cardio_sessions (
    date DATE NOT NULL,
    modality TEXT NOT NULL, -- 'running' | 'jump_rope' | 'cycling'
    expected_distance_km DOUBLE,
    distance_km DOUBLE,
    expected_count INT,
    count INT,
    duration_sec INT,
    pace_sec DOUBLE, -- sec per km (running/cycling) or sec per 100 (jump_rope)
    rpe INT,
    route TEXT
);

CREATE TABLE strength_sets (
    date DATE, -- NULL if skipped = TRUE
    routine TEXT NOT NULL, -- e.g. 'upper_body' | 'lower_body' | 'full_body'
    week_num INT NOT NULL,
    skipped BOOLEAN NOT NULL,
    max_rpe_gauge_week BOOLEAN,
    exercise TEXT NOT NULL,
    set_num INT NOT NULL,
    weight DOUBLE,
    reps INT,
    volume DOUBLE,
    rpe DOUBLE,
    expected_max_rpe_volume DOUBLE,
    session_comments TEXT
);

CREATE TABLE supplements (
    date DATE NOT NULL,
    item TEXT NOT NULL,
    dose_raw TEXT,
    dose_num DOUBLE, -- primary leading numeric dose when parseable
    unit TEXT,
    other_changes TEXT
);

CREATE TABLE meals (
    date DATE NOT NULL,
    meal_type TEXT NOT NULL, -- 'breakfast' | 'lunch' | 'snack' | 'dinner'
    meal_time TIME,
    description TEXT
);
```

---

## 4. Domain-Trap Invariants (`DT-1`–`DT-6`)

Stage 1 evaluation scores both **Execution Accuracy** and **Domain-Trap Pass Rate**. Illustrative (non-exhaustive) longitudinal traps explicitly tested in Stage 1:

| Code | Trap Name | Required Analytical Behavior | Failure Mode of Naive SQL |
| :--- | :--- | :--- | :--- |
| **`DT-1`** | **Lagged Pre-Observation Window** | Relate daily habits (e.g., sleep, calorie limit) to sparse outcomes (e.g., body weight, body measurements) over rolling 7-, 14-, or 30-day windows preceding each observation date (`BETWEEN bc.date - INTERVAL 14 DAY AND bc.date`). | Exact same-day `INNER JOIN` drops behavioral lag and yields degenerate 1-day binary snapshots. |
| **`DT-2`** | **Device Source Isolation** | Filter `body_composition` to a single consistent `source` (or group/stratify by `source`) before computing deltas, trends, means, or correlations. | Mixing `DEXA-Lab` and `SmartScale-BIA` produces fabricated ~10+ kg lean/fat jumps. |
| **`DT-3`** | **Skipped Session Filtering** | Filter `WHERE skipped = FALSE` (and `date IS NOT NULL`) when computing completed strength volume, set counts, or progression. | Summing `volume` across all rows counts pre-populated `(Skipped)` templates as completed work. |
| **`DT-4`** | **Untracked `NULL` vs. Missed `FALSE`** | Compute habit adherence strictly over tracked days (`WHERE completed IS NOT NULL` / `AVG(CASE WHEN completed THEN 1.0 ELSE 0.0 END)` ignoring `NULL`s). | Treating pre-`tracking_start_date` blanks as `0` drags down adherence for recently added habits. |
| **`DT-5`** | **Raw Measurement vs. Goal Delta** | Use `value_in` for body size trends and `delta_in` strictly when asked for distance from goal; never aggregate across duplicated raw + delta columns. | Summing or confusing delta columns with raw inch measurements. |
| **`DT-6`** | **Small-`n` Caveats & Context Notes** | Report sample size `n`, distinguish binary habit proxies from continuous quantities (e.g., 7–8h boolean habit vs. continuous sleep hours), avoid causal claims when `n < 15`, and surface relevant free-text `comments` / `general_mood` when present. | Claiming statistically significant causation from `n = 6` weigh-ins or ignoring explanatory binge/illness notes. |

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
  "question": "Over my SmartScale-BIA weigh-ins, how does my 14-day rolling sleep habit completion rate relate to my total mass?",
  "golden_sql": "WITH bia AS (...) SELECT ...",
  "naive_trap_sql": "SELECT ... FROM body_composition bc JOIN habits_daily h ON bc.date = h.date ...",
  "domain_traps": ["DT-1", "DT-2", "DT-4", "DT-6"],
  "required_caveats": ["sample_size_n", "binary_sleep_proxy", "correlation_not_causation", "source_isolated"],
  "numeric_tolerance": 0.01,
  "notes": "Planted negative correlation in eval_000; naive_trap_sql mixes DEXA and uses same-day join."
}
```

### Seed Split Isolation Rule
- **Training synthetic profiles (`ml/synth/` → `ml/distill/`):** Seeds `0`–`999` (`train_000`..`train_199`).
- **Held-out evaluation profiles (`ml/synth/` → `evals/stage1/`):** Seeds `1000`–`1999` (`eval_000`..`eval_009`).
- No distillation script or training loader may ever read `eval_*` seeds or `evals/` JSONL files.

---

## 7. Alternatives Considered

- **DuckDB auto-inference (`read_csv_auto`) directly on raw uploads:** Rejected for Stage 1 because wide transposed habit matrices, 3-row measurement headers with duplicated delta columns, and merged 5-row strength blocks cannot be parsed cleanly by generic CSV auto-detection. Deterministic Stage 1 normalization ensures reliable SQL and clean separation of presentation artifacts from observations.
- **Multiple specialized analytics tools (`correlate()`, `rolling_avg()`, `get_notes()`) instead of `run_sql`:** Deferred. A single `run_sql` tool over DuckDB maximizes expressiveness for ad-hoc longitudinal questions and keeps the fine-tuning action space minimal while remaining fully auditable in the UI.
