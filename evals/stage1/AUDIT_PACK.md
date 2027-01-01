# Stage 1 Held-Out Golden Eval — Stratified Critic Audit Pack

- **Source Suite:** `cases`
- **Verified Cases:** `32/32` passed DuckDB execution & naive-trap divergence checks
- **Domain-Trap Coverage:** `DT-1` (16), `DT-2` (9), `DT-3` (4), `DT-4` (15), `DT-5` (32), `DT-6` (18)

Use this table at **Human Gate 2** to audit question quality, statistical framing, and trap coverage across every category.

## Category: `body_measurements` (2 cases)

| ID | Profile | Question | Traps | Golden Result | Naive-Trap Result (Diff Verified) | Required Caveats |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| `s1-bm-001` | `eval_001` | How closely do my waist circumference changes track my scale weight and body fat trends over time? | DT-2, DT-5 | `paired_n=6, waist_delta_cm=-1.14, weight_delta_kg=3.07, fat_delta_kg=1.1, corr_waist_fat=-0.3889` | `paired_n=6, waist_delta_cm=-1.14, weight_delta_kg=2.5, fat_delta_kg=-8.29, corr_waist_fat=0.7396` | sample_size_n, small_n_warning, source_isolated, correlation_not_causation |
| `s1-bm-002` | `eval_003` | Do stretches of sticking to my calorie limit and sleep routine show up in my waist-to-hip ratio over time? | DT-1, DT-4, DT-5 | `n=6, avg_whr=0.8516, corr_cal_whr=0.6069, corr_sleep_whr=0.0178` | `n=7, avg_whr=0.852, corr_cal_whr=0.148, corr_sleep_whr=-0.5115` | sample_size_n, small_n_warning, binary_sleep_proxy, correlation_not_causation |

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
| `s1-empty-001` | `eval_000` | How does my dinner timing affect my overnight sleep quality and HRV? | DT-5, DT-6 | `matched_meal_nights=0, avg_sleep_hrs=None, avg_hrv_ms=None` | — | sample_size_n, small_n_warning, naps_excluded |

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
| `s1-oura-001` | `eval_000` | How does traveling affect my overnight sleep, readiness, daily habits, and stress levels compared to normal days? | DT-4, DT-5, DT-6 | `is_travel=False, days=174, avg_sleep_hrs=6.94, avg_readiness=77.8, avg_stress_min=73.0, cal_habit_pct=56.8` *(+1 rows)* | `is_travel=False, days=196, avg_sleep_hrs=6.22, avg_readiness=77.8, avg_stress_min=72.7, cal_habit_pct=45.9` *(+1 rows)* | sample_size_n, small_n_warning, naps_excluded, correlation_not_causation |
| `s1-oura-002` | `eval_004` | What separates my restored days from stressful days across overnight sleep, HRV, steps, and calorie-limit consistency? | DT-4, DT-5, DT-6 | `stress_summary=restored, days=67, avg_sleep_hrs=7.45, avg_hrv_ms=59.8, avg_steps=9158.0, cal_habit_pct=72.7` *(+2 rows)* | `stress_summary=restored, days=74, avg_sleep_hrs=6.79, avg_hrv_ms=59.9, avg_steps=9254.0, cal_habit_pct=60.8` *(+2 rows)* | sample_size_n, naps_excluded, correlation_not_causation |

## Category: `oura_sleep_analytics` (2 cases)

| ID | Profile | Question | Traps | Golden Result | Naive-Trap Result (Diff Verified) | Required Caveats |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| `s1-dt6-001` | `eval_003` | How does meal time consistency affect my sleep quality? | DT-1, DT-5, DT-6 | `consistency_tier=1_consistent_std<=60m, nights=24, avg_7d_std_min=33.2, avg_sleep_hrs=7.19, avg_hrv_ms=56.6, avg_sleep_score=82.1` *(+1 rows)* | `consistency_tier=1_consistent_std<=60m, nights=27, avg_7d_std_min=29.4, avg_sleep_hrs=6.22, avg_hrv_ms=56.9, avg_sleep_score=82.0` *(+1 rows)* | sample_size_n, naps_excluded, correlation_not_causation |
| `s1-dt6-002` | `eval_002` | How do my overnight sleep, HRV, resting heart rate, and skin temperature shift during rest mode or illness compared to normal days? | DT-5, DT-6 | `rest_mode=False, nights=177, avg_sleep_hrs=6.97, avg_hrv_ms=54.1, avg_lowest_hr_bpm=52.5, avg_temp_dev_c=0.01` *(+1 rows)* | `rest_mode=False, nights=200, avg_sleep_hrs=6.23, avg_hrv_ms=54.5, avg_lowest_hr_bpm=53.0, avg_temp_dev_c=0.01` *(+1 rows)* | sample_size_n, small_n_warning, naps_excluded |

## Category: `qualitative_context` (2 cases)

