# Logbook: M1.3 — Track B & Track C Non-GPU Eval Verifier, Seed Suite & Headless Runner

- **Milestone:** `M1: Stage 1 — Personal Logging Format`
- **Status:** Non-GPU Harness Complete (Synced to finalized RFC 001 + Oura v2 and refactored under PR #15 Google OSS coding & testing standards; awaiting bare-metal Linux RX 6800 to expand seed evals via Family A and run live 1.5B–4B Ollama baselines)
- **Dates:** 2026-12-21 – 2026-12-22
- **Related Issues / PRs:** `#7` (`[M1.3] Track B`), `#8` (`[M1.4] Track C`), `#12` (`RFC 001`, merged), `#15` (Coding Standards, merged), `#14` (`agy/m1-track-bc-eval-harness`)

---

## 1. Synopsis

### Goal
Build, sync to finalized `RFC 001` (9 ENUMs + 11 metric tables + Oura v2 + `DT-1`–`DT-6`), and unit-test all non-GPU components of **Track B (`evals/stage1/`)** and **Track C (`ml/eval/`)** under our `AGENTS.md` coding and testing standards (`ruff`, `mypy`, modularity budgets, single-purpose tests) so expanding the held-out golden suite (`#7`) and running off-the-shelf 1.5B–4B baselines (`#8`) are single CLI commands on bare-metal Linux.

### Steps Taken
1. Synced and expanded `evals/stage1/seed_golden.jsonl` to **32 verified held-out cases** across `eval_000`–`eval_004` (`seeds 1000..1004`), covering all 11 metric tables, all 6 Domain Traps (`DT-1`–`DT-6`), Oura v2 (`sleep_periods` naps vs. `long_sleep`, `daily_biometrics` folded `tags TEXT[]` + `rest_mode`, Oura-enriched `cardio_sessions`), retired-habit `tracking_end_date`, and explicit DuckDB `::wellbeing_level_enum` casts.
2. Refactored `evals/stage1/verify_evals.py`, `evals/stage1/build_audit_pack.py`, and `evals/stage1/draft_evals_local.py` into small single-purpose functions with Google-style docstrings and strict `mypy` annotations, and regenerated `evals/stage1/AUDIT_PACK.md`.
3. Updated and refactored `ml/eval/runner.py`, `ml/eval/taxonomy.py` (tracking `DT-1`–`DT-4` + `DT-6` SQL traps and `DT-5` missing caveats), and `ml/eval/regression_diff.py` to match the finalized `RFC 001` schema and `naps_excluded` caveat checks.
4. Replaced monolithic test checks with single-purpose, fixture-driven `pytest` modules (`ml/eval/tests/conftest.py`, `test_verify_and_audit.py`, `test_runner_and_reports.py`).

### Outcome & Key Metrics
- **32/32 seed golden cases verified** with `verify_evals.py` (`0` failures; 100% of `naive_trap_sql` queries measurably diverge from `golden_sql`).
- **`runner.py --mode oracle`:** `100.0%` Exec Accuracy, `100.0%` Domain-Trap Pass Rate, `100.0%` Overall Pass Rate.
- **`runner.py --mode naive-trap`:** `exec_acc=37.5%`, `trap_pass=0.0%`, `overall=9.4%` — caught `100%` of `DT-1`–`DT-6` traps and bucketed them cleanly in `taxonomy.py`.
- **Static analysis:** `ruff check .`, `ruff format --check .`, and `mypy --config-file pyproject.toml ml evals` pass with zero errors.
- **Browser UI (`#10` Track E) intentionally held** pending the Go/No-Go Plausibility Gate after running live 1.5B–4B Ollama models on bare-metal Linux.

---

## 2. Technical Details & Reproducibility Log

### Generated Code & Artifacts
- [`evals/stage1/seed_golden.jsonl`](../../evals/stage1/seed_golden.jsonl) — 32 verified seed golden eval questions across `eval_000`–`eval_004`.
- [`evals/stage1/verify_evals.py`](../../evals/stage1/verify_evals.py) — Deterministic DuckDB Critic Verifier.
- [`evals/stage1/build_audit_pack.py`](../../evals/stage1/build_audit_pack.py) & [`evals/stage1/AUDIT_PACK.md`](../../evals/stage1/AUDIT_PACK.md) — Stratified Critic Audit Pack for Human Gate 2.
- [`evals/stage1/draft_evals_local.py`](../../evals/stage1/draft_evals_local.py) — Local Ollama Family A eval expansion script (for bare-metal Linux).
- [`ml/eval/runner.py`](../../ml/eval/runner.py) — Headless eval runner (`oracle`, `naive-trap`, `ollama`).
- [`ml/eval/taxonomy.py`](../../ml/eval/taxonomy.py) — Failure Taxonomy Report generator (`DT-1`–`DT-6`).
- [`ml/eval/regression_diff.py`](../../ml/eval/regression_diff.py) — Side-by-Side Regression Diff generator.
- [`ml/eval/tests/`](../../ml/eval/tests/) — Single-purpose, fixture-driven `pytest` suite (`conftest.py`, `test_verify_and_audit.py`, `test_runner_and_reports.py`).

### CLI Commands Executed
```bash
# Static analysis checks
.venv/bin/ruff check .
.venv/bin/ruff format --check .
.venv/bin/mypy --config-file pyproject.toml ml evals

# Verify 32 seed golden eval cases & regenerate Stratified Critic Audit Pack
.venv/bin/python -m evals.stage1.verify_evals evals/stage1/seed_golden.jsonl
.venv/bin/python -m evals.stage1.build_audit_pack evals/stage1/seed_golden.jsonl --out evals/stage1/AUDIT_PACK.md

# Run Track B & Track C single-purpose pytest suite
.venv/bin/pytest -v ml/eval/tests
```

#### Next GPU Commands Once Booted on Bare-Metal Linux
```bash
# 1. Expand held-out golden eval suite via local Family A (e.g., phi4:14b)
.venv/bin/python -m evals.stage1.draft_evals_local --model phi4:14b --target-total 180

# 2. Run headless 1.5B-4B baseline evals & generate Failure Taxonomy Report (Go/No-Go Gate)
.venv/bin/python -m ml.eval.runner --mode ollama --model qwen2.5-coder:3b --out /tmp/base_3b.json
.venv/bin/python -m ml.eval.taxonomy /tmp/base_3b.json --out /tmp/base_3b_taxonomy.md
```

### Roadblocks Hit & Overcome
| Roadblock | Root Cause | Resolution |
| :--- | :--- | :--- |
| Avoiding merge conflicts with open Track A PR (`#13`) | Both Track A (`ml/synth/`) and Track C (`ml/eval/`) live under `ml/` | Omitted `ml/__init__.py` from Track B/C PR so file sets across PR #13 and PR #14 remain 100% disjoint. |
| Schema drift between pre-Oura PR #14 draft and finalized `RFC 001` (`#12`) | Column renames (`habit`, `value_cm`, `dose_mg`, `volume_kg`) plus Oura v2 tables (`sleep_periods`, `daily_biometrics`) and `DT-5`/`DT-6` renumbering | Re-synced all 32 golden + naive-trap queries, updated `taxonomy.py` & `runner.py` prompts/caveats, and verified 32/32 execution + trap divergence against Track A's refactored `ml/synth/`. |

### Pertinent ML / Systems Takeaways
- **Verify the eval harness before testing any model:** Running `--mode oracle` (must hit 100%) and `--mode naive-trap` (must fail every trapped case across `DT-1`–`DT-6`) proves that the evaluation metric has zero broken SQL, zero flaky float comparisons, and genuine discriminative power before burning a single GPU cycle.
- **Explicit ENUM cast trap in DuckDB:** Without `::wellbeing_level_enum`, `food_noise >= 'Missed it once or twice'` falls back to alphabetical `VARCHAR` ordering—dropping `'Always'` and including `'None'` (`s1-notes-002` catches this deterministically).
