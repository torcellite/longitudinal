# Logbook: M0 — Repository Foundation & Engineering Contracts

- **Milestone:** `M0 — Foundation`
- **Status:** In Progress (PR #2 & PR #11 merged; Coding Standards PR opened; `#4` RX 6800 smoke test pending bare-metal Linux boot)
- **Dates:** 2026-12-20 – Present
- **Related Issues / PRs:** `#1` (`README.md`, merged), `#2` (Repo foundation, merged), `#3` (Core ADRs, closed by `#11`), `#4` (RX 6800 smoke test), `#5`–`#10` (M1 Stage 1 issues), `#11` (ADRs + smoke test PR, merged), Coding Standards PR (`agy/m0-coding-standards`)

---

## 1. Synopsis

### Goal
Establish clean repository standards, privacy guardrails, automated coding best practices (Google Python Style open-source baseline), parallel subagent operating contracts (`AGENTS.md`), core Architecture Decision Records (`ADR-001`–`003`), GitHub tracking strictly scoped to M0 and M1, and empirical verification of our 100% in-house bare-metal Linux RX 6800 (`gfx1030`) compute stack before beginning Stage 1 fine-tuning.

### Steps Taken
1. Merged `#1` (`README.md`) and `#2` (MIT `LICENSE`, `.gitignore`, `.pre-commit-config.yaml` + `.gitleaks.toml`, `AGENTS.md`, `docs/roadmap.md`, `docs/logs/TEMPLATE.md`, Issue/PR templates).
2. Created GitHub Milestones **M0: Foundation** and **M1: Stage 1 — Personal Logging Format** with Issues `#3`–`#10` (zero milestones or trackers created for Stages 2 or 3).
3. Empirically probed WSL2 compute access and confirmed WSL2 Ollama (`0.40.11`) falls back to CPU (`total_vram="0 B"`) despite `OLLAMA_VULKAN=true`. Rather than splitting inference and fine-tuning across a Windows-specific Python venv and WSL2, decided to move the entire workspace and AGY instance onto the dual-boot **bare-metal Linux** OS so all 32 GB RAM and 16 GB RX 6800 VRAM run natively under one unified Linux stack.
4. Merged PR #11 (`agy/m0-core-adrs`) delivering `ADR-001`, `ADR-002`, `ADR-003`, updated `docs/roadmap.md`, and the reproducible native-Linux `ml/scripts/smoke_gpu.py` verification script.
5. Codified enforceable Google Python Style (open-source variant: 4-space indent, 100-char lines, Google docstrings, modularity budgets, strict typing) via `pyproject.toml`, `requirements-dev.txt`, updated `.pre-commit-config.yaml` (`ruff-pre-commit v0.17.8` + `mirrors-mypy v2.5.0`), and `AGENTS.md`, and refactored `ml/scripts/smoke_gpu.py` to pass all static checks cleanly before applying the same standards to pending Stage 1 PRs (`#13`, `#14`).

### Outcome & Key Metrics
- **M0 & M1 Milestones active:** 2 milestones, 7 labels, 8 scoped issues (`#3`–`#10`).
- **OS/Compute decision locked:** Bare-metal Linux (native RX 6800 Vulkan/ROCm + PyTorch ROCm with `HSA_OVERRIDE_GFX_VERSION=10.3.0`).
- **Static analysis gates live:** `ruff check`, `ruff format --check`, and `mypy` pass with zero errors on `ml/scripts/smoke_gpu.py` (`check_lora` reduced from 82 lines to 47 lines; max function length 53 lines, max line width 100 cols).
- **Pending `#4` live verification:** Once moved onto the bare-metal Linux boot, run `ml/scripts/smoke_gpu.py` and record verified tok/s, peak VRAM, and 10-step LoRA loss delta here.

---

## 2. Technical Details & Reproducibility Log

### Generated Code & Artifacts
- [`LICENSE`](../../LICENSE) — MIT License.
- [`.gitignore`](../../.gitignore) — Ignores private CSV exports (`data/private/`, `*.local.csv`), large model weights/checkpoints, local DuckDB files, Python/Node build artifacts, and `.env`/key files.
- [`pyproject.toml`](../../pyproject.toml) — Canonical `ruff` (Google docstrings, 100-char lines, McCabe complexity ≤ 12), `mypy` (strict untyped-def checks with missing-import overrides for GPU/DB libs), and `pytest` configuration.
- [`requirements-dev.txt`](../../requirements-dev.txt) — Developer static-analysis & test dependencies (`ruff`, `mypy`, `pre-commit`, `pytest`).
- [`.pre-commit-config.yaml`](../../.pre-commit-config.yaml) & [`.gitleaks.toml`](../../.gitleaks.toml) — Standard `pre-commit-hooks v6.0.0`, `gitleaks v8.30.1` (`useDefault = true` + custom Google Workspace URL & non-synthetic email rules), `ruff-pre-commit v0.17.8` (`ruff-check` + `ruff-format`), `mirrors-mypy v2.5.0`, and local `language: fail` private-data/binary blocker.
- [`AGENTS.md`](../../AGENTS.md) — Directory ownership boundaries, privacy rules, coding best practices & modularity budgets, signed-commit PR workflow, and logbook update discipline for parallel subagents.
- [`docs/roadmap.md`](../roadmap.md) — Concrete M0 + M1 parallel execution plan, bare-metal Linux hardware profile, human checkpoints, and verification accelerators.
- [`docs/adr/001-offline-multi-csv-upload.md`](../adr/001-offline-multi-csv-upload.md) — Offline-first multi-CSV upload decision.
- [`docs/adr/002-compound-ai-and-verifiable-synthetic-data.md`](../adr/002-compound-ai-and-verifiable-synthetic-data.md) — Compound AI (`DuckDB-Wasm` + local LLM) & synthetic statistical verifiability decision.
- [`docs/adr/003-in-house-local-compute-and-model-separation.md`](../adr/003-in-house-local-compute-and-model-separation.md) — Bare-metal Linux RX 6800 (`gfx1030`) compute stack & separate local Eval vs. Teacher model families.
- [`ml/scripts/smoke_gpu.py`](../../ml/scripts/smoke_gpu.py) — Reproducible verification script for Ollama GPU VRAM offload/throughput and 10-step bf16 LoRA training (modularized & verified under `ruff` + `mypy`).

### CLI Commands Executed
```bash
# 1. Clone repo locally
git clone https://github.com/torcellite/longitudinal.git

# 2. Install local dev static-analysis tools in project .venv
.venv/bin/pip install -r requirements-dev.txt

# 3. Run coding-standards checks & CLI verification
.venv/bin/ruff check .
.venv/bin/ruff format --check .
.venv/bin/mypy --config-file pyproject.toml ml/scripts/smoke_gpu.py
.venv/bin/python -m py_compile ml/scripts/smoke_gpu.py
.venv/bin/python ml/scripts/smoke_gpu.py --help
```

#### Next Commands to Complete `#4` (Bare-Metal Linux)
```bash
# A. Verify native Linux Ollama uses RX 6800 VRAM (Vulkan or ROCm)
ollama pull qwen2.5-coder:14b
python3 ml/scripts/smoke_gpu.py --check-ollama --ollama-model qwen2.5-coder:14b

# B. Create ML venv (Python 3.12), install PyTorch ROCm + transformers + peft, and run 10-step bf16 LoRA smoke test
python3.12 -m venv .venv && source .venv/bin/activate
pip install torch --index-url https://download.pytorch.org/whl/rocm6.2.4
pip install transformers peft accelerate
HSA_OVERRIDE_GFX_VERSION=10.3.0 python3 ml/scripts/smoke_gpu.py --check-lora \
  --lora-model Qwen/Qwen2.5-Coder-1.5B-Instruct --steps 10
```

### Roadblocks Hit & Overcome
| Roadblock | Root Cause | Resolution |
| :--- | :--- | :--- |
| Unsigned local `git commit` blocked by `main` ruleset | Branch protection ruleset enforces `required_signatures` on commits merging to `main` | Used GitHub's GraphQL `createCommitOnBranch` API authenticated as `torcellite-agy[bot]` (omitting custom author/committer overrides), producing atomic **Verified** GPG-signed commits. |
| `.github/workflows/` push restriction for GitHub Apps | `torcellite-agy` App currently lacks `workflows: write` permission | Configured `.pre-commit-config.yaml` + `.gitleaks.toml` for local/CI parity; GitHub Actions workflow YAML can be added once `workflows: write` is enabled or added directly by the repo owner. |
| Bespoke privacy script replaced during PR #2 review | Custom Python regex scanner duplicated standard tooling (`gitleaks` + `pre-commit-hooks`) | Swapped `scripts/privacy_guard.py` for `.pre-commit-config.yaml` (`pre-commit-hooks v6.0.0`, `gitleaks v8.30.1`) + `.gitleaks.toml`. |
| WSL2 GPU passthrough gap on consumer AMD RX 6800 (`gfx1030`) | WSL2 exposes `/dev/dxg` rather than native AMD Vulkan ICD / `gfx1030` ROCm, causing WSL2 Ollama to fall back to CPU (`total_vram="0 B"`) and forcing a Windows-only PyTorch venv | Pivoted entire dev + ML workspace to dual-boot **bare-metal Linux**, unlocking full 32 GB RAM, native Ollama Vulkan/ROCm, and standard Linux PyTorch ROCm (`HSA_OVERRIDE_GFX_VERSION=10.3.0`). |
| `ruff-format` v0.17.8 default hook targets Markdown files | Upstream `ruff-pre-commit` added `markdown` to `ruff-format`'s default `types_or`, which could unexpectedly reformat doc snippets | Scoped `ruff-format` in `.pre-commit-config.yaml` explicitly to `types_or: [python, pyi]`. |

### Pertinent ML / Systems Takeaways
- **Avoid split-OS ML stacks whenever bare-metal Linux is available:** Moving to native Linux eliminates WSL2 `/dev/dxg` GPU translation limits, doubles available RAM (15 GiB → 32 GB), and unlocks the Linux-first LLM post-training ecosystem (`trl` GRPO/DPO, `peft`, `llama.cpp`) natively on the RX 6800.
- **16 GB VRAM enables clean bf16 LoRA for 1.5B–3B students:** Skipping 4-bit `bitsandbytes` QLoRA avoids CUDA-specific AMD headaches and produces cleaner merged checkpoints prior to browser Q4 quantization.
- **Codify standards before scaling ML modules:** Enforcing `ruff` (Google docstrings + McCabe complexity ≤ 12) and `mypy` early prevents synthetic-data generators and eval harnesses from calcifying into 1,000-line monoliths.
