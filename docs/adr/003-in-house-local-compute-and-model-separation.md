# ADR-003: In-House Local Model Separation & AMD RX 6800 (`gfx1030`) Compute Stack

- **Status:** Accepted (Pending `#4` live Windows RX 6800 smoke-test verification)
- **Date:** 2026-12-20
- **Related Issues:** `#3`, `#4`

## Context
Longitudinal's Stage 1 fine-tuning and evaluation pipeline requires:
1. Generating a held-out **synthetic golden evaluation suite** (~150–250 hand-audited questions).
2. Running headless **baseline evaluations** on off-the-shelf 1.5B–4B models.
3. Generating **5,000–15,000 DuckDB-verified distillation trajectories** and fine-tuning a 1.5B–3B student model.

To keep the entire production and research workflow **100% in-house ($0 cloud/API spend)**, all inference and training run on the local development workstation: **Intel Core i5-13400, 32 GB RAM, AMD Radeon RX 6800 (`gfx1030`, RDNA 2, 16 GB VRAM)** running Windows + WSL2.

### Empirical Hardware Finding (Verified 2026-12-20)
Inspecting the pre-installed Ollama `0.40.11` service inside WSL2 confirmed that even with `OLLAMA_VULKAN=true`, WSL2 GPU discovery reports `total_vram="0 B"` and falls back to `library=cpu` because WSL2 exposes Direct3D (`/dev/dxg`) rather than a native AMD Vulkan ICD / ROCm driver for consumer RDNA 2 (`gfx1030`). Additionally, standard AMD ROCm Linux packages inside WSL2 are known to hang on consumer `gfx1030` tensor allocation.

## Decision
1. **Strict Model-Family Separation (Zero Teacher-Eval Leakage):**
   - **Eval Drafting Model (Family A):** Local 12B–14B (Q4) model from a distinct family—default candidate **Phi-4 14B (Q4)** or **Gemma 3 12B (Q4)**—paired with deterministic DuckDB verification and human auditing of a Stratified Audit Pack.
   - **Distillation Teacher Model (Family B):** Local 14B (Q4) coding-strong model from a **different** family—default candidate **Qwen 2.5-Coder 14B (Q4)** or **Qwen 3 14B (Q4)**—filtered via DuckDB execution rejection sampling.
   - **Student Model:** Compact **1.5B–3B** open model (e.g., `Qwen 2.5-Coder 1.5B/3B` or `Qwen 3 1.7B/4B`), quantized to **Q4_K_M / INT4** for browser deployment.
2. **Native Windows Vulkan Inference (Reachable from WSL2):**
   - Run **Ollama natively on Windows** with its built-in **Vulkan** backend (`OLLAMA_VULKAN=1`, bound so WSL2 scripts reach it cleanly), saturating the RX 6800's 16 GB VRAM for 1.5B–14B Q4 models with zero ROCm driver hacks.
3. **In-House bf16 LoRA Fine-Tuning (No `bitsandbytes` Required):**
   - Because 16 GB VRAM comfortably fits a **1.5B–3B** student in **bf16 LoRA** (`peft` + `trl` + gradient checkpointing, ~7–13 GB VRAM), we avoid CUDA-centric 4-bit `bitsandbytes` QLoRA dependencies altogether.
   - Run PyTorch training **natively on Windows (Python 3.12 venv)** using AMD ROCm nightly **`TheRock` `gfx1030` wheels** (or bare-metal Linux ROCm if dual-booted), gated by a 15-minute Day-1 10-step LoRA smoke test (`ml/scripts/smoke_gpu.py`, Issue `#4`).

## Consequences
### Positive
- **$0 direct API and cloud GPU spend:** Overnight distillation (5k–15k trajectories) and bounded autoresearch LoRA sweeps cost only electricity.
- **Unbiased evaluation:** Separating Family A (eval drafting) from Family B (distillation teacher) prevents inflating held-out scores via teacher phrasing mimicry.
- **Cleaner LoRA merges:** Training in bf16 LoRA avoids 4-bit dequantization/requantization drift before final Q4 browser quantization.

### Trade-Offs
- Windows native `TheRock` `gfx1030` wheels are nightly/community-tracked builds and require an upfront smoke test (`#4`) to verify stability before Stage 1 training.
- Teacher models are capped around 14B Q4 for fast single-GPU throughput (larger 32B models spill into 32 GB system RAM and run slower, though remain an option for overnight runs if needed).
