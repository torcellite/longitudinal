# Stage 1 Held-Out Golden Eval — Stratified Critic Audit Pack

- **Source Suite:** `golden_v1.jsonl`
- **Verified Cases:** `180/180` passed DuckDB execution & naive-trap divergence checks
- **Domain-Trap Coverage:** `DT-1` (70), `DT-2` (38), `DT-3` (16), `DT-4` (84), `DT-5` (180), `DT-6` (113)

Use this table at **Human Gate 2** to audit question quality, statistical framing, and trap coverage across every category.

## Category: `body_measurements` (18 cases)

| ID | Profile | Question | Traps | Golden Result | Naive-Trap Result (Diff Verified) | Required Caveats |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| `s1-bm-001` | `eval_001` | How closely do my waist circumference changes track my scale weight and body fat trends over time? | DT-2, DT-5 | `paired_n=6, waist_delta_cm=-1.14, weight_delta_kg=3.07, fat_delta_kg=1.1, corr_waist_fat=-0.3889` | `paired_n=6, waist_delta_cm=-1.14, weight_delta_kg=2.5, fat_delta_kg=-8.29, corr_waist_fat=0.7396` | sample_size_n, small_n_warning, source_isolated, correlation_not_causation |
| `s1-fa-021` | `eval_005` | Does being more active lately, like taking daily steps and moving around, have any impact on whether my waist size has changed? | DT-1, DT-4, DT-5 | `n=6, avg_waist_cm=95.27, avg_steps_28d=9027.0, corr_walk_waist=0.2735` | `n=7, avg_waist_cm=95.32, avg_steps_28d=8978.0, corr_walk_waist=-0.0252` | sample_size_n, small_n_warning, correlation_not_causation |
| `s1-fa-118` | `eval_004` | Have my leg measurements changed at all with how regularly I've been hitting the gym for strength training lately? | DT-1, DT-4, DT-5 | `n=7, avg_lower_cm=50.69, avg_lift_pct=42.6, corr_lift_lower=0.0658` | `n=7, avg_lower_cm=50.69, avg_lift_pct=57.1, corr_lift_lower=-0.2927` | sample_size_n, small_n_warning, correlation_not_causation |

## Category: `cardio_analytics` (16 cases)

| ID | Profile | Question | Traps | Golden Result | Naive-Trap Result (Diff Verified) | Required Caveats |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| `s1-cardio-001` | `eval_002` | How long do I need to consistently sleep to see improvement in athletic performance? | DT-1, DT-5, DT-6 | `window_days=3, runs=31, corr_sleep_pace=-0.5089, corr_sleep_rpe=-0.3289` *(+3 rows)* | `window_days=0, runs=40, corr_sleep_pace=0.0028, corr_sleep_rpe=-0.1299` | sample_size_n, naps_excluded, correlation_not_causation |
| `s1-fa-049` | `eval_003` | What's the ideal amount of sleep I should aim for to enhance my athletic performance? | DT-1, DT-5, DT-6 | `window_days=3, runs=31, corr_sleep_pace=-0.4612, corr_sleep_rpe=-0.3944` *(+3 rows)* | `window_days=0, runs=40, corr_sleep_pace=0.0171, corr_sleep_rpe=-0.0916` | sample_size_n, small_n_warning, naps_excluded, correlation_not_causation |
| `s1-fa-098` | `eval_002` | How do my heart rate, calories burned while exercising, perceived exertion, and morning recovery compare across my running, cycling, and jump-rope workouts? | DT-5, DT-6 | `modality=running, sessions=29, avg_rpe=7.79, avg_hr_bpm=153.1, avg_active_kcal=419.0, next_sleep_hrs=6.92` *(+2 rows)* | `modality=running, sessions=29, avg_rpe=7.79, avg_hr_bpm=153.1, avg_active_kcal=419.0, next_sleep_hrs=6.92` *(+2 rows)* | sample_size_n, small_n_warning, naps_excluded, correlation_not_causation |

## Category: `cross_sheet_lagged_correlation` (18 cases)

