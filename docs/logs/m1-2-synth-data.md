# Logbook: M1.2 — Track A Synthetic CSV Generator & Native DuckDB Loader

- **Milestone:** `M1: Stage 1 — Personal Logging Format`
- **Status:** Complete (Synced to finalized RFC 001 + modularized under Google OSS Python coding & testing standards; verified with `ruff`, `mypy`, and `pytest`)
- **Dates:** 2026-12-21 – 2026-12-22
- **Related Issues / PRs:** `#6` (`[M1.2] Track A`), `#5` / `#12` (`RFC 001`, merged), `#15` (Coding Standards, merged), `#13` (`agy/m1-track-a-synth`)

---

## 1. Synopsis

### Goal
Implement Track A (`ml/synth/`) matching the finalized `RFC 001` contract (`#12`) and `AGENTS.md` coding/testing standards (`#15`): a modular, deterministic multi-CSV synthetic generator emitting personal trackers **plus** direct Oura Ring v2 bulk CSV exports with verifiable ground truth at creation time, a native Python 11-table metric `DuckDB` normalizer with 9 case-sensitive ordered `ENUM` types, load-time 1-to-1 Oura workout/HR enrichment, and the read-only `run_sql` sandbox.

### Steps Taken
1. Decomposed the loader into cohesive single-responsibility modules under `ml/synth/`: `schema.py` (verbatim RFC 001 DDL + shared constants), `parsers.py` (CSV readers, scalar parsers, role classifier), `personal_loader.py`, `oura_loader.py` (sleep, daily biometrics outer-join, folded `tags TEXT[]`, and 1-to-1 load-time cardio enrichment), `sql_sandbox.py`, and `duckdb_loader.py` (thin orchestrator re-exporting public APIs).
2. Decomposed the generator into `generator_biometrics.py`, `generator_workouts.py`, `generator_oura_daily.py`, `generator_oura_workouts.py`, and `generator.py` (`ProfileGroundTruth`, `generate_profile`, and CLI entrypoint) enforcing strict `train` (`0..999`) vs. `eval` (`1000..1999`) seed separation.
3. Replaced monolithic multi-assertion tests with single-purpose, fixture-driven `pytest` modules (`conftest.py`, `test_generator.py`, `test_loader.py`, `test_sql_sandbox.py`), including an automated verbatim parity check between `SCHEMA_DDL` and `docs/rfcs/001-stage1-personal-format.md`.
4. Verified zero errors across `ruff check`, `ruff format --check`, `mypy`, `pytest`, and privacy/hygiene gates.

### Outcome & Key Metrics
- **Modularity:** Reduced monolithic `duckdb_loader.py` (1,133 lines) and `generator.py` (885 lines, 703-line `generate_profile`) into 11 cohesive single-responsibility modules (largest module 466 lines; McCabe complexity ≤ 12 enforced by `ruff C90`).
- **Static analysis:** `ruff check .`, `ruff format --check .`, and `mypy --config-file pyproject.toml ml` pass with zero errors.
- **Unit tests:** **40/40 single-purpose tests passing** against real `DuckDB 2.0.1` covering reproducibility, seed isolation, verbatim RFC 001 DDL parity, all 11 tables + 9 case-sensitive `ENUM`s & `CHECK` constraints, graceful no-Oura loading, `DT-1`–`DT-6` planted ground truth, metric conversions, folded multi-day `tags TEXT[]`, zero-fanout 1-to-1 same-day cardio enrichment, and read-only SQL sandbox guardrails.

---

## 2. Technical Details & Reproducibility Log

