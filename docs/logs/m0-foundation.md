# Logbook: M0 — Repository Foundation & Engineering Contracts

- **Milestone:** `M0 — Foundation`
- **Status:** In Progress (PR #2 merged; Milestones/Issues `#3`–`#10` created; PR #11 opened for ADRs + native Linux RX 6800 smoke test)
- **Dates:** 2026-12-20 – Present
- **Related Issues / PRs:** `#1` (`README.md`, merged), `#2` (Repo foundation, merged), `#3` (Core ADRs), `#4` (RX 6800 smoke test), `#5`–`#10` (M1 Stage 1 issues), `#11` (ADRs + smoke test PR)

---

## 1. Synopsis

### Goal
Establish clean repository standards, privacy guardrails, parallel subagent operating contracts (`AGENTS.md`), core Architecture Decision Records (`ADR-001`–`003`), GitHub tracking strictly scoped to M0 and M1, and empirical verification of our 100% in-house bare-metal Linux RX 6800 (`gfx1030`) compute stack before beginning Stage 1 (`RFC 001`).

### Steps Taken
1. Merged `#1` (`README.md`) and `#2` (MIT `LICENSE`, `.gitignore`, `.pre-commit-config.yaml` + `.gitleaks.toml`, `AGENTS.md`, `docs/roadmap.md`, `docs/logs/TEMPLATE.md`, Issue/PR templates).
2. Created GitHub Milestones **M0: Foundation** and **M1: Stage 1 — Personal Logging Format** with Issues `#3`–`#10` (zero milestones or trackers created for Stages 2 or 3).
3. Empirically probed WSL2 compute access and confirmed WSL2 Ollama (`0.40.11`) falls back to CPU (`total_vram="0 B"`) despite `OLLAMA_VULKAN=true`. Rather than splitting inference and fine-tuning across a Windows-specific Python venv and WSL2, decided to move the entire workspace and AGY instance onto the dual-boot **bare-metal Linux** OS so all 32 GB RAM and 16 GB RX 6800 VRAM run natively under one unified Linux stack.
4. Authored and updated PR #11 (`agy/m0-core-adrs`) delivering `ADR-001`, `ADR-002`, `ADR-003`, updated `docs/roadmap.md`, and the reproducible native-Linux `ml/scripts/smoke_gpu.py` verification script.

### Outcome & Key Metrics
- **M0 & M1 Milestones active:** 2 milestones, 7 labels, 8 scoped issues (`#3`–`#10`).
- **OS/Compute decision locked:** Bare-metal Linux (native RX 6800 Vulkan/ROCm + PyTorch ROCm with `HSA_OVERRIDE_GFX_VERSION=10.3.0`).
- **Pending `#4` live verification:** Once moved onto the bare-metal Linux boot, run `ml/scripts/smoke_gpu.py` and record verified tok/s, peak VRAM, and 10-step LoRA loss delta here.

---

## 2. Technical Details & Reproducibility Log

### Generated Code & Artifacts
- [`LICENSE`](../../LICENSE) — MIT License.
- [`.gitignore`](../../.gitignore) — Ignores private CSV exports (`data/private/`, `*.local.csv`), large model weights/checkpoints, local DuckDB files, Python/Node build artifacts, and `.env`/key files.
- [`.pre-commit-config.yaml`](../../.pre-commit-config.yaml) & [`.gitleaks.toml`](../../.gitleaks.toml) — Standard `pre-commit-hooks v6.0.0`, `gitleaks v8.30.1` (`useDefault = true` + custom Google Workspace URL & non-synthetic email rules), and local `language: fail` private-data/binary blocker.
- [`AGENTS.md`](../../AGENTS.md) — Directory ownership boundaries, privacy rules, signed-commit PR workflow, and logbook update discipline for parallel subagents.
- [`docs/roadmap.md`](../roadmap.md) — Concrete M0 + M1 parallel execution plan, bare-metal Linux hardware profile, human checkpoints, and verification accelerators.
- [`docs/adr/001-offline-multi-csv-upload.md`](../adr/001-offline-multi-csv-upload.md) — Offline-first multi-CSV upload decision.
- [`docs/adr/002-compound-ai-and-verifiable-synthetic-data.md`](../adr/002-compound-ai-and-verifiable-synthetic-data.md) — Compound AI (`DuckDB-Wasm` + local LLM) & synthetic statistical verifiability decision.
- [`docs/adr/003-in-house-local-compute-and-model-separation.md`](../adr/003-in-house-local-compute-and-model-separation.md) — Bare-metal Linux RX 6800 (`gfx1030`) compute stack & separate local Eval vs. Teacher model families.
- [`ml/scripts/smoke_gpu.py`](../../ml/scripts/smoke_gpu.py) — Reproducible verification script for Ollama GPU VRAM offload/throughput and 10-step bf16 LoRA training.

### CLI Commands Executed
```bash
# 1. Clone repo locally
git clone https://github.com/torcellite/longitudinal.git

# 2. Validate smoke_gpu.py syntax & CLI help
python3 -m py_compile ml/scripts/smoke_gpu.py
python3 ml/scripts/smoke_gpu.py --help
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
HSA_OVERRIDE_GFX_VERSION=10.3.0 python3 ml/scripts/smoke_gpu.py --check-lora   --lora-model Qwen/Qwen2.5-Coder-1.5B-Instruct --steps 10
```

### Roadblocks Hit & Overcome
| Roadblock | Root Cause | Resolution |
| :--- | :--- | :--- |
| Unsigned local `git commit` blocked by `main` ruleset | Branch protection ruleset enforces `required_signatures` on commits merging to `main` | Used GitHub's GraphQL `createCommitOnBranch` API authenticated as `torcellite-agy[bot]` (omitting custom author/committer overrides), producing atomic **Verified** GPG-signed commits. |
| `.github/workflows/` push restriction for GitHub Apps | `torcellite-agy` App currently lacks `workflows: write` permission | Configured `.pre-commit-config.yaml` + `.gitleaks.toml` for local/CI parity; GitHub Actions workflow YAML can be added once `workflows: write` is enabled or added directly by the repo owner. |
| Bespoke privacy script replaced during PR #2 review | Custom Python regex scanner duplicated standard tooling (`gitleaks` + `pre-commit-hooks`) | Swapped `scripts/privacy_guard.py` for `.pre-commit-config.yaml` (`pre-commit-hooks v6.0.0`, `gitleaks v8.30.1`) + `.gitleaks.toml`. |
| WSL2 GPU passthrough gap on consumer AMD RX 6800 (`gfx1030`) | WSL2 exposes `/dev/dxg` rather than native AMD Vulkan ICD / `gfx1030` ROCm, causing WSL2 Ollama to fall back to CPU (`total_vram="0 B"`) and forcing a Windows-only PyTorch venv | Pivoted entire dev + ML workspace to dual-boot **bare-metal Linux**, unlocking full 32 GB RAM, native Ollama Vulkan/ROCm, and standard Linux PyTorch ROCm (`HSA_OVERRIDE_GFX_VERSION=10.3.0`). |

### Pertinent ML / Systems Takeaways
- **Avoid split-OS ML stacks whenever bare-metal Linux is available:** Moving to native Linux eliminates WSL2 `/dev/dxg` GPU translation limits, doubles available RAM (15 GiB → 32 GB), and unlocks the Linux-first LLM post-training ecosystem (`trl` GRPO/DPO, `peft`, `llama.cpp`) natively on the RX 6800.
- **16 GB VRAM enables clean bf16 LoRA for 1.5B–3B students:** Skipping 4-bit `bitsandbytes` QLoRA avoids CUDA-specific AMD headaches and produces cleaner merged checkpoints prior to browser Q4 quantization.
