# Logbook: M1.3 — Track B & Track C Non-GPU Eval Suite, Verifier & Headless Harness

- **Milestone:** `M1: Stage 1 — Personal Logging Format`
- **Status:** Non-GPU Harness Complete (Delivered in cohesive `<= 500`-line PRs; awaiting bare-metal Linux RX 6800 to expand seed evals via Family A and run live 1.5B–4B Ollama baselines)
- **Dates:** 2026-12-23 – 2027-01-01
- **Related Issues / PRs:** `#7` (`[M1.3] Track B`), `#8` (`[M1.4] Track C`), `#28`–`#35` (Track B, signal enrichment, Human Gate 2 eval upgrade, and Track C split PRs)

---

## 1. Synopsis

### Goal
Build, audit, and unit-test all non-GPU components of **Track B (`evals/stage1/`)** and **Track C (`ml/eval/`)** under our finalized `RFC 001` contract (`#12`) and `AGENTS.md` coding/testing standards (`#15`), ensuring every held-out eval question tests genuine cross-table longitudinal reasoning with deterministic DuckDB verification before burning a single GPU cycle.

### Steps Taken
1. **Verifier & Pretty-Printed Eval Cases (PRs `#28`–`#29`):** Built `evals/stage1/verify_evals.py` (`load_eval_cases` supporting `cases/` directories, pretty-printed `.json`, and `.jsonl`, plus `--export-jsonl`) and authored 11 category JSON files under `evals/stage1/cases/` covering all 11 tables and `DT-1`–`DT-6`.
2. **Audit Pack, Local Family A Drafter & Signal Enrichment (PRs `#30`–`#31`):** Added `build_audit_pack.py`, committed `AUDIT_PACK.md` (with a drift-detection unit test), added `draft_evals_local.py` for local Ollama Family A expansion (`ADR-003`), and enriched `ml/synth/` with sleep-coupled meal-time variance, 3-phase steroid inhaler lung/cardio signals, and 14-day sleep-to-running-pace signals.
3. **Human Gate 2 Eval-Quality Upgrade (PRs `#32`–`#33`):** Replaced every spreadsheet-trivial single-table lookup across all 32 seed cases with natural-language cross-table, multi-window (`3/7/14/28d` & `14/28/90d`), dose-phase, and condition-discovery analytical questions—incorporating all 5 reviewer anchor scenarios—and tightened `draft_evals_local.py`'s prompt to forbid trivial lookups.
4. **Track C Headless Eval Runner & Reports (PRs `#34`–`#35`):** Built `ml/eval/runner.py` (`oracle`, `naive-trap`, and local `ollama` JSON tool-calling modes), `ml/eval/taxonomy.py` (6 domain-trap + tool/SQL failure buckets), `ml/eval/regression_diff.py` (Human Gate 3 wins/regressions diff), and offline single-purpose `pytest` suites.

### Outcome & Key Metrics
- **32/32 held-out seed cases verified** (`0` failures; `31/32` with verified `naive_trap_sql` divergence, `s1-empty-001` testing graceful zero-row handling on header-only `meals`).
- **Domain-Trap Coverage:** `DT-1` (16), `DT-2` (9), `DT-3` (4), `DT-4` (15), `DT-5` (32), `DT-6` (18).
- **`runner.py --mode oracle`:** `100.0%` Exec Accuracy, `100.0%` Domain-Trap Pass Rate, `100.0%` Overall Pass Rate.
- **`runner.py --mode naive-trap`:** `3.1%` Exec Accuracy, `0.0%` Domain-Trap Pass Rate, `0.0%` Overall Pass Rate — every `DT-1`–`DT-6` failure bucket fires cleanly in `taxonomy.py`, and `regression_diff.py` records `32` wins / `0` regressions from `naive-trap -> oracle`.
- **Static analysis & tests:** `ruff check .`, `ruff format --check .`, `mypy --config-file pyproject.toml ml evals`, and `pytest -v ml/synth/tests ml/eval/tests` pass with zero errors.
- **Browser UI (`#10` Track E) intentionally held** pending the Go/No-Go Plausibility Gate after running live 1.5B–4B Ollama baselines on bare-metal Linux.

