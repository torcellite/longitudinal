# Stage 1 Held-Out Golden Eval — Stratified Critic Audit Pack

- **Source Suite:** `seed_golden.jsonl`
- **Verified Cases:** `32/32` passed DuckDB execution & naive-trap divergence checks
- **Domain-Trap Coverage:** `DT-1` (6), `DT-2` (11), `DT-3` (4), `DT-4` (9), `DT-5` (24), `DT-6` (3)

Use this table at **Human Gate 2** to audit question quality, statistical framing, and trap coverage without reading raw JSONL.

## Category: `body_measurements` (2 cases)

| ID | Profile | Question | Traps | Golden Result | Naive-Trap Result (Diff Verified) | Required Caveats |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| `s1-bm-001` | `eval_000` | How has my waist circumference (cm) changed from my earliest to my most recent reading? | DT-5 | `n=7, earliest_cm=96.7, latest_cm=95.05, delta_cm=-1.65` | — | sample_size_n, small_n_warning |
| `s1-bm-002` | `eval_003` | On my latest body measurements date, which 3 body sites had the largest measurements (cm)? | — | `metric=Shoulder, value_cm=119.23` *(+2 rows)* | — | — |

## Category: `cardio_analytics` (3 cases)

| ID | Profile | Question | Traps | Golden Result | Naive-Trap Result (Diff Verified) | Required Caveats |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| `s1-cardio-001` | `eval_000` | Summarize my running sessions: count, total distance (km), average pace (sec/km), and average RPE. | DT-5 | `sessions=31, total_km=204.48, avg_pace_sec=386.6, avg_rpe=7.48` | — | sample_size_n |
| `s1-cardio-002` | `eval_001` | Compare total sessions, total duration (minutes), and average RPE across running, cycling, and jump_rope. | — | `modality=running, sessions=31, total_min=1301.0, avg_rpe=7.39` *(+2 rows)* | — | — |
| `s1-cardio-003` | `eval_003` | Across my Oura-enriched running sessions, what are my average HR, max HR, and active calories by Oura workout intensity? | DT-5 | `oura_intensity=moderate, sessions=12, avg_hr_bpm=153.2, peak_hr_bpm=158, avg_active_kcal=449.2` *(+1 rows)* | — | sample_size_n |

## Category: `cross_sheet_lagged_correlation` (6 cases)

| ID | Profile | Question | Traps | Golden Result | Naive-Trap Result (Diff Verified) | Required Caveats |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| `s1-dt1-001` | `eval_000` | Over my SmartScale-BIA weigh-ins, how does my 14-day rolling sleep habit completion rate relate to my total body mass? | DT-1, DT-2, DT-4, DT-5 | `n=19, corr_r=-0.98` | `n=21, corr_r=0.312` | sample_size_n, source_isolated, binary_sleep_proxy, correlation_not_causation |
| `s1-dt1-002` | `eval_001` | Does 14-day sleep habit consistency predict my SmartScale-BIA weight over time? | DT-1, DT-2, DT-4, DT-5 | `n=6, corr_r=-0.1742` | `n=7, corr_r=0.3998` | sample_size_n, small_n_warning, source_isolated, binary_sleep_proxy, correlation_not_causation |
| `s1-dt1-003` | `eval_002` | Compare my 7-day rolling calorie-limit adherence prior to each SmartScale-BIA weigh-in against fat mass. | DT-1, DT-2, DT-4, DT-5 | `n=19, corr_r=-0.3848` | `n=21, corr_r=-0.1971` | sample_size_n, source_isolated, correlation_not_causation |
| `s1-dt1-004` | `eval_003` | How does my 30-day rolling sleep habit rate relate to SmartScale-BIA total mass? | DT-1, DT-2, DT-4, DT-5 | `n=6, corr_r=-0.596` | `n=7, corr_r=-0.4878` | sample_size_n, small_n_warning, source_isolated, binary_sleep_proxy, correlation_not_causation |
| `s1-dt1-005` | `eval_004` | What is the linear regression slope (kg per 100% sleep adherence) between 14-day rolling sleep adherence and SmartScale-BIA weight? | DT-1, DT-2, DT-4, DT-5 | `n=19, slope_kg=-4.371, r2=0.8683` | `n=21, slope_kg=-0.679, r2=0.1119` | sample_size_n, source_isolated, binary_sleep_proxy, correlation_not_causation |

