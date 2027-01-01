# Stage 1 Held-Out Golden Eval — Stratified Critic Audit Pack

- **Source Suite:** `cases`
- **Verified Cases:** `32/32` passed DuckDB execution & naive-trap divergence checks
- **Domain-Trap Coverage:** `DT-1` (13), `DT-2` (8), `DT-3` (4), `DT-4` (9), `DT-5` (26), `DT-6` (11)

Use this table at **Human Gate 2** to audit question quality, statistical framing, and trap coverage across every category.

## Category: `body_measurements` (2 cases)

| ID | Profile | Question | Traps | Golden Result | Naive-Trap Result (Diff Verified) | Required Caveats |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| `s1-bm-001` | `eval_000` | How has my waist size changed since I started measuring? | DT-5 | `n=7, earliest_cm=96.7, latest_cm=95.05, delta_cm=-1.65` | — | sample_size_n, small_n_warning |
| `s1-bm-002` | `eval_003` | From my latest tape measurements, which 3 body parts are the largest? | — | `metric=Shoulder, value_cm=119.23` *(+2 rows)* | — | — |

## Category: `cardio_analytics` (3 cases)

| ID | Profile | Question | Traps | Golden Result | Naive-Trap Result (Diff Verified) | Required Caveats |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| `s1-cardio-001` | `eval_002` | How long do I need to consistently sleep to see improvement in athletic performance? | DT-1, DT-5, DT-6 | `window_days=3, runs=31, corr_sleep_pace=-0.5089, corr_sleep_rpe=-0.3289` *(+3 rows)* | `window_days=0, runs=40, corr_sleep_pace=0.0028, corr_sleep_rpe=-0.1299` | sample_size_n, naps_excluded, correlation_not_causation |
| `s1-cardio-002` | `eval_001` | How do harder cardio workouts affect my overnight sleep, HRV, and next-day readiness compared to moderate sessions? | DT-5, DT-6 | `oura_intensity=moderate, sessions=12, avg_sleep_hrs=7.05, avg_hrv_ms=56.5, avg_lowest_hr=52.5, next_day_readiness=81.8` *(+1 rows)* | `oura_intensity=moderate, sessions=13, avg_sleep_hrs=6.55, avg_hrv_ms=57.3, avg_lowest_hr=52.7, next_day_readiness=82.2` *(+1 rows)* | sample_size_n, small_n_warning, naps_excluded, correlation_not_causation |
| `s1-cardio-003` | `eval_003` | How do my running pace, heart rate, and perceived effort differ during stretches of consistent sleep versus poor sleep? | DT-1, DT-5, DT-6 | `sleep_consistency_tier=1_low_under_6_of_14d, runs=11, avg_pace_sec=409.6, avg_rpe=8.45, avg_hr_bpm=153.4` *(+2 rows)* | `sleep_consistency_tier=1_low_under_6_of_14d, runs=31, avg_pace_sec=395.9, avg_rpe=8.0, avg_hr_bpm=153.7` | sample_size_n, small_n_warning, naps_excluded, correlation_not_causation |

## Category: `cross_sheet_lagged_correlation` (6 cases)

| ID | Profile | Question | Traps | Golden Result | Naive-Trap Result (Diff Verified) | Required Caveats |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| `s1-dt1-001` | `eval_000` | How does sleep affect my weight? | DT-1, DT-2, DT-5, DT-6 | `window_days=14, n=19, corr_r=-0.9493` *(+2 rows)* | `n=23, corr_r=0.0044` | sample_size_n, source_isolated, naps_excluded, correlation_not_causation |
| `s1-dt1-002` | `eval_001` | Does sleeping consistently predict changes in my weight over time? | DT-1, DT-2, DT-4, DT-5 | `window_days=14, n=6, corr_r=-0.1742` *(+2 rows)* | `n=7, corr_r=0.3998` | sample_size_n, small_n_warning, source_isolated, binary_sleep_proxy, correlation_not_causation |
| `s1-dt1-003` | `eval_002` | Does sticking to my calorie limit seem to lower my body fat? | DT-1, DT-2, DT-4, DT-5 | `window_days=14, n=19, corr_r=-0.5781` *(+2 rows)* | `n=21, corr_r=-0.1971` | sample_size_n, source_isolated, correlation_not_causation |
| `s1-dt1-004` | `eval_003` | How does my sleep over the week before a run affect my running pace and heart rate? | DT-1, DT-5, DT-6 | `n=25, sleep_pace_corr=-0.5761, sleep_hr_corr=-0.113` | `n=32, sleep_pace_corr=-0.0485, sleep_hr_corr=-0.3035` | sample_size_n, naps_excluded, correlation_not_causation |
| `s1-dt1-005` | `eval_004` | Does better sleep over the prior week improve my focus and food noise control? | DT-1, DT-5, DT-6 | `n=30, sleep_focus_corr=0.5233, sleep_food_noise_corr=0.0336` | `n=34, sleep_focus_corr=0.1853, sleep_food_noise_corr=-0.0499` | sample_size_n, naps_excluded, correlation_not_causation |