| ID | Profile | Question | Traps | Golden Result | Naive-Trap Result (Diff Verified) | Required Caveats |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| `s1-dt1-001` | `eval_000` | How does sleep affect my weight? | DT-1, DT-2, DT-5, DT-6 | `window_days=14, n=19, corr_r=-0.9493` *(+2 rows)* | `n=23, corr_r=0.0044` | sample_size_n, source_isolated, naps_excluded, correlation_not_causation |
| `s1-fa-045` | `eval_006` | When I try to stay within my calorie goal, does it appear to reduce the fat in my body? | DT-1, DT-2, DT-4, DT-5 | `window_days=14, n=6, corr_r=0.8958` *(+2 rows)* | `n=7, corr_r=-0.354` | sample_size_n, small_n_warning, source_isolated, correlation_not_causation |
| `s1-fa-094` | `eval_007` | How does sticking to a regular sleep schedule impact how ready and alert I feel each day? | DT-1, DT-4, DT-5 | `window_days=7, n=142, corr_r=0.7584` *(+2 rows)* | `n=180, corr_r=0.3309` | sample_size_n, small_n_warning, binary_sleep_proxy, correlation_not_causation |

## Category: `device_isolation` (16 cases)

| ID | Profile | Question | Traps | Golden Result | Naive-Trap Result (Diff Verified) | Required Caveats |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| `s1-dt2-001` | `eval_004` | How long do I need to consistently sleep to see improvement in body composition? | DT-1, DT-2, DT-5, DT-6 | `window_days=7, n=19, corr_weight=-0.8158, corr_fat=-0.8586` *(+3 rows)* | `window_days=0, n=23, corr_weight=-0.3221, corr_fat=-0.0087` | sample_size_n, source_isolated, naps_excluded, correlation_not_causation |
| `s1-fa-053` | `eval_007` | What's the right amount of sleep I should aim for to notice changes in how my body composition looks? | DT-1, DT-2, DT-5, DT-6 | `window_days=7, n=19, corr_weight=-0.8273, corr_fat=-0.7103` *(+3 rows)* | `window_days=0, n=23, corr_weight=0.1038, corr_fat=0.1377` | sample_size_n, small_n_warning, source_isolated, naps_excluded, correlation_not_causation |
| `s1-fa-102` | `eval_005` | Can sticking to a regular sleep pattern influence the way my body's muscle-to-fat ratio and calorie-burning ability change over time? | DT-1, DT-2, DT-4, DT-5 | `n=19, avg_lean_to_fat=2.712, avg_rmr=1617.7, corr_sleep_ratio=-0.2428, corr_sleep_rmr=-0.9508` | `n=21, avg_lean_to_fat=2.598, avg_rmr=1598.8, corr_sleep_ratio=0.1894, corr_sleep_rmr=0.0267` | sample_size_n, source_isolated, binary_sleep_proxy, correlation_not_causation |

## Category: `empty_table_handling` (4 cases)

| ID | Profile | Question | Traps | Golden Result | Naive-Trap Result (Diff Verified) | Required Caveats |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| `s1-empty-001` | `eval_000` | How does my dinner timing affect my overnight sleep quality and HRV? | DT-5, DT-6 | `matched_meal_nights=0, avg_sleep_hrs=None, avg_hrv_ms=None` | — | sample_size_n, small_n_warning, naps_excluded |
| `s1-empty-003` | `eval_006` | Are late afternoon snacks linked to higher binge-eating rates or worse overnight HRV? | DT-5, DT-6 | `matched_snack_days=0, avg_hrv_ms=None` | — | sample_size_n, small_n_warning, naps_excluded |
| `s1-fa-001` | `eval_004` | Does the time I have my dinner impact how well I sleep at night and my heart rate variability? | DT-5, DT-6 | `matched_meal_nights=0, avg_sleep_hrs=None, avg_hrv_ms=None` | — | sample_size_n, small_n_warning, naps_excluded |

## Category: `habit_adherence` (16 cases)

