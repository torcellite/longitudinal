# Stage 1 Held-Out Golden Eval — Stratified Critic Audit Pack

- **Source Suite:** `cases`
- **Verified Cases:** `32/32` passed DuckDB execution & naive-trap divergence checks
- **Domain-Trap Coverage:** `DT-1` (6), `DT-2` (8), `DT-3` (4), `DT-4` (7), `DT-5` (24), `DT-6` (5)

Use this table at **Human Gate 2** to audit question quality, statistical framing, and trap coverage across every category.

## Category: `body_measurements` (2 cases)

| ID | Profile | Question | Traps | Golden Result | Naive-Trap Result (Diff Verified) | Required Caveats |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| `s1-bm-001` | `eval_000` | How has my waist size changed since I started measuring? | DT-5 | `n=7, earliest_cm=96.7, latest_cm=95.05, delta_cm=-1.65` | — | sample_size_n, small_n_warning |
| `s1-bm-002` | `eval_003` | From my latest tape measurements, which 3 body parts are the largest? | — | `metric=Shoulder, value_cm=119.23` *(+2 rows)* | — | — |

## Category: `cardio_analytics` (3 cases)

| ID | Profile | Question | Traps | Golden Result | Naive-Trap Result (Diff Verified) | Required Caveats |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| `s1-cardio-001` | `eval_000` | Give me a summary of my running so far — total runs, distance, average pace, and effort. | DT-5 | `sessions=31, total_km=204.48, avg_pace_sec=386.6, avg_rpe=7.48` | — | sample_size_n |
| `s1-cardio-002` | `eval_001` | How do my running, cycling, and jump rope compare by session count, total time, and effort? | — | `modality=running, sessions=31, total_min=1301.0, avg_rpe=7.39` *(+2 rows)* | — | — |
| `s1-cardio-003` | `eval_003` | What are my average heart rate, peak heart rate, and calories burned on runs by workout intensity? | DT-5 | `oura_intensity=moderate, sessions=12, avg_hr_bpm=153.2, peak_hr_bpm=158, avg_active_kcal=449.2` *(+1 rows)* | — | sample_size_n |

## Category: `cross_sheet_lagged_correlation` (6 cases)

| ID | Profile | Question | Traps | Golden Result | Naive-Trap Result (Diff Verified) | Required Caveats |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| `s1-dt1-001` | `eval_000` | How does sleep affect my weight? | DT-1, DT-2, DT-5, DT-6 | `window_days=14, n=19, corr_r=-0.9493` *(+2 rows)* | `n=23, corr_r=0.0044` | sample_size_n, source_isolated, naps_excluded, correlation_not_causation |
| `s1-dt1-002` | `eval_001` | Does sleeping consistently predict changes in my weight over time? | DT-1, DT-2, DT-4, DT-5 | `window_days=14, n=6, corr_r=-0.1742` *(+2 rows)* | `n=7, corr_r=0.3998` | sample_size_n, small_n_warning, source_isolated, binary_sleep_proxy, correlation_not_causation |
| `s1-dt1-003` | `eval_002` | Does sticking to my calorie limit seem to lower my body fat? | DT-1, DT-2, DT-4, DT-5 | `window_days=14, n=19, corr_r=-0.5781` *(+2 rows)* | `n=21, corr_r=-0.1971` | sample_size_n, source_isolated, correlation_not_causation |
| `s1-dt1-004` | `eval_003` | How does my sleep over the week before a run affect my running pace and heart rate? | DT-1, DT-5, DT-6 | `n=25, sleep_pace_corr=-0.119, sleep_hr_corr=0.0011` | `n=32, sleep_pace_corr=0.0701, sleep_hr_corr=-0.1691` | sample_size_n, naps_excluded, correlation_not_causation |
| `s1-dt1-005` | `eval_004` | Does better sleep over the prior week improve my focus and food noise control? | DT-1, DT-5, DT-6 | `n=30, sleep_focus_corr=0.5233, sleep_food_noise_corr=0.0336` | `n=34, sleep_focus_corr=0.1853, sleep_food_noise_corr=-0.0499` | sample_size_n, naps_excluded, correlation_not_causation |