## Category: `device_isolation` (4 cases)

| ID | Profile | Question | Traps | Golden Result | Naive-Trap Result (Diff Verified) | Required Caveats |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| `s1-dt2-001` | `eval_004` | How long do I need to consistently sleep to see improvement in body composition? | DT-1, DT-2, DT-5, DT-6 | `window_days=7, n=19, corr_weight=-0.8158, corr_fat=-0.8586` *(+3 rows)* | `window_days=0, n=23, corr_weight=-0.3221, corr_fat=-0.0087` | sample_size_n, source_isolated, naps_excluded, correlation_not_causation |
| `s1-dt2-002` | `eval_000` | How closely do my home scale readings match my clinical DEXA scans on nearby dates, and what is the systematic gap between them? | DT-2, DT-5 | `paired_scans=2, avg_gap_days=3.5, avg_dexa_minus_bia_lean_kg=-12.12, avg_dexa_minus_bia_fat_kg=8.9, avg_dexa_minus_bia_rmr=-248.0` | `paired_scans=2, avg_gap_days=0.0, avg_dexa_minus_bia_lean_kg=0.0, avg_dexa_minus_bia_fat_kg=0.0, avg_dexa_minus_bia_rmr=0.0` | sample_size_n, small_n_warning, source_isolated |
| `s1-dt2-003` | `eval_002` | During stretches where I hit my calorie limit consistently, how do my body weight, fat mass, and lean mass compare to less consistent weeks? | DT-1, DT-2, DT-4, DT-5 | `calorie_tier=consistent_>=60pct, weighins=11, avg_mass_kg=84.49, avg_fat_kg=22.86, avg_lean_kg=61.63` *(+1 rows)* | `calorie_tier=consistent_>=60pct, weighins=13, avg_mass_kg=84.65, avg_fat_kg=24.28, avg_lean_kg=59.99` *(+1 rows)* | sample_size_n, small_n_warning, source_isolated, correlation_not_causation |
| `s1-dt2-004` | `eval_003` | Does sticking to my sleep routine predict changes in my lean-to-fat mass ratio and estimated metabolic rate over time? | DT-1, DT-2, DT-4, DT-5 | `n=6, avg_lean_to_fat=2.698, avg_rmr=1636.3, corr_sleep_ratio=-0.3258, corr_sleep_rmr=-0.6142` | `n=7, avg_lean_to_fat=2.532, avg_rmr=1605.4, corr_sleep_ratio=-0.399, corr_sleep_rmr=-0.4445` | sample_size_n, small_n_warning, source_isolated, binary_sleep_proxy, correlation_not_causation |

## Category: `empty_table_handling` (1 cases)

| ID | Profile | Question | Traps | Golden Result | Naive-Trap Result (Diff Verified) | Required Caveats |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| `s1-empty-001` | `eval_000` | How many meals have I logged so far? | — | `logged_meals=0` | — | — |

## Category: `habit_adherence` (4 cases)

| ID | Profile | Question | Traps | Golden Result | Naive-Trap Result (Diff Verified) | Required Caveats |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| `s1-dt4-001` | `eval_000` | What are the most common conditions for a good night's sleep? | DT-4, DT-5, DT-6 | `habit=Slept @ 11:30 PM (15 min buffer), good_n=43, pct_on_good_sleep=74.4, pct_on_other_sleep=46.1, lift_pp=28.3` *(+4 rows)* | `habit=Slept @ 11:30 PM (15 min buffer), good_n=57, pct_on_good_sleep=56.1, pct_on_other_sleep=37.7, lift_pp=18.5` *(+4 rows)* | sample_size_n, naps_excluded, correlation_not_causation |
| `s1-dt4-002` | `eval_002` | Which daily habits are most strongly linked to having a happy day? | DT-4, DT-5 | `habit=Read, tracked_days=168, happy_pct_when_done=74.1, happy_pct_when_missed=65.0, happy_lift_pp=9.1` *(+4 rows)* | `habit=Family Time, tracked_days=180, happy_pct_when_done=71.8, happy_pct_when_missed=45.2, happy_lift_pp=26.7` *(+4 rows)* | sample_size_n, correlation_not_causation |
| `s1-dt4-003` | `eval_003` | Did keeping up my morning stretch routine improve my daily readiness or stress recovery while I was actively tracking it? | DT-4, DT-5 | `stretched=False, tracked_days=28, avg_readiness=77.5, avg_recovery_min=75.7, avg_stress_min=69.6` *(+1 rows)* | `stretched=False, tracked_days=112, avg_readiness=78.5, avg_recovery_min=75.1, avg_stress_min=70.4` *(+1 rows)* | sample_size_n, correlation_not_causation |
| `s1-dt4-004` | `eval_001` | Am I more likely to binge eat when I miss my sleep goal, and does avoiding entertainment while eating lower my binge rate? | DT-4, DT-5 | `habit=No entertainment while eating, hit_habit=False, tracked_days=17, binge_pct=29.41` *(+3 rows)* | `habit=No entertainment while eating, hit_habit=False, tracked_days=162, binge_pct=18.52` *(+3 rows)* | sample_size_n, correlation_not_causation |