| ID | Profile | Question | Traps | Golden Result | Naive-Trap Result (Diff Verified) | Required Caveats |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| `s1-dt4-001` | `eval_000` | What are the most common conditions for a good night's sleep? | DT-4, DT-5, DT-6 | `habit=Slept @ 11:30 PM (15 min buffer), good_n=43, pct_on_good_sleep=74.4, pct_on_other_sleep=46.1, lift_pp=28.3` *(+4 rows)* | `habit=Slept @ 11:30 PM (15 min buffer), good_n=57, pct_on_good_sleep=56.1, pct_on_other_sleep=37.7, lift_pp=18.5` *(+4 rows)* | sample_size_n, naps_excluded, correlation_not_causation |
| `s1-fa-057` | `eval_001` | What are the typical things that lead to waking up feeling well-rested? | DT-4, DT-5, DT-6 | `habit=Slept @ 11:30 PM (15 min buffer), good_n=48, pct_on_good_sleep=81.3, pct_on_other_sleep=37.1, lift_pp=44.1` *(+4 rows)* | `habit=Slept @ 11:30 PM (15 min buffer), good_n=60, pct_on_good_sleep=65.0, pct_on_other_sleep=30.1, lift_pp=34.9` *(+4 rows)* | sample_size_n, naps_excluded, correlation_not_causation |
| `s1-fa-106` | `eval_003` | Does skipping sleep affect my chances of overeating, and does paying more attention to what I'm eating help me avoid that? | DT-4, DT-5 | `habit=No entertainment while eating, hit_habit=False, tracked_days=22, binge_pct=9.09` *(+3 rows)* | `habit=No entertainment while eating, hit_habit=False, tracked_days=167, binge_pct=13.17` *(+3 rows)* | sample_size_n, small_n_warning, correlation_not_causation |

## Category: `oura_daily_biometrics` (19 cases)

| ID | Profile | Question | Traps | Golden Result | Naive-Trap Result (Diff Verified) | Required Caveats |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| `s1-oura-001` | `eval_000` | How does traveling affect my overnight sleep, readiness, daily habits, and stress levels compared to normal days? | DT-4, DT-5, DT-6 | `is_travel=False, days=174, avg_sleep_hrs=6.94, avg_readiness=77.8, avg_stress_min=73.0, cal_habit_pct=56.8` *(+1 rows)* | `is_travel=False, days=196, avg_sleep_hrs=6.22, avg_readiness=77.8, avg_stress_min=72.7, cal_habit_pct=45.9` *(+1 rows)* | sample_size_n, small_n_warning, naps_excluded, correlation_not_causation |
| `s1-fa-027` | `eval_004` | How does my sleep quality, stress recovery time, and daily stress minutes vary on the days I choose not to scroll through endless news versus when I do? | DT-4, DT-5, DT-6 | `doomscrolled=False, days=131, avg_stress_min=73.8, avg_recovery_min=76.8, avg_sleep_hrs=7.03, avg_readiness=79.1` *(+1 rows)* | `doomscrolled=False, days=166, avg_stress_min=74.9, avg_recovery_min=74.4, avg_sleep_hrs=6.19, avg_readiness=78.4` *(+1 rows)* | sample_size_n, naps_excluded, correlation_not_causation |
| `s1-fa-115` | `eval_005` | On days when I stop doomscrolling versus when I don't, how do my stress levels, recovery time, and sleep quality differ? | DT-4, DT-5, DT-6 | `doomscrolled=False, days=130, avg_stress_min=71.8, avg_recovery_min=73.2, avg_sleep_hrs=6.98, avg_readiness=77.9` *(+1 rows)* | `doomscrolled=False, days=164, avg_stress_min=73.0, avg_recovery_min=71.5, avg_sleep_hrs=6.17, avg_readiness=77.3` *(+1 rows)* | sample_size_n, naps_excluded, correlation_not_causation |

## Category: `oura_sleep_analytics` (20 cases)

