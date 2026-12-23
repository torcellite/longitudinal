# Agent & Engineering Operating Contract (`torcellite/longitudinal`)

This document defines directory ownership, architectural boundaries, coding standards, verification gates, and logging conventions so the orchestrator and parallel subagents can work concurrently without conflicts.

---

## 1. Directory Ownership Boundaries (Parallel Subagent Isolation)

When fanning out parallel subagents across isolated branches or `git worktree` checkouts, assign strict non-overlapping paths:

| Directory | Owner Scope | Allowed Dependencies |
| :--- | :--- | :--- |
| `docs/adr/`, `docs/rfcs/`, `docs/roadmap.md` | Architecture & Specs | Markdown only |
| `docs/logs/` | Orchestrator (appended per milestone/effort PR) | Links to committed code/PRs; sanitized CLI commands |
| `ml/synth/` | Track A — Synthetic CSV generator & native DuckDB loader | Reads schema contract from `docs/rfcs/` |
| `evals/` | Track B — Held-out golden eval suites & Critic Audit Packs | Consumes `ml/synth/` outputs; strictly isolated from `ml/distill/` |
| `ml/eval/` | Track C — Headless eval runner & failure taxonomy reports | Reads `evals/` & frozen tool-call JSON contract |
| `ml/distill/`, `ml/train/`, `ml/export/` | Track D — Teacher distillation, bf16 LoRA training, Q4 quantization | **Never** reads held-out `evals/` data during training |
| `apps/web/` | Track E — Offline browser app (CSV upload, DuckDB-Wasm, WebLLM/wllama) | Implements frozen tool-call JSON contract & schema contract |

---

## 2. Hard Privacy & Security Rules

1. **Zero real personal data in git:** Never commit personal health logs, real spreadsheet URLs (`docs.google.com/spreadsheets/...`), personal email addresses, street addresses, or private keys/tokens. All committed CSVs, eval cases, and examples must be 100% synthetic.
2. **Eval / Training isolation:** Never train, tune prompts, or sample distillation trajectories from held-out `evals/` profiles. Eval drafting and teacher distillation must use distinct open-weight model families (see `ADR-003`).
3. **Run privacy & hygiene checks before every PR:**
   ```bash
   pre-commit run --all-files
   ```

---

## 3. Git & Pull Request Workflow (`torcellite-agy[bot]`)

- **Branch naming:** Always branch off `main` as `agy/<short-slug>`. Never push directly to `main`.
- **Signed commits:** Because `main` enforces `required_signatures`, create commits via the GitHub API (`createCommitOnBranch` / Contents API) authenticated as `torcellite-agy[bot]` so GitHub GPG-signs every commit as **Verified**.
- **Reviewer & merge gate:** Always request review from `torcellite` and never self-approve or merge unapproved PRs. After an explicit `APPROVED` review from `torcellite` on the latest HEAD commit SHA (with no unanswered post-approval comments), `torcellite-agy[bot]` may resolve remaining review threads, merge into `main` (standard merge commit), and delete the feature branch.
- **PR size & cadence:** Keep every PR at **≤ 500 lines of change** (additions + deletions). Split larger efforts into cohesive, independently tested PRs sent out **1 PR at a time** so human review stays thorough and focused.
- **PR Decision Summary:** Start every PR description with a concise **Decision Summary & Trade-Offs** section highlighting non-obvious choices, edge cases, and open questions so human review stays fast and high-signal.

---

## 4. Per-Milestone / Effort Logbook Protocol (`docs/logs/`)

To keep progress transparent and maximize hands-on ML/systems learning without slowing down execution:

- Every milestone/effort maintains a Markdown logbook in `docs/logs/` following `docs/logs/TEMPLATE.md` (e.g., `docs/logs/m0-foundation.md`, `docs/logs/m1-1-spec-and-evals.md`).
- Subagents return structured deltas (files touched, exact sanitized CLI commands executed, roadblocks hit & resolved, verification output) to the orchestrator upon finishing a task.
- The orchestrator updates the active effort's logbook alongside each PR before requesting review.

