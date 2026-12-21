# Logbook: M0 — Repository Foundation & Engineering Contracts

- **Milestone:** `M0 — Foundation`
- **Status:** In Progress (PR #2 merged; Milestones/Issues `#3`–`#10` created; PR #11 opened for ADRs + RX 6800 smoke test script)
- **Dates:** 2026-12-20 – Present
- **Related Issues / PRs:** `#1` (`README.md`, merged), `#2` (Repo foundation, merged), `#3` (Core ADRs), `#4` (RX 6800 smoke test), `#5`–`#10` (M1 Stage 1 issues)

---

## 1. Synopsis

### Goal
Establish clean repository standards, privacy guardrails, parallel subagent operating contracts (`AGENTS.md`), core Architecture Decision Records (`ADR-001`–`003`), GitHub tracking strictly scoped to M0 and M1, and empirical verification of our 100% in-house RX 6800 (`gfx1030`) compute stack before beginning Stage 1 (`RFC 001`).

### Steps Taken
1. Merged `#1` (`README.md`) and `#2` (MIT `LICENSE`, `.gitignore`, `.pre-commit-config.yaml` + `.gitleaks.toml`, `AGENTS.md`, `docs/roadmap.md`, `docs/logs/TEMPLATE.md`, Issue/PR templates).
2. Cloned `torcellite/longitudinal` locally and created GitHub Milestones **M0: Foundation** and **M1: Stage 1 — Personal Logging Format** with Issues `#3`–`#10` (zero milestones or trackers created for Stages 2 or 3).
3. Empirically probed local WSL2 + Windows host compute tools: confirmed WSL2's Ollama `0.40.11` falls back to CPU (`total_vram="0 B"`) despite `OLLAMA_VULKAN=true`, validating the decision to run Ollama (Vulkan) and PyTorch (`TheRock` `gfx1030` bf16 LoRA) natively on Windows.
4. Authored PR #11 (`agy/m0-core-adrs`) delivering `ADR-001`, `ADR-002`, `ADR-003`, and the reproducible `ml/scripts/smoke_gpu.py` verification script.

### Outcome & Key Metrics
- **M0 & M1 Milestones active:** 2 milestones, 7 labels, 8 scoped issues (`#3`–`#10`).
- **WSL2 Ollama probe result:** `v0.40.11` detected `library=cpu`, `total_vram="0 B"` (logged; native Windows Vulkan install required for `#4` completion).
- **Pending `#4` live verification:** Once Windows Ollama (Vulkan) + Python 3.12 `TheRock` PyTorch venv are set up, run `ml/scripts/smoke_gpu.py` and record verified tok/s, peak VRAM, and 10-step LoRA loss delta here.

---

## 2. Technical Details & Reproducibility Log

### Generated Code & Artifacts
- [`LICENSE`](../../LICENSE) — MIT License.
- [`.gitignore`](../../.gitignore) — Ignores private CSV exports (`data/private/`, `*.local.csv`), large model weights/checkpoints, local DuckDB files, Python/Node build artifacts, and `.env`/key files.
- [`.pre-commit-config.yaml`](../../.pre-commit-config.yaml) & [`.gitleaks.toml`](../../.gitleaks.toml) — Standard `pre-commit-hooks v6.0.0`, `gitleaks v8.30.1` (`useDefault = true` + custom Google Workspace URL & non-synthetic email rules), and local `language: fail` private-data/binary blocker.
- [`AGENTS.md`](../../AGENTS.md) — Directory ownership boundaries, privacy rules, signed-commit PR workflow, and logbook update discipline for parallel subagents.
- [`docs/roadmap.md`](../roadmap.md) — Concrete M0 + M1 parallel execution plan, hardware profile, human checkpoints, and verification accelerators.
- [`docs/adr/001-offline-multi-csv-upload.md`](../adr/001-offline-multi-csv-upload.md) — Offline-first multi-CSV upload decision.
- [`docs/adr/002-compound-ai-and-verifiable-synthetic-data.md`](../adr/002-compound-ai-and-verifiable-synthetic-data.md) — Compound AI (`DuckDB-Wasm` + local LLM) & synthetic statistical verifiability decision.
- [`docs/adr/003-in-house-local-compute-and-model-separation.md`](../adr/003-in-house-local-compute-and-model-separation.md) — In-house RX 6800 (`gfx1030`) compute stack & separate local Eval vs. Teacher model families.
- [`ml/scripts/smoke_gpu.py`](../../ml/scripts/smoke_gpu.py) — Reproducible verification script for Ollama GPU VRAM offload/throughput and 10-step bf16 LoRA training.

### CLI Commands Executed
```bash
# 1. Clone repo locally
git clone https://github.com/torcellite/longitudinal.git

# 2. Probe WSL2 Ollama GPU detection (confirmed CPU-only fallback under WSL2)
curl -s http://127.0.0.1:11434/api/version
journalctl -u ollama -n 40 --no-pager | grep -iE "gpu|vulkan|vram|cpu"

# 3. Validate smoke_gpu.py syntax & CLI help
python3 -m py_compile ml/scripts/smoke_gpu.py
python3 ml/scripts/smoke_gpu.py --help
```

#### Next Commands to Complete `#4` (Native Windows PowerShell)
```powershell
# A. Install Windows-native Ollama (uses RX 6800 Vulkan natively) & pull 14B teacher
winget install Ollama.Ollama
# Ensure OLLAMA_VULKAN=1 and OLLAMA_HOST=0.0.0.0:11434 (if calling from WSL2) in Windows env, then:
ollama pull qwen2.5-coder:14b
python3 ml/scripts/smoke_gpu.py --check-ollama --ollama-model qwen2.5-coder:14b

# B. Install Python 3.12 on Windows, install PyTorch ROCm nightly (TheRock gfx1030) + transformers + peft, then:
python ml/scripts/smoke_gpu.py --check-lora --lora-model Qwen/Qwen2.5-Coder-1.5B-Instruct --steps 10
```

### Roadblocks Hit & Overcome
| Roadblock | Root Cause | Resolution |
| :--- | :--- | :--- |
| Unsigned local `git commit` blocked by `main` ruleset | Branch protection ruleset enforces `required_signatures` on commits merging to `main` | Used GitHub's GraphQL `createCommitOnBranch` API authenticated as `torcellite-agy[bot]` (omitting custom author/committer overrides), producing atomic **Verified** GPG-signed commits. |
| `.github/workflows/` push restriction for GitHub Apps | `torcellite-agy` App currently lacks `workflows: write` permission | Configured `.pre-commit-config.yaml` + `.gitleaks.toml` for local/CI parity; GitHub Actions workflow YAML can be added once `workflows: write` is enabled or added directly by the repo owner. |
| Bespoke privacy script replaced during PR #2 review | Custom Python regex scanner duplicated standard tooling (`gitleaks` + `pre-commit-hooks`) | Swapped `scripts/privacy_guard.py` for `.pre-commit-config.yaml` (`pre-commit-hooks v6.0.0`, `gitleaks v8.30.1`) + `.gitleaks.toml`. |
| WSL2 Ollama `0.40.11` fell back to CPU (`total_vram="0 B"`) | WSL2 exposes `/dev/dxg` rather than native AMD Vulkan ICD / ROCm for consumer `gfx1030` | Documented empirical finding in `ADR-003`; switched inference target to native Windows Ollama (Vulkan) and provided `ml/scripts/smoke_gpu.py --check-ollama` to assert `size_vram > 0`. |

### Pertinent ML / Systems Takeaways
- **Verify hardware assumptions empirically before building pipelines:** A 2-second `journalctl -u ollama` check caught that WSL2 Ollama silently falls back to CPU (`total_vram="0 B"`) even when `OLLAMA_VULKAN=true`—saving hours of confusingly slow 14B inference later.
- **16 GB VRAM enables clean bf16 LoRA for 1.5B–3B students:** Skipping 4-bit `bitsandbytes` QLoRA avoids CUDA-specific AMD headaches and produces cleaner merged checkpoints prior to browser Q4 quantization.