| ID | Profile | Question | Traps | Golden Result | Naive-Trap Result (Diff Verified) | Required Caveats |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| `s1-dt6-001` | `eval_003` | How does meal time consistency affect my sleep quality? | DT-1, DT-5, DT-6 | `consistency_tier=1_consistent_std<=60m, nights=24, avg_7d_std_min=33.2, avg_sleep_hrs=7.19, avg_hrv_ms=56.6, avg_sleep_score=82.1` *(+1 rows)* | `consistency_tier=1_consistent_std<=60m, nights=27, avg_7d_std_min=29.4, avg_sleep_hrs=6.22, avg_hrv_ms=56.9, avg_sleep_score=82.0` *(+1 rows)* | sample_size_n, naps_excluded, correlation_not_causation |
| `s1-fa-074` | `eval_007` | Does sticking to a regular eating schedule help me sleep better? | DT-1, DT-5, DT-6 | `consistency_tier=1_consistent_std<=60m, nights=17, avg_7d_std_min=26.8, avg_sleep_hrs=7.33, avg_hrv_ms=56.2, avg_sleep_score=82.9` *(+1 rows)* | `consistency_tier=1_consistent_std<=60m, nights=22, avg_7d_std_min=26.7, avg_sleep_hrs=6.1, avg_hrv_ms=57.2, avg_sleep_score=83.1` *(+1 rows)* | sample_size_n, naps_excluded, correlation_not_causation |
| `s1-fa-123` | `eval_004` | On nights when I manage to be in bed by 11:30 PM compared to those when I stay up late, how do the length of my sleep, frequency of waking up, and my lowest heart rate during the night compare? | DT-4, DT-5, DT-6 | `hit_bedtime=False, nights=71, avg_sleep_hrs=6.6, avg_restless=19.8, avg_lowest_hr=53.7, avg_hrv_ms=49.2` *(+1 rows)* | `hit_bedtime=False, nights=120, avg_sleep_hrs=5.97, avg_restless=17.3, avg_lowest_hr=53.9, avg_hrv_ms=51.0` *(+1 rows)* | sample_size_n, naps_excluded, correlation_not_causation |

## Category: `qualitative_context` (20 cases)

| ID | Profile | Question | Traps | Golden Result | Naive-Trap Result (Diff Verified) | Required Caveats |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| `s1-notes-001` | `eval_000` | When my weigh-in notes mention binge eating or poor sleep, how much higher is my weight and how much worse was my sleep and binge rate over the prior two weeks? | DT-1, DT-2, DT-4, DT-5, DT-6 | `flagged_note=False, weighins=10, avg_mass_kg=82.16, avg_prior_14d_sleep_hrs=7.02, avg_prior_14d_binge_pct=15.3` *(+1 rows)* | `flagged_note=False, weighins=12, avg_mass_kg=82.15, avg_prior_14d_sleep_hrs=6.83, avg_prior_14d_binge_pct=16.7` *(+1 rows)* | sample_size_n, small_n_warning, source_isolated, naps_excluded, correlation_not_causation |
| `s1-fa-079` | `eval_006` | When I mention having overeaten or slept poorly in my notes, how much has my weight changed and what was the difference in my sleep quality and eating habits during the previous two weeks? | DT-1, DT-2, DT-4, DT-5, DT-6 | `flagged_note=False, weighins=3, avg_mass_kg=87.18, avg_prior_14d_sleep_hrs=7.06, avg_prior_14d_binge_pct=15.6` *(+1 rows)* | `flagged_note=False, weighins=4, avg_mass_kg=87.11, avg_prior_14d_sleep_hrs=6.08, avg_prior_14d_binge_pct=25.0` *(+1 rows)* | sample_size_n, small_n_warning, source_isolated, naps_excluded, correlation_not_causation |
| `s1-fa-128` | `eval_001` | On days when I feel super focused versus less focused, how do my sleep from the past week, daily stress, and adherence to screen-time limits compare? | DT-1, DT-4, DT-5, DT-6 | `top_focus=False, days=15, avg_7d_sleep_hrs=6.48, avg_stress_min=81.8, avg_7d_screen_pct=52.5` *(+1 rows)* | `top_focus=False, days=15, avg_7d_sleep_hrs=5.79, avg_stress_min=81.8, avg_7d_screen_pct=46.7` *(+1 rows)* | sample_size_n, naps_excluded, correlation_not_causation |