---

## 2. Technical Details & Reproducibility Log

### Generated Code & Artifacts
- [`evals/stage1/cases/`](../../evals/stage1/cases/) — 11 pretty-printed category JSON files (32 verified natural-language longitudinal eval cases across `eval_000`–`eval_004`).
- [`evals/stage1/verify_evals.py`](../../evals/stage1/verify_evals.py) — Deterministic DuckDB Critic Verifier & `--export-jsonl` compiler.
- [`evals/stage1/build_audit_pack.py`](../../evals/stage1/build_audit_pack.py) & [`evals/stage1/AUDIT_PACK.md`](../../evals/stage1/AUDIT_PACK.md) — Stratified Critic Audit Pack for Human Gate 2.
- [`evals/stage1/draft_evals_local.py`](../../evals/stage1/draft_evals_local.py) — Local Ollama Family A eval expansion script (for bare-metal Linux).
- [`ml/eval/runner.py`](../../ml/eval/runner.py) — Headless eval runner (`oracle`, `naive-trap`, `ollama`).
- [`ml/eval/taxonomy.py`](../../ml/eval/taxonomy.py) — Failure Taxonomy Report generator (`DT-1`–`DT-6`).
- [`ml/eval/regression_diff.py`](../../ml/eval/regression_diff.py) — Side-by-Side Regression Diff generator.
- [`ml/eval/tests/`](../../ml/eval/tests/) — Single-purpose, fixture-driven `pytest` modules (`conftest.py`, `test_verify_evals.py`, `test_audit_pack.py`, `test_runner.py`, `test_reports.py`).

### CLI Commands Executed
```bash
# Static analysis, formatting, and strict typing
.venv/bin/ruff check .
.venv/bin/ruff format --check .
.venv/bin/mypy --config-file pyproject.toml ml evals

# Verify all 32 seed cases & regenerate Stratified Critic Audit Pack
.venv/bin/python -m evals.stage1.verify_evals evals/stage1/cases
.venv/bin/python -m evals.stage1.build_audit_pack evals/stage1/cases --out evals/stage1/AUDIT_PACK.md

# Run full Track A + Track B/C unit test suite
.venv/bin/pytest -v ml/synth/tests ml/eval/tests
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
| Compact `.jsonl` eval files were hard to diff and audit during PR review (`#28`) | Single-line JSON blobs hide SQL and phrasing changes in GitHub PR diffs | Switched source of truth to pretty-printed per-category JSON under `evals/stage1/cases/*.json` with on-demand `--export-jsonl` compilation. |
| Early seed cases leaked schema hints or asked Google-Sheets-trivial lookups (`#28`, `#30`) | Initial trap tests targeted isolated tables directly rather than real analytical questions | Enriched `ml/synth/` (`#31`) and rewrote all 32 cases (`#32`–`#33`) into natural cross-table/multi-window questions where `DT-1`–`DT-6` traps occur organically. |
| `AUDIT_PACK.md` drifted right after PR `#31` changed synthetic signals | PR `#30` and PR `#31` merged back-to-back | `test_committed_audit_pack_matches_generated_output` caught the exact drift immediately; regenerated `AUDIT_PACK.md` alongside `#32` and `#33`. |

### Pertinent ML / Systems Takeaways
- **Human Gate 2 on a Stratified Audit Pack pays off immediately:** Scanning one compact Markdown table surfaced spreadsheet-trivial eval bias in minutes—preventing us from fine-tuning a model to solve queries a user would never ask an LLM.
- **Prove discriminative power before running any LLM:** Driving `oracle` to `100.0%` and `naive-trap` to `0.0%` overall pass (`3.1%` exec accuracy) proves every eval case genuinely separates domain-aware reasoning from shortcut SQL.
- **Explicit DuckDB ENUM casting is a high-signal failure mode:** Without `::wellbeing_level_enum`, `food_noise >= 'Missed it once or twice'` compares alphabetically and inverts the `0%` vs. `100%` binge-eating signal (`s1-notes-002`).
