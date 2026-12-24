# Logbook: M1.2 — Track A Synthetic CSV Generator & Native DuckDB Loader

- **Milestone:** `M1: Stage 1 — Personal Logging Format`
- **Status:** Complete (Synced to finalized RFC 001 + delivered in 12 cohesive `<= 500`-line PRs under Google OSS Python coding & testing standards; verified with `ruff`, `mypy`, and `pytest`)
- **Dates:** 2026-12-21 – 2026-12-23
- **Related Issues / PRs:** `#6` (`[M1.2] Track A`), `#5` / `#12` (`RFC 001`, merged), `#15` (Coding Standards, merged), `#16`–`#27` (Track A split PRs A1–A11)

---

## 1. Synopsis

### Goal
Implement Track A (`ml/synth/`) matching the finalized `RFC 001` contract (`#12`) and `AGENTS.md` coding/testing standards (`#15`): a modular, deterministic multi-CSV synthetic generator emitting personal trackers **plus** direct Oura Ring v2 bulk CSV exports with verifiable ground truth at creation time, a native Python 11-table metric `DuckDB` normalizer with 9 case-sensitive ordered `ENUM` types, load-time 1-to-1 Oura workout/HR enrichment, and the read-only `run_sql` sandbox.

### Steps Taken
1. **Loader Half (PRs `#16`–`#21`):** Built 7 single-responsibility loader modules — `schema.py` (verbatim RFC 001 DDL + shared constants), `sql_sandbox.py` (read-only SQL validator & JSON envelope), `parsers.py` (CSV readers, scalar parsers, role classifier), `personal_loader.py`, `workout_loader.py` (cardio + merged 5-row strength), `oura_loader.py` (sleep, outer-joined daily biometrics, folded `tags TEXT[]`, 1-to-1 load-time cardio enrichment), and `duckdb_loader.py` (thin orchestrator re-exporting public APIs).
2. **Generator Half (PRs `#22`–`#26`):** Built 6 single-responsibility generator modules — `generator_habits_and_body.py`, `generator_workouts.py`, `generator_oura_daily.py`, `generator_oura_sessions.py`, `generator_daily_logs.py`, and `generator.py` (`ProfileGroundTruth`, `generate_profile`, and CLI entrypoint) enforcing strict `train` (`0..999`) vs. `eval` (`1000..1999`) seed separation.
3. **End-to-End Integration & Verification (PR `#27`):** Added shared `conftest.py` DuckDB fixtures and 21 single-purpose end-to-end roundtrip tests verifying `DT-1`–`DT-6` planted correlations, unit conversions, multi-day/overlapping tag expansion, rest-mode expansion, zero-fanout multi-run HR enrichment, and graceful no-Oura loading.

### Outcome & Key Metrics
- **Modularity & Reviewability:** Delivered across 12 independently tested PRs (each `<= 500` diff lines, every module `<= 380` lines, every function `<= 60` lines, McCabe complexity `<= 12`).
- **Static analysis:** `ruff check .`, `ruff format --check .`, and `mypy --config-file pyproject.toml ml` pass with zero errors across 30 source files.
- **Test coverage:** **162 single-purpose tests passing** against real `DuckDB 2.0.1` (`141` unit tests across loaders, parsers, sandbox, and generators + `21` end-to-end generator-to-DuckDB roundtrip tests).

---

## 2. Technical Details & Reproducibility Log

### Generated Code & Artifacts
- [`requirements-cpu.txt`](../../requirements-cpu.txt) — Minimal CPU dependencies (`duckdb`, `pytest`).
- **DuckDB Loader & Sandbox:** [`schema.py`](../../ml/synth/schema.py), [`sql_sandbox.py`](../../ml/synth/sql_sandbox.py), [`parsers.py`](../../ml/synth/parsers.py), [`personal_loader.py`](../../ml/synth/personal_loader.py), [`workout_loader.py`](../../ml/synth/workout_loader.py), [`oura_loader.py`](../../ml/synth/oura_loader.py), [`duckdb_loader.py`](../../ml/synth/duckdb_loader.py).
- **Synthetic Multi-CSV Generator:** [`generator_habits_and_body.py`](../../ml/synth/generator_habits_and_body.py), [`generator_workouts.py`](../../ml/synth/generator_workouts.py), [`generator_oura_daily.py`](../../ml/synth/generator_oura_daily.py), [`generator_oura_sessions.py`](../../ml/synth/generator_oura_sessions.py), [`generator_daily_logs.py`](../../ml/synth/generator_daily_logs.py), [`generator.py`](../../ml/synth/generator.py).
- **Test Suite:** [`ml/synth/tests/`](../../ml/synth/tests/) — 11 single-purpose, fixture-driven `pytest` modules + `conftest.py`.

### CLI Commands Executed
```bash
# Verify static analysis, formatting, typing, and full Track A test suite
.venv/bin/ruff check .
.venv/bin/ruff format --check .
.venv/bin/mypy --config-file pyproject.toml ml
.venv/bin/pytest -v ml/synth/tests

# Generate 5 held-out eval profiles (personal + Oura v2 CSVs + ground_truth.json)
.venv/bin/python -W error -m ml.synth.generator --out-dir /tmp/synth_eval --split eval --count 5
```

### Roadblocks Hit & Overcome
| Roadblock | Root Cause | Resolution |
| :--- | :--- | :--- |
| Same-day multiple runs risking Cartesian fan-out during Oura workout enrichment | Manual sheets lack `start_datetime`, so a naive `(date, modality)` join on a 2-run day produces 4 rows | Implemented greedy 1-to-1 load-time assignment scoring `(duration_diff, distance_diff)` pairs in `oura_loader.py` and verified zero fan-out in `test_cardio_oura_enrichment_avoids_fanout_on_multirun_day`. |
| Raw `body_measurements.csv` header casing mismatch (`Left calf`, `Right quad`) vs. case-sensitive DuckDB `body_metric_enum` | Raw sheet headers mix title case and lowercase and include Goal/delta rows/columns | Added `BODY_METRIC_CANONICAL` lookup and Goal/delta stripping in `personal_loader.py` while keeping strict case-sensitive validation at the DuckDB storage layer. |
| Monolithic initial Track A PR (`>1,500` lines) hindering thorough human review | Loader and generator initially landed in a single PR before the `<= 500L/PR` cadence | Split Track A into 12 cohesive, independently tested PRs (`#16`–`#27`), refactored `_validate_readonly_sql` to raise idiomatic `ValueError` (PR `#16` review), and kept every module `<= 380` lines and every function `<= 60` lines. |

### Pertinent ML / Systems Takeaways
- **Load-time deterministic enrichment beats LLM query-time fuzzy joins:** Computing 1-to-1 Oura workout matching + `[start_datetime, end_datetime]` HR averages during DuckDB load removes a 100k-row time-series table and prevents Cartesian fan-out bugs before the 1.5B–3B model ever writes SQL.
- **Automated DDL-to-RFC parity tests prevent silent contract drift:** Verifying `SCHEMA_DDL` verbatim against `RFC 001` in `pytest` guarantees that native Python evals and eventual browser `DuckDB-Wasm` DDL never diverge silently.