## Category: `strength_volume_progression` (16 cases)

| ID | Profile | Question | Traps | Golden Result | Naive-Trap Result (Diff Verified) | Required Caveats |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| `s1-dt3-001` | `eval_000` | How does my weekly completed strength volume compare to my weekly average sleep and readiness across my training block? | DT-3, DT-5, DT-6 | `week_num=7, completed_vol_kg=7182.0, avg_sleep_hrs=6.09, avg_readiness=71.0` *(+3 rows)* | `week_num=7, completed_vol_kg=7182.0, avg_sleep_hrs=4.71, avg_readiness=70.3` *(+3 rows)* | sample_size_n, small_n_warning, skipped_excluded, naps_excluded, correlation_not_causation |
| `s1-fa-061` | `eval_006` | In terms of my weekly fitness routine, how do the weights I've been lifting compare with my sleep patterns and overall feeling of readiness during this training phase? | DT-3, DT-5, DT-6 | `week_num=7, completed_vol_kg=7182.0, avg_sleep_hrs=6.91, avg_readiness=78.7` *(+3 rows)* | `week_num=7, completed_vol_kg=7182.0, avg_sleep_hrs=5.34, avg_readiness=79.3` *(+3 rows)* | sample_size_n, skipped_excluded, naps_excluded, correlation_not_causation |
| `s1-fa-110` | `eval_007` | How does the amount of exercise and effort I put into my weightlifting sessions relate to how well I slept in the past week and how ready I felt before hitting the gym? | DT-1, DT-3, DT-5, DT-6 | `routine=full_body, sessions=2, avg_vol_kg=3015.0, avg_rpe=7.08, avg_prior_7d_sleep_hrs=6.49, avg_readiness=68.5` *(+2 rows)* | `routine=full_body, sessions=4, avg_vol_kg=3417.0, avg_rpe=7.08, avg_prior_7d_sleep_hrs=5.81, avg_readiness=68.5` *(+2 rows)* | sample_size_n, small_n_warning, skipped_excluded, naps_excluded, correlation_not_causation |

## Category: `supplements_and_biomarkers` (17 cases)

| ID | Profile | Question | Traps | Golden Result | Naive-Trap Result (Diff Verified) | Required Caveats |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| `s1-supp-001` | `eval_002` | How has the steroid inhaler usage affected my lung exhalation capacity? Has it improved athletic performance? | DT-1, DT-5 | `phase=1_pre_inhaler, lung_n=7, avg_peak_flow_lpm=391.9, run_n=15, avg_run_pace_sec=403.0, avg_run_rpe=7.93` *(+2 rows)* | `phase=1_pre_inhaler, lung_n=7, avg_peak_flow_lpm=391.9, run_n=22, avg_run_pace_sec=336.7, avg_run_rpe=6.73` *(+2 rows)* | sample_size_n, small_n_warning, correlation_not_causation |
| `s1-fa-041` | `eval_002` | How have my body composition and overall weight changed since I began taking creatine? | DT-2, DT-5 | `post_creatine=False, weighins=6, avg_mass_kg=84.97, avg_lean_kg=62.07, avg_fat_kg=22.9` *(+1 rows)* | `post_creatine=False, weighins=7, avg_mass_kg=84.97, avg_lean_kg=60.42, avg_fat_kg=24.19` *(+1 rows)* | sample_size_n, small_n_warning, source_isolated, correlation_not_causation |
| `s1-fa-130` | `eval_003` | Since I've started using my inhaler for asthma, have I noticed any changes in how well I can breathe out or if it's helped improve my performance in sports? | DT-1, DT-5 | `phase=1_pre_inhaler, lung_n=7, avg_peak_flow_lpm=392.3, run_n=15, avg_run_pace_sec=405.1, avg_run_rpe=7.8` *(+2 rows)* | `phase=1_pre_inhaler, lung_n=7, avg_peak_flow_lpm=392.3, run_n=22, avg_run_pace_sec=341.4, avg_run_rpe=7.14` *(+2 rows)* | sample_size_n, small_n_warning, correlation_not_causation |
