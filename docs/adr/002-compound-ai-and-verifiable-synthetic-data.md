# ADR-002: Compound AI (`DuckDB-Wasm` + Local Fine-Tuned LLM) & Verifiable Synthetic Data

- **Status:** Accepted
- **Date:** 2026-12-20
- **Related Issue:** `#3`

## Context
Answering longitudinal personal questions (e.g., *"How does prior two-week sleep consistency relate to my weight and training volume?"*) requires both natural-language understanding and exact quantitative analysis across messy, irregularly sampled tables. Meanwhile, small browser-capable models (1.5B–4B parameters, 4-bit quantized) must run comfortably within desktop browser RAM/WebGPU limits while avoiding silent analytical errors.

## Decision
1. **Compound AI separation of responsibilities:**
   - **Deterministic ETL + `DuckDB-Wasm` (Web Worker)** handles all data loading, cross-table joins, `ASOF JOIN` / rolling time windows, and statistical aggregations (`CORR`, `REGR_SLOPE`, `REGR_R2`, `MEDIAN`, `STDDEV`).
   - **Fine-tuned small open-source LLM (1.5B–4B)** running locally via WebGPU (with WASM CPU fallback) translates user questions into grammar-constrained `run_sql` tool calls and synthesizes calibrated, auditable answers alongside the executed SQL and result tables/charts.
2. **Programmatically verifiable synthetic training & evaluation data:**
   - All fine-tuning and evaluation datasets are generated synthetically with **planted, mathematically known statistical ground truth at creation time** (known lagged effects, null-effect controls, device offsets, skipped placeholders, untracked `NULL`s, and free-text notes).
   - Every training trajectory is programmatically verified through **DuckDB execution rejection sampling** before entering the fine-tuning corpus.

## Consequences
### Positive
- **Eliminates the raw-user-data chicken-and-egg problem:** Training on raw user logs would require users to compute and verify statistical ground truth manually just to label training data, and sparse personal logs lack coverage of critical edge cases. Synthetic data provides exact ground truth automatically at scale.
- **Live generalization & auditability:** Because user data lives in `DuckDB-Wasm` rather than model weights, the fine-tuned model generalizes immediately to newly logged rows and other users' uploads, and every number can be audited via the displayed SQL.
- **Why `DuckDB-Wasm` over `SQLite WASM` / pure-JS DBs:** `DuckDB-Wasm` natively supports `UNPIVOT`, `ASOF JOIN`, window frames, and statistical aggregates (`CORR`, `REGR_*`, `MEDIAN`, `STDDEV`) in under 5 ms on personal-scale datasets without writing custom JS aggregates.

### Trade-Offs
- Synthetic datasets must be deliberately engineered to reproduce real-world spreadsheet traps (device mismatches, skipped sessions, sparse `n`, free-text context) so fine-tuned models do not overfit to overly clean data.
- Small local models still require strict grammar/JSON-schema constrained decoding and explicit chat-template parity tests between Python training and browser runtimes.