## Category: `oura_daily_biometrics` (2 cases)

| ID | Profile | Question | Traps | Golden Result | Naive-Trap Result (Diff Verified) | Required Caveats |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| `s1-oura-001` | `eval_000` | How do my readiness and daily steps compare when I'm traveling versus normal days? | DT-5 | `is_travel=False, days=174, avg_readiness=77.8, avg_steps=8529.0` *(+1 rows)* | — | sample_size_n, small_n_warning |
| `s1-oura-002` | `eval_004` | How do my readiness and daily steps look on restored, normal, and stressful days? | DT-5 | `stress_summary=restored, days=67, avg_readiness=84.3, avg_steps=9158.0` *(+2 rows)* | — | sample_size_n |

## Category: `oura_sleep_analytics` (2 cases)

| ID | Profile | Question | Traps | Golden Result | Naive-Trap Result (Diff Verified) | Required Caveats |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| `s1-dt6-001` | `eval_003` | How does meal time consistency affect my sleep quality? | DT-1, DT-5, DT-6 | `consistency_tier=1_consistent_std<=60m, nights=24, avg_7d_std_min=33.2, avg_sleep_hrs=7.19, avg_hrv_ms=56.6, avg_sleep_score=82.1` *(+1 rows)* | `consistency_tier=1_consistent_std<=60m, nights=27, avg_7d_std_min=29.4, avg_sleep_hrs=6.22, avg_hrv_ms=56.9, avg_sleep_score=82.0` *(+1 rows)* | sample_size_n, naps_excluded, correlation_not_causation |
| `s1-dt6-002` | `eval_002` | How do my overnight sleep, HRV, resting heart rate, and skin temperature shift during rest mode or illness compared to normal days? | DT-5, DT-6 | `rest_mode=False, nights=177, avg_sleep_hrs=6.97, avg_hrv_ms=54.1, avg_lowest_hr_bpm=52.5, avg_temp_dev_c=0.01` *(+1 rows)* | `rest_mode=False, nights=200, avg_sleep_hrs=6.23, avg_hrv_ms=54.5, avg_lowest_hr_bpm=53.0, avg_temp_dev_c=0.01` *(+1 rows)* | sample_size_n, small_n_warning, naps_excluded |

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
| `s1-supp-001` | `eval_002` | How has the steroid inhaler usage affected my lung exhalation capacity? Has it improved athletic performance? | DT-1, DT-5 | `phase=1_pre_inhaler, lung_n=7, avg_peak_flow_lpm=391.9, run_n=15, avg_run_pace_sec=403.0, avg_run_rpe=7.93` *(+2 rows)* | `phase=1_pre_inhaler, lung_n=7, avg_peak_flow_lpm=391.9, run_n=22, avg_run_pace_sec=336.7, avg_run_rpe=6.73` *(+2 rows)* | sample_size_n, small_n_warning, correlation_not_causation |
| `s1-lung-001` | `eval_004` | How do my overnight sleep recovery, HRV, and daily readiness compare on days I take magnesium glycinate versus days I skip it? | DT-5, DT-6 | `took_magnesium=False, nights=9, avg_sleep_hrs=6.71, avg_eff_pct=89.9, avg_hrv_ms=51.0, avg_readiness=78.0` *(+1 rows)* | `took_magnesium=False, nights=10, avg_sleep_hrs=6.08, avg_eff_pct=89.1, avg_hrv_ms=51.5, avg_readiness=78.0` *(+1 rows)* | sample_size_n, small_n_warning, naps_excluded, correlation_not_causation |
