# Logbook: M0 — Repository Foundation & Engineering Contracts

- **Milestone:** `M0 — Foundation`
- **Status:** In Progress (PR #2 opened; waiting on merge before starting remaining M0 tasks)
- **Dates:** 2026-12-20 – Present
- **Related PRs:** `#1` (`README.md`, merged), `#2` (`agy/m0-repo-foundation`, in review)

---

## 1. Synopsis

### Goal
Establish clean repository standards, privacy guardrails, parallel subagent operating contracts (`AGENTS.md`), the execution roadmap (`docs/roadmap.md`), and the per-effort learning logbook structure (`docs/logs/`) before starting architecture records (`ADR-001`–`003`), local RX 6800 GPU smoke testing, and Milestone 1 implementation.

### Steps Taken
1. Merged initial `README.md` (`#1`) defining the offline multi-CSV compound AI vision, 3-stage outcome roadmap, and separated eval vs. distillation methodology.
2. Profiled the local development machine hardware (Intel Core i5-13400, 32 GB host RAM, AMD Radeon RX 6800 `gfx1030` 16 GB VRAM on Windows + WSL2) to lock an in-house $0-spend compute design.
3. Authored PR #2 (`agy/m0-repo-foundation`) containing MIT `LICENSE`, `.gitignore`, `AGENTS.md`, `docs/roadmap.md`, `docs/logs/TEMPLATE.md`, GitHub Issue/PR templates, and `scripts/privacy_guard.py`.
4. Validated all PR #2 files locally with `python3 scripts/privacy_guard.py` before committing via GitHub's GraphQL `createCommitOnBranch` API for GPG-verified commit signing.

### Outcome & Key Metrics
- PR #2 opened cleanly with a **Verified** signed commit authored by `torcellite-agy[bot]`.
- Remaining M0 items (GitHub Milestones/Issues creation, `ADR-001`–`003`, and RX 6800 compute smoke test) intentionally paused until PR #2 merges to `main`.

---

## 2. Technical Details & Reproducibility Log

### Generated Code & Artifacts
- [`LICENSE`](../../LICENSE) — MIT License.
- [`.gitignore`](../../.gitignore) — Ignores private CSV exports (`data/private/`, `*.local.csv`), large model weights/checkpoints, local DuckDB files, Python/Node build artifacts, and `.env`/key files.
- [`AGENTS.md`](../../AGENTS.md) — Directory ownership boundaries, privacy rules, signed-commit PR workflow, and logbook update discipline for parallel subagents.
- [`docs/roadmap.md`](../roadmap.md) — Concrete M0 + M1 parallel execution plan, hardware profile, human checkpoints, and verification accelerators.
- [`docs/logs/TEMPLATE.md`](TEMPLATE.md) — Reusable template for per-milestone/effort logbooks.
- [`scripts/privacy_guard.py`](../../scripts/privacy_guard.py) — Automated check blocking real email addresses, private Google Sheets URLs, private keys, forbidden private data paths, and oversized binary blobs (>5 MB).
- [`.github/PULL_REQUEST_TEMPLATE.md`](../../.github/PULL_REQUEST_TEMPLATE.md) & [`.github/ISSUE_TEMPLATE/`](../../.github/ISSUE_TEMPLATE/) — Decision-summary PR template and task/RFC issue templates.

### CLI Commands Executed
```bash
# Local privacy & hygiene verification before opening PR #2
python3 scripts/privacy_guard.py
```

### Roadblocks Hit & Overcome
| Roadblock | Root Cause | Resolution |
| :--- | :--- | :--- |
| Unsigned local `git commit` blocked by `main` ruleset | Branch protection ruleset enforces `required_signatures` on commits merging to `main` | Used GitHub's GraphQL `createCommitOnBranch` API authenticated as the `torcellite-agy` GitHub App (omitting custom author/committer overrides), producing atomic **Verified** GPG-signed commits under `torcellite-agy[bot]`. |
| `.github/workflows/` push restriction for GitHub Apps | The `torcellite-agy` App currently has `contents: write` without `workflows: write`, so GitHub blocks App commits modifying `.github/workflows/*.yml` | Shipped the standalone `scripts/privacy_guard.py` check in PR #2 so verification works immediately; GitHub Actions YAML can be added once `workflows: write` is enabled or added directly by the repo owner. |
| RX 6800 (`gfx1030`) ROCm WSL2 freeze risk discovered during planning | Standard AMD ROCm WSL2 packages drop consumer RDNA 2 tensor kernel fallbacks and frequently hang on the first PyTorch GPU op | Planned a Day-1 15-minute GPU compute smoke test in M0 targeting native Windows Ollama (Vulkan) for inference + native Windows PyTorch ROCm nightly (`TheRock` `gfx1030`) for bf16 LoRA training. |

### Pertinent ML / Systems Takeaways
- **Check hardware & platform constraints before writing pipelines:** Auditing the actual local GPU (`gfx1030`, 16 GB VRAM) early revealed both a win (16 GB VRAM fits 1.5B–3B **bf16 LoRA** without fragile `bitsandbytes` AND fits 14B Q4 teachers via Vulkan) and a real pitfall (WSL2 ROCm `gfx1030` freezes) before a single training script was written.
- **Keep human review fast via contracts & templates:** Baking a `Decision Summary & Trade-Offs` block into `.github/PULL_REQUEST_TEMPLATE.md` and automated privacy scanning into `scripts/privacy_guard.py` removes boilerplate review overhead across every subsequent PR.