## Category: `device_isolation` (4 cases)

| ID | Profile | Question | Traps | Golden Result | Naive-Trap Result (Diff Verified) | Required Caveats |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| `s1-dt2-001` | `eval_000` | What is my average lean mass and fat mass from my home scale? | DT-2, DT-5 | `n=19, avg_lean_kg=60.1, avg_fat_kg=22.25` | `n=21, avg_lean_kg=58.99, avg_fat_kg=23.1` | sample_size_n, source_isolated |
| `s1-dt2-002` | `eval_001` | How much has my lean mass changed between my first and latest home scale weigh-in? | DT-2, DT-5 | `n=6, lean_delta_kg=1.97` | `n=7, lean_delta_kg=13.29` | sample_size_n, small_n_warning, source_isolated |
| `s1-dt2-003` | `eval_002` | How do my DEXA scan results compare to my home scale for lean mass and fat mass? | DT-2 | `source=DEXA-Lab, n=2, avg_lean_kg=50.97, avg_fat_kg=32.11` *(+1 rows)* | — | source_isolated |
| `s1-dt2-004` | `eval_003` | What is my resting metabolic rate range and average on my home scale? | DT-2, DT-5 | `n=6, min_rmr=1621, max_rmr=1647, avg_rmr=1636.3` | `n=7, min_rmr=1420, max_rmr=1647, avg_rmr=1605.4` | sample_size_n, small_n_warning, source_isolated |

## Category: `empty_table_handling` (1 cases)

| ID | Profile | Question | Traps | Golden Result | Naive-Trap Result (Diff Verified) | Required Caveats |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| `s1-empty-001` | `eval_000` | How many meals have I logged so far? | — | `logged_meals=0` | — | — |

## Category: `habit_adherence` (4 cases)

| ID | Profile | Question | Traps | Golden Result | Naive-Trap Result (Diff Verified) | Required Caveats |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| `s1-dt4-001` | `eval_000` | How consistent have I been with avoiding entertainment while eating since I started tracking it? | DT-4, DT-5 | `tracked_days=35, completion_pct=42.86` | `tracked_days=180, completion_pct=8.33` | sample_size_n |
| `s1-dt4-002` | `eval_002` | How often have I hit my 10:30 pm bedtime prep habit? | DT-4, DT-5 | `tracked_days=70, completion_pct=68.57` | `tracked_days=180, completion_pct=26.67` | sample_size_n |
| `s1-dt4-003` | `eval_003` | How consistent was I with my morning stretch routine while I was tracking it? | DT-4, DT-5 | `tracked_days=96, completion_pct=70.83` | `tracked_days=180, completion_pct=37.78` | sample_size_n |
| `s1-dt4-004` | `eval_004` | Am I more likely to binge eat on days when I miss my 7 to 8 hour sleep goal? | DT-4, DT-5 | `slept_7_8h=False, days=68, binge_pct=16.18` *(+1 rows)* | `slept_7_8h=False, days=103, binge_pct=15.53` *(+1 rows)* | sample_size_n, correlation_not_causation |

## Category: `oura_daily_biometrics` (2 cases)

| ID | Profile | Question | Traps | Golden Result | Naive-Trap Result (Diff Verified) | Required Caveats |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| `s1-oura-001` | `eval_000` | How do my readiness and daily steps compare when I'm traveling versus normal days? | DT-5 | `is_travel=False, days=174, avg_readiness=77.8, avg_steps=8529.0` *(+1 rows)* | — | sample_size_n, small_n_warning |
| `s1-oura-002` | `eval_004` | How do my readiness and daily steps look on restored, normal, and stressful days? | DT-5 | `stress_summary=restored, days=67, avg_readiness=84.3, avg_steps=9158.0` *(+2 rows)* | — | sample_size_n |