## Category: `device_isolation` (4 cases)

| ID | Profile | Question | Traps | Golden Result | Naive-Trap Result (Diff Verified) | Required Caveats |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| `s1-dt2-001` | `eval_000` | What is my average lean mass and fat mass according to my SmartScale-BIA readings? | DT-2, DT-5 | `n=19, avg_lean_kg=60.1, avg_fat_kg=22.25` | `n=21, avg_lean_kg=58.99, avg_fat_kg=23.1` | sample_size_n, source_isolated |
| `s1-dt2-002` | `eval_001` | How much did my lean mass change from my earliest to my latest SmartScale-BIA weigh-in? | DT-2, DT-5 | `n=6, lean_delta_kg=1.97` | `n=7, lean_delta_kg=13.29` | sample_size_n, small_n_warning, source_isolated |
| `s1-dt2-003` | `eval_002` | Compare the average lean mass and fat mass across each body composition measurement source. | DT-2 | `source=DEXA-Lab, n=2, avg_lean_kg=50.97, avg_fat_kg=32.11` *(+1 rows)* | — | source_isolated |
| `s1-dt2-004` | `eval_003` | What is my minimum, maximum, and average resting metabolic rate on SmartScale-BIA? | DT-2, DT-5 | `n=6, min_rmr=1621, max_rmr=1647, avg_rmr=1636.3` | `n=7, min_rmr=1420, max_rmr=1647, avg_rmr=1605.4` | sample_size_n, small_n_warning, source_isolated |

## Category: `empty_table_handling` (1 cases)

| ID | Profile | Question | Traps | Golden Result | Naive-Trap Result (Diff Verified) | Required Caveats |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| `s1-empty-001` | `eval_000` | How many meals have I logged so far? | — | `logged_meals=0` | — | — |

## Category: `habit_adherence` (4 cases)

| ID | Profile | Question | Traps | Golden Result | Naive-Trap Result (Diff Verified) | Required Caveats |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| `s1-dt4-001` | `eval_000` | What is my completion rate for 'No entertainment while eating' since I started tracking it? | DT-4, DT-5 | `tracked_days=35, completion_pct=42.86` | `tracked_days=180, completion_pct=8.33` | sample_size_n |
| `s1-dt4-002` | `eval_002` | What is my adherence percentage for 'Brushed & ready to sleep by 10:30 pm' across tracked days? | DT-4, DT-5 | `tracked_days=70, completion_pct=68.57` | `tracked_days=180, completion_pct=26.67` | sample_size_n |
| `s1-dt4-003` | `eval_003` | What was my completion rate for the retired habit 'Morning Stretch Routine' during the period I actively tracked it? | DT-4, DT-5 | `tracked_days=96, completion_pct=70.83` | `tracked_days=180, completion_pct=37.78` | sample_size_n |
| `s1-dt4-004` | `eval_004` | How often do I log 'Binge Eating' on days I met 'Slept for 7 - 8 hours (15 min buffer)' vs days I missed it? | DT-4, DT-5 | `slept_7_8h=False, days=68, binge_pct=16.18` *(+1 rows)* | `slept_7_8h=False, days=103, binge_pct=15.53` *(+1 rows)* | sample_size_n, correlation_not_causation |

## Category: `oura_daily_biometrics` (2 cases)

| ID | Profile | Question | Traps | Golden Result | Naive-Trap Result (Diff Verified) | Required Caveats |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| `s1-oura-001` | `eval_000` | Compare my average Oura readiness score and daily steps on days tagged 'travel' vs non-travel days. | DT-5 | `is_travel=False, days=174, avg_readiness=77.8, avg_steps=8529.0` *(+1 rows)* | — | sample_size_n, small_n_warning |
| `s1-oura-002` | `eval_004` | How do my average readiness score and daily steps break down by Oura daily stress summary? | DT-5 | `stress_summary=restored, days=67, avg_readiness=84.3, avg_steps=9158.0` *(+2 rows)* | — | sample_size_n |