---

## 5. Coding Best Practices & Style Standards

All code in this repository follows Google's open-source style conventions, enforced automatically via `pyproject.toml` and `.pre-commit-config.yaml`.

### Python (Google Python Style — Open-Source Variant)
- **Formatting & Linting (`ruff`):** 4-space indentation, **100-character line limit**, double quotes, sorted imports (`I`), bugbear (`B`), pyupgrade (`UP`), simplification (`SIM`), Ruff rules (`RUF`), and Google-convention docstrings (`D`).
- **Static Typing (`mypy`):** Full type annotations on every function (`disallow_untyped_defs`, `disallow_incomplete_defs`, `no_implicit_optional`, `strict_equality`). Always include `from __future__ import annotations` at the top of modules.
- **Docstrings:** Concise Google-style docstrings (`Args:`, `Returns:`, `Raises:`) on all public modules, classes, and functions. Omit boilerplate docstrings on unit tests (`tests/`).
- **Defensive Patterns:** Use `pathlib.Path` over string paths, `dataclasses` for structured records, explicit exception types (no bare `except:`), and immutable defaults (never `def f(x=[])`).

### Modularity & Complexity Budgets
- **Function size:** Target **≤ 60 lines per function**; keep cyclomatic complexity **≤ 12** (enforced by `ruff` McCabe rule `C90`). Decompose multi-step pipelines into small, named, single-purpose helpers.
- **Module size:** Target **≤ ~400 lines per module** organized by clear single responsibility (e.g., separate schema/DDL, CSV parsers, domain loaders, and SQL sandboxes rather than monolithic files).

### DuckDB SQL Style (`evals/`, `ml/`, and RFC Contracts)
- Uppercase SQL keywords (`SELECT`, `WITH`, `JOIN`, `WHERE`, `GROUP BY`).
- Prefer readable CTEs over deeply nested subqueries, explicit column lists (no `SELECT *` in production or eval queries), and explicit table aliases.
- Cast string literals explicitly when range-comparing DuckDB `ENUM` columns (e.g., `focus >= 'Missed it once or twice'::wellbeing_level_enum`).

### Testing Standards
- **Single-purpose tests:** Each test must be single-purpose and evaluate one condition only.
- **Avoid unnecessary helpers:** Keep tests self-contained and avoid test helpers unless the helper's name makes its behavior immediately clear and adds real value. Helpers should be rare: move significant setup details into `setUp` / pytest fixtures, and if a helper would exist to hide complex implementation details, improve the underlying design or move setup into `setUp` / fixtures.
- **Determinism:** Tests must be deterministic (`tmp_path`, fixed seeds, zero external network or wall-clock flakiness).
- **Coverage:** Cover both happy paths and boundary/negative paths (malformed CSVs, SQL sandbox escapes, `NULL` vs `FALSE` semantics, `ENUM` and `CHECK` constraint rejections).

### TypeScript (`apps/web/`, Deferred to Track E)
- Follow the Google TypeScript Style Guide (`strict: true`, no implicit or explicit `any`, named exports, `readonly` by default), enforced via ESLint + Prettier + Vitest + offline Playwright zero-network checks when Track E begins.

---

## 6. Automated Verification Gates

Before requesting human review on any PR:
- `ruff check .` and `ruff format --check .` pass with zero errors.
- `mypy ml evals` passes with zero errors (for directories containing Python files).
- `pre-commit run --all-files` passes (`gitleaks` + `.gitleaks.toml`, `pre-commit-hooks`, `ruff`, `mypy`, and forbidden-file checks).
- Stage-specific unit/integration tests pass (`pytest`, synthetic ground-truth assertions, and Playwright offline zero-network tests once `apps/web/` exists).
