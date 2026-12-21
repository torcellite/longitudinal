# ADR-003: In-House Local Model Separation & Bare-Metal Linux RX 6800 (`gfx1030`) Compute Stack

- **Status:** Accepted (Pending `#4` live native-Linux RX 6800 smoke-test verification)
- **Date:** 2026-12-20
- **Related Issues:** `#3`, `#4`

## Context
Longitudinal's Stage 1 fine-tuning and evaluation pipeline requires:
1. Generating a held-out **synthetic golden evaluation suite** (~150–250 hand-audited questions).
2. Running headless **baseline evaluations** on off-the-shelf 1.5B–4B models.
3. Generating **5,000–15,000 DuckDB-verified distillation trajectories** and fine-tuning a 1.5B–3B student model.

To keep the entire production and research workflow **100% in-house ($0 cloud/API spend)** in a single unified environment, all inference, data pipelines, and training run on **bare-metal Linux** (dual-boot workstation: **Intel Core i5-13400, 32 GB RAM, AMD Radeon RX 6800 `gfx1030`, RDNA 2, 16 GB VRAM**).

### Why Bare-Metal Linux Over WSL2
Empirically probing Ollama `0.40.11` under WSL2 confirmed that even with `OLLAMA_VULKAN=true`, WSL2 reports `total_vram="0 B"` and falls back to CPU because WSL2 exposes `/dev/dxg` rather than a native AMD Vulkan ICD / ROCm kernel driver for consumer RDNA 2 (`gfx1030`). Running on Windows + WSL2 would also split PyTorch fine-tuning into a separate Windows Python environment relying on nightly `gfx1030` wheels while much of the open-source post-training stack (`trl` GRPO, `peft`, `llama.cpp`, Triton) is Linux-first. Booting into native Linux eliminates that split completely and makes all 32 GB of RAM and 16 GB of RX 6800 VRAM directly accessible to every tool.

## Decision
1. **Strict Model-Family Separation (Zero Teacher-Eval Leakage):**
   - **Eval Drafting Model (Family A):** Local 12B–14B (Q4) model from a distinct family—default candidate **Phi-4 14B (Q4)** or **Gemma 3 12B (Q4)**—paired with deterministic DuckDB verification and human auditing of a Stratified Audit Pack.
   - **Distillation Teacher Model (Family B):** Local 14B (Q4) coding-strong model from a **different** family—default candidate **Qwen 2.5-Coder 14B (Q4)** or **Qwen 3 14B (Q4)**—filtered via DuckDB execution rejection sampling.
   - **Student Model:** Compact **1.5B–3B** open model (e.g., `Qwen 2.5-Coder 1.5B/3B` or `Qwen 3 1.7B/4B`), quantized to **Q4_K_M / INT4** for browser deployment.
2. **Native Linux Local Inference (Ollama on RX 6800):**
   - Run **Ollama** natively on Linux using **Vulkan** (`OLLAMA_VULKAN=1`) or **ROCm** (`HSA_OVERRIDE_GFX_VERSION=10.3.0`), saturating the RX 6800's 16 GB VRAM directly on `http://127.0.0.1:11434`.
3. **Native Linux bf16 LoRA Fine-Tuning (No `bitsandbytes` Required):**
   - Because 16 GB VRAM comfortably fits a **1.5B–3B** student in **bf16 LoRA** (`peft` + `trl` + gradient checkpointing, ~7–13 GB VRAM), we avoid CUDA-centric 4-bit `bitsandbytes` QLoRA dependencies altogether.
   - Run standard **Linux PyTorch ROCm** wheels with `HSA_OVERRIDE_GFX_VERSION=10.3.0`, gated by a 15-minute Day-1 10-step LoRA smoke test (`ml/scripts/smoke_gpu.py`, Issue `#4`).

## Consequences
### Positive
- **Single unified Linux environment:** Git, DuckDB, Ollama, PyTorch ROCm (`transformers`/`peft`/`trl`), `llama.cpp` quantization, `pre-commit`/`gitleaks`, and the offline browser app toolchain all run natively in one OS with full 32 GB RAM and 16 GB VRAM.
- **$0 direct API and cloud GPU spend:** Overnight distillation (5k–15k trajectories) and bounded autoresearch LoRA sweeps cost only electricity.
- **Unbiased evaluation & cleaner merges:** Separating Family A (eval drafting) from Family B (distillation teacher) prevents teacher mimicry leakage, and bf16 LoRA avoids 4-bit requantization drift before final Q4 browser quantization.

### Trade-Offs
- Consumer RDNA 2 (`gfx1030`) requires setting `HSA_OVERRIDE_GFX_VERSION=10.3.0` for Linux ROCm PyTorch and verifying kernel stability via `ml/scripts/smoke_gpu.py` (`#4`) before long runs.
- Teacher models are capped around 14B Q4 for fast single-GPU throughput (larger 32B models spill into 32 GB system RAM and run slower, though remain an option for overnight runs if needed).