### Generated Code & Artifacts
- [`requirements-cpu.txt`](../../requirements-cpu.txt) — Minimal CPU dependencies (`duckdb`, `pytest`).
- [`ml/synth/schema.py`](../../ml/synth/schema.py) — Verbatim RFC 001 Section 3 DDL (9 ENUMs + 11 metric tables) and shared constants.
- [`ml/synth/parsers.py`](../../ml/synth/parsers.py) — Scalar parsers, CSV readers, and header-driven file role classifier.
- [`ml/synth/personal_loader.py`](../../ml/synth/personal_loader.py) — Personal tracker normalizers (`habits_daily`, `body_composition`, `body_measurements`, `mental_wellbeing`, `lung_exhalation`, `cardio_sessions`, `strength_sets`, `supplements`, `meals`).
- [`ml/synth/oura_loader.py`](../../ml/synth/oura_loader.py) — Oura v2 `sleep_periods`, outer-joined `daily_biometrics` + folded `tags`, and 1-to-1 load-time cardio enrichment.
- [`ml/synth/sql_sandbox.py`](../../ml/synth/sql_sandbox.py) — Read-only `execute_readonly_sql` sandbox (`RFC 001` Section 5).
- [`ml/synth/duckdb_loader.py`](../../ml/synth/duckdb_loader.py) — Public `load_csv_dir_to_duckdb` orchestrator and re-exports.
- [`ml/synth/generator_biometrics.py`](../../ml/synth/generator_biometrics.py), [`ml/synth/generator_workouts.py`](../../ml/synth/generator_workouts.py), [`ml/synth/generator_oura_daily.py`](../../ml/synth/generator_oura_daily.py), [`ml/synth/generator_oura_workouts.py`](../../ml/synth/generator_oura_workouts.py), & [`ml/synth/generator.py`](../../ml/synth/generator.py) — Modular deterministic synthetic multi-CSV generator.
- [`ml/synth/tests/`](../../ml/synth/tests/) — Single-purpose, fixture-driven `pytest` suite (`conftest.py`, `test_generator.py`, `test_loader.py`, `test_sql_sandbox.py`).

### CLI Commands Executed
```bash
# Set up isolated CPU + dev venv & verify static analysis + tests
python3 -m venv .venv
.venv/bin/pip install -r requirements-cpu.txt -r requirements-dev.txt
.venv/bin/ruff check .
.venv/bin/ruff format --check .
.venv/bin/mypy --config-file pyproject.toml ml
.venv/bin/pytest -v ml/synth/tests

# Example CLI generation of 5 held-out eval profiles (with Oura v2 CSVs)
.venv/bin/python -m ml.synth.generator --out-dir /tmp/synth_eval --split eval --count 5
```

### Roadblocks Hit & Overcome
| Roadblock | Root Cause | Resolution |
| :--- | :--- | :--- |
| Same-day multiple runs risking Cartesian fan-out during Oura workout enrichment | Manual sheets lack `start_datetime`, so a naive `(date, modality)` join on a 2-run day produces 4 rows | Implemented greedy 1-to-1 load-time assignment scoring `(duration_diff, distance_diff)` pairs in `oura_loader.py` and verified zero fan-out in `test_cardio_oura_enrichment_avoids_fanout_on_multirun_day`. |
| Raw `body_measurements.csv` header casing mismatch (`Left calf`, `Right quad`) vs. case-sensitive DuckDB `body_metric_enum` | Raw sheet headers mix title case and lowercase | Added `BODY_METRIC_CANONICAL` lookup in `personal_loader.py` so raw exports normalize cleanly while invalid labels still fail strictly at DuckDB storage validation. |
| Monolithic generator & loader files exceeding modularity budgets (`>800` lines, `703`-line function) | Initial Track A draft preceded PR #15 coding standards | Split loader into 6 modules and generator into 5 modules (largest module 466 lines; McCabe complexity ≤ 12), passing `ruff` + `mypy` cleanly while preserving identical public imports. |

### Pertinent ML / Systems Takeaways
- **Load-time deterministic enrichment beats LLM query-time fuzzy joins:** Computing 1-to-1 Oura workout matching + `[start_datetime, end_datetime]` HR averages during DuckDB load removes a 100k-row time-series table and prevents Cartesian fan-out bugs before the 1.5B–3B model ever writes SQL.
- **Automated DDL-to-RFC parity tests prevent silent contract drift:** Verifying `SCHEMA_DDL` verbatim against `RFC 001` in `pytest` guarantees that native Python evals and eventual browser `DuckDB-Wasm` DDL never diverge silently.