## Category: `oura_sleep_analytics` (2 cases)

| ID | Profile | Question | Traps | Golden Result | Naive-Trap Result (Diff Verified) | Required Caveats |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| `s1-dt6-001` | `eval_001` | What do my typical night's sleep duration, efficiency, and HRV look like? | DT-5, DT-6 | `nights=180, avg_sleep_hrs=6.99, avg_efficiency_pct=91.7, avg_hrv_ms=53.6` | `nights=203, avg_sleep_hrs=6.25, avg_efficiency_pct=90.6, avg_hrv_ms=53.8` | sample_size_n, naps_excluded |
| `s1-dt6-002` | `eval_002` | How do my overnight sleep and resting heart rate differ on rest mode days compared to normal days? | DT-5, DT-6 | `rest_mode=False, nights=177, avg_sleep_hrs=6.97, avg_lowest_hr_bpm=52.5` *(+1 rows)* | `rest_mode=False, nights=200, avg_sleep_hrs=6.23, avg_lowest_hr_bpm=53.0` *(+1 rows)* | sample_size_n, small_n_warning, naps_excluded |

## Category: `qualitative_context` (2 cases)

| ID | Profile | Question | Traps | Golden Result | Naive-Trap Result (Diff Verified) | Required Caveats |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| `s1-notes-001` | `eval_000` | Which weigh-ins mention binge eating or poor sleep in my notes, and what did I weigh then? | DT-2, DT-5 | `date=2026-08-11, total_mass_kg=82.56, comments=Binge-y stretch with poor sleep consistency and late snacks.` *(+8 rows)* | — | source_isolated |
| `s1-notes-002` | `eval_001` | On how many days did I have solid food noise control — at least 'Missed it once or twice' or better? | DT-5 | `good_food_noise_days=21` | `good_food_noise_days=19` | sample_size_n |

## Category: `strength_volume_progression` (4 cases)

| ID | Profile | Question | Traps | Golden Result | Naive-Trap Result (Diff Verified) | Required Caveats |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| `s1-dt3-001` | `eval_000` | How much total strength training volume have I actually lifted across all my workouts? | DT-3 | `total_completed_volume_kg=23826.0` | `total_completed_volume_kg=34884.0` | skipped_excluded |
| `s1-dt3-002` | `eval_001` | How has my weekly volume progressed on my lower body workouts? | DT-3 | `week_num=7, date=2026-11-04, total_volume_kg=2394.0` *(+2 rows)* | `week_num=7, date=2026-11-04, total_volume_kg=2394.0` *(+3 rows)* | skipped_excluded |
| `s1-dt3-003` | `eval_002` | How many full body sets did I finish versus skip? | DT-3 | `completed_sets=24, skipped_sets=24` | `completed_sets=48, skipped_sets=0` | skipped_excluded |
| `s1-dt3-004` | `eval_003` | What is my average lifting volume per workout for each routine? | DT-3 | `routine=full_body, sessions=2, avg_session_vol_kg=3015.0` *(+2 rows)* | `routine=full_body, sessions=4, avg_session_vol_kg=3417.0` *(+2 rows)* | skipped_excluded |

## Category: `supplements_and_biomarkers` (2 cases)

| ID | Profile | Question | Traps | Golden Result | Naive-Trap Result (Diff Verified) | Required Caveats |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| `s1-supp-001` | `eval_002` | How often did I take creatine and my steroid inhaler, and what was my average daily dose? | DT-5 | `item=Creatine, logged_days=39, avg_dose_mg=3000.0` *(+1 rows)* | — | sample_size_n |
| `s1-lung-001` | `eval_004` | What are my lowest, median, and highest lung peak flow readings? | DT-5 | `n=12, min_lpm=350.0, median_lpm=427.0, max_lpm=489.0` | — | sample_size_n, small_n_warning |