| ID | Profile | Question | Traps | Golden Result | Naive-Trap Result (Diff Verified) | Required Caveats |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| `s1-notes-001` | `eval_000` | When my weigh-in notes mention binge eating or poor sleep, how much higher is my weight and how much worse was my sleep and binge rate over the prior two weeks? | DT-1, DT-2, DT-4, DT-5, DT-6 | `flagged_note=False, weighins=10, avg_mass_kg=82.16, avg_prior_14d_sleep_hrs=7.02, avg_prior_14d_binge_pct=15.3` *(+1 rows)* | `flagged_note=False, weighins=12, avg_mass_kg=82.15, avg_prior_14d_sleep_hrs=6.83, avg_prior_14d_binge_pct=16.7` *(+1 rows)* | sample_size_n, small_n_warning, source_isolated, naps_excluded, correlation_not_causation |
| `s1-notes-002` | `eval_001` | On days when my food noise control is solid — at least 'Missed it once or twice' or better — how do my overnight sleep, HRV, and binge-eating rate compare to harder days? | DT-4, DT-5, DT-6 | `solid_food_noise=False, days=9, avg_sleep_hrs=6.43, avg_hrv_ms=47.9, binge_pct=100.0` *(+1 rows)* | `solid_food_noise=False, days=12, avg_sleep_hrs=6.79, avg_hrv_ms=58.3, binge_pct=0.0` *(+1 rows)* | sample_size_n, small_n_warning, naps_excluded, correlation_not_causation |

## Category: `strength_volume_progression` (4 cases)

| ID | Profile | Question | Traps | Golden Result | Naive-Trap Result (Diff Verified) | Required Caveats |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| `s1-dt3-001` | `eval_000` | How does my weekly completed strength volume compare to my weekly average sleep and readiness across my training block? | DT-3, DT-5, DT-6 | `week_num=7, completed_vol_kg=7182.0, avg_sleep_hrs=6.09, avg_readiness=71.0` *(+3 rows)* | `week_num=7, completed_vol_kg=7182.0, avg_sleep_hrs=4.71, avg_readiness=70.3` *(+3 rows)* | sample_size_n, small_n_warning, skipped_excluded, naps_excluded, correlation_not_causation |
| `s1-dt3-002` | `eval_001` | How have my lower-body lifting volume and effort efficiency relative to estimated max capacity progressed week to week, and did any workout interruptions show up in my notes? | DT-3, DT-5 | `week_num=7, date=2026-11-04, completed_vol_kg=2394.0, pct_of_max_rpe_cap=89.4, avg_rpe=7.58, notes=` *(+2 rows)* | `week_num=7, date=2026-11-04, completed_vol_kg=2394.0, pct_of_max_rpe_cap=89.4, avg_rpe=7.58, notes=` *(+3 rows)* | sample_size_n, small_n_warning, skipped_excluded |
| `s1-dt3-003` | `eval_002` | During weeks when I skip planned strength sessions, are my sleep consistency, readiness, or daily stress noticeably worse compared to weeks I finish all sessions? | DT-3, DT-4, DT-5 | `had_skipped_sessions=False, weeks=2, avg_readiness=76.0, avg_stress_min=78.1, sleep_habit_pct=33.3` *(+1 rows)* | `had_skipped_sessions=False, weeks=4, avg_readiness=78.6, avg_stress_min=68.9, sleep_habit_pct=44.4` | sample_size_n, small_n_warning, skipped_excluded, binary_sleep_proxy, correlation_not_causation |
| `s1-dt3-004` | `eval_003` | How do my completed workout volume and perceived effort compare across strength routines alongside my prior-week sleep and pre-workout readiness? | DT-1, DT-3, DT-5, DT-6 | `routine=full_body, sessions=2, avg_vol_kg=3015.0, avg_rpe=7.0, avg_prior_7d_sleep_hrs=6.93, avg_readiness=84.0` *(+2 rows)* | `routine=full_body, sessions=4, avg_vol_kg=3417.0, avg_rpe=7.0, avg_prior_7d_sleep_hrs=6.23, avg_readiness=84.0` *(+2 rows)* | sample_size_n, small_n_warning, skipped_excluded, naps_excluded, correlation_not_causation |

## Category: `supplements_and_biomarkers` (2 cases)

| ID | Profile | Question | Traps | Golden Result | Naive-Trap Result (Diff Verified) | Required Caveats |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| `s1-supp-001` | `eval_002` | How has the steroid inhaler usage affected my lung exhalation capacity? Has it improved athletic performance? | DT-1, DT-5 | `phase=1_pre_inhaler, lung_n=7, avg_peak_flow_lpm=391.9, run_n=15, avg_run_pace_sec=403.0, avg_run_rpe=7.93` *(+2 rows)* | `phase=1_pre_inhaler, lung_n=7, avg_peak_flow_lpm=391.9, run_n=22, avg_run_pace_sec=336.7, avg_run_rpe=6.73` *(+2 rows)* | sample_size_n, small_n_warning, correlation_not_causation |
| `s1-lung-001` | `eval_004` | How do my overnight sleep recovery, HRV, and daily readiness compare on days I take magnesium glycinate versus days I skip it? | DT-5, DT-6 | `took_magnesium=False, nights=9, avg_sleep_hrs=6.71, avg_eff_pct=89.9, avg_hrv_ms=51.0, avg_readiness=78.0` *(+1 rows)* | `took_magnesium=False, nights=10, avg_sleep_hrs=6.08, avg_eff_pct=89.1, avg_hrv_ms=51.5, avg_readiness=78.0` *(+1 rows)* | sample_size_n, small_n_warning, naps_excluded, correlation_not_causation |