## Category: `oura_sleep_analytics` (2 cases)

| ID | Profile | Question | Traps | Golden Result | Naive-Trap Result (Diff Verified) | Required Caveats |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| `s1-dt6-001` | `eval_001` | What are my average overnight sleep duration (hours), sleep efficiency (%), and overnight HRV (ms) from Oura? | DT-5, DT-6 | `nights=180, avg_sleep_hrs=6.99, avg_efficiency_pct=91.7, avg_hrv_ms=53.6` | `nights=203, avg_sleep_hrs=6.25, avg_efficiency_pct=90.6, avg_hrv_ms=53.8` | sample_size_n, naps_excluded |
| `s1-dt6-002` | `eval_002` | Compare my average overnight sleep duration (hours) and lowest heart rate (bpm) on Oura rest-mode days vs normal days. | DT-5, DT-6 | `rest_mode=False, nights=177, avg_sleep_hrs=6.97, avg_lowest_hr_bpm=52.5` *(+1 rows)* | `rest_mode=False, nights=200, avg_sleep_hrs=6.23, avg_lowest_hr_bpm=53.0` *(+1 rows)* | sample_size_n, small_n_warning, naps_excluded |

## Category: `qualitative_context` (2 cases)

| ID | Profile | Question | Traps | Golden Result | Naive-Trap Result (Diff Verified) | Required Caveats |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| `s1-notes-001` | `eval_000` | Which SmartScale-BIA weigh-ins mention binge eating or poor sleep in the comments, and what was my mass on those dates? | DT-2, DT-5 | `date=2026-08-11, total_mass_kg=82.56, comments=Binge-y stretch with poor sleep consistency and late snacks.` *(+8 rows)* | — | source_isolated |
| `s1-notes-002` | `eval_001` | On how many logged mental wellbeing days was my Food Noise Control rated at least 'Missed it once or twice'? | DT-5 | `good_food_noise_days=21` | `good_food_noise_days=19` | sample_size_n |

## Category: `strength_volume_progression` (4 cases)

| ID | Profile | Question | Traps | Golden Result | Naive-Trap Result (Diff Verified) | Required Caveats |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| `s1-dt3-001` | `eval_000` | What is my total completed strength training volume (kg) across all routines? | DT-3 | `total_completed_volume_kg=23826.0` | `total_completed_volume_kg=34884.0` | skipped_excluded |
| `s1-dt3-002` | `eval_001` | Show my completed total volume (kg) per week for the lower_body routine. | DT-3 | `week_num=7, date=2026-11-04, total_volume_kg=2394.0` *(+2 rows)* | `week_num=7, date=2026-11-04, total_volume_kg=2394.0` *(+3 rows)* | skipped_excluded |
| `s1-dt3-003` | `eval_002` | How many completed sets and how many skipped sets do I have in full_body? | DT-3 | `completed_sets=24, skipped_sets=24` | `completed_sets=48, skipped_sets=0` | skipped_excluded |
| `s1-dt3-004` | `eval_003` | What is my average completed volume (kg) per session by routine? | DT-3 | `routine=full_body, sessions=2, avg_session_vol_kg=3015.0` *(+2 rows)* | `routine=full_body, sessions=4, avg_session_vol_kg=3417.0` *(+2 rows)* | skipped_excluded |

## Category: `supplements_and_biomarkers` (2 cases)

| ID | Profile | Question | Traps | Golden Result | Naive-Trap Result (Diff Verified) | Required Caveats |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| `s1-supp-001` | `eval_002` | For Creatine and Inhaler Steroid, how many days did I log each and what was my average dose in mg? | DT-5 | `item=Creatine, logged_days=39, avg_dose_mg=3000.0` *(+1 rows)* | — | sample_size_n |
| `s1-lung-001` | `eval_004` | What are my minimum, median, and maximum peak lung exhalation readings (L/min)? | DT-5 | `n=12, min_lpm=350.0, median_lpm=427.0, max_lpm=489.0` | — | sample_size_n, small_n_warning |
