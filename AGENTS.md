# Agent & Engineering Operating Contract (`torcellite/longitudinal`)

This document defines directory ownership, architectural boundaries, verification gates, and logging conventions so the orchestrator and parallel subagents can work concurrently without conflicts.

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
| `scripts/` | Repo hygiene, CI, and privacy verification | Stdlib-first, zero secrets |

---

## 2. Hard Privacy & Security Rules

1. **Zero real personal data in git:** Never commit personal health logs, real spreadsheet URLs (`docs.google.com/spreadsheets/...`), personal email addresses, street addresses, or private keys/tokens. All committed CSVs, eval cases, and examples must be 100% synthetic.
2. **Eval / Training isolation:** Never train, tune prompts, or sample distillation trajectories from held-out `evals/` profiles. Eval drafting and teacher distillation must use distinct open-weight model families (see `ADR-003`).
3. **Run privacy & hygiene checks before every PR:**
   ```bash
   python3 scripts/privacy_guard.py
   ```

---

## 3. Git & Pull Request Workflow (`torcellite-agy[bot]`)

- **Branch naming:** Always branch off `main` as `agy/<short-slug>`. Never push directly to `main`.
- **Signed commits:** Because `main` enforces `required_signatures`, create commits via the GitHub API (`createCommitOnBranch` / Contents API) authenticated as `torcellite-agy[bot]` so GitHub GPG-signs every commit as **Verified**.
- **Reviewer:** Always request review from `torcellite`; never self-approve or merge.
- **PR Decision Summary:** Start every PR description with a concise **Decision Summary & Trade-Offs** section highlighting non-obvious choices, edge cases, and open questions so human review stays fast and high-signal.

---

## 4. Per-Milestone / Effort Logbook Protocol (`docs/logs/`)

To keep progress transparent and maximize hands-on ML/systems learning without slowing down execution:

- Every milestone/effort maintains a Markdown logbook in `docs/logs/` following `docs/logs/TEMPLATE.md` (e.g., `docs/logs/m0-foundation.md`, `docs/logs/m1-1-spec-and-evals.md`).
- Subagents return structured deltas (files touched, exact sanitized CLI commands executed, roadblocks hit & resolved, verification output) to the orchestrator upon finishing a task.
- The orchestrator updates the active effort's logbook alongside each PR before requesting review.

---

## 5. Automated Verification Gates

Before requesting human review on any PR:
- `python3 scripts/privacy_guard.py` exits `0` (zero PII/privacy/large-file violations).
- Stage-specific unit/integration tests pass (DuckDB SQL execution tests, synthetic ground-truth assertions, and Playwright offline zero-network tests once `apps/web/` exists).
