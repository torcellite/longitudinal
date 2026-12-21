# Longitudinal — Concrete Execution Plan (M0 Foundation & M1 Stage 1)

This plan structures work for `torcellite/longitudinal`—aligned with [`README.md`](../README.md)—with **GitHub Milestones, Issues, and trackers scoped strictly to Milestone 0 (Foundation) and Milestone 1 (Stage 1: Personal Logging Format)**. No GitHub Milestones, Issues, or project trackers will be filed for Stage 2 or Stage 3 until Stage 1 completes ~1 month of real personal dogfooding.

All LLM inference (eval drafting, baseline evals, teacher distillation) and fine-tuning run **100% in-house on local hardware ($0 cloud/API spend)**.

---

## Active GitHub Milestones Scope

| GitHub Milestone | Scope | Tracked on GitHub? | Target Timeline |
| :--- | :--- | :---: | :--- |
| **M0 — Foundation** | Repo standards, `LICENSE`, `AGENTS.md` contracts, core ADRs, CI privacy guard, local RX 6800 compute smoke test | **Yes (Milestone + Issues)** | Day 1 (~0.5 day) |
| **M1 — Stage 1: Personal Logging Format** | Spec → Synthetic data & golden evals → Headless local LLM plausibility & fine-tuning → Offline browser app → ~1-month personal dogfooding | **Yes (Milestone + Issues)** | ~5–7 focused days (+ ~1 month dogfooding) |

*(Future roadmap stages—Stage 2 popular health ecosystems and Stage 3 arbitrary CSV collections—remain strictly prose placeholders in `README.md` with zero GitHub issues or trackers created until Stage 1 dogfooding concludes.)*

---

## In-House Hardware Profile & Local Compute Stack ($0 Spend)

Target development and training machine:
- **CPU:** 13th Gen Intel Core i5-13400 (10 cores)
- **RAM:** 32 GB host physical RAM (WSL2 allocated 15 GiB; bumpable to 24 GB via `~/.wslconfig` if needed)
- **Storage:** ~947 GB free
- **GPU:** **AMD Radeon RX 6800 (`gfx1030`, RDNA 2, 16 GB GDDR6 VRAM)** on Windows + WSL2

### Local Stack Design (Avoiding the RX 6800 `gfx1030` WSL2 Pitfall)
- **Local Inference (Eval Drafting, Baseline Evals, Teacher Distillation):** Run **Ollama / `llama.cpp` with the Vulkan backend** natively on Windows (callable directly from WSL2). Vulkan natively saturates the RX 6800's **16 GB VRAM** with zero ROCm hacks and fast token throughput for 1.5B–14B (Q4) models.
- **Two Distinct Local Model Families (Zero Leakage, $0 API Cost):**
  - **Eval Drafting Model (Family A):** e.g., **Phi-4 14B (Q4)** or **Gemma 3 12B (Q4)** (fits comfortably in 16 GB VRAM).
  - **Distillation Teacher Model (Family B):** e.g., **Qwen 2.5-Coder 14B** or **Qwen 3 14B (Q4)** (distinct model family from Family A; fits cleanly in 16 GB VRAM).
  - **Student Model:** **1.5B–3B** (e.g., `Qwen 2.5-Coder 1.5B/3B` or `Qwen 3 1.7B/4B`).
- **Local Fine-Tuning (bf16 LoRA — No `bitsandbytes` Needed):**
  - With **16 GB VRAM**, a **1.5B–3B student** trains cleanly with standard **bf16 LoRA (`peft` + `trl` + gradient checkpointing)** (~7–13 GB VRAM), avoiding CUDA-centric `bitsandbytes` QLoRA issues entirely.
  - **Important `gfx1030` WSL2 constraint:** Standard AMD ROCm packages inside WSL2 frequently hang on the first PyTorch GPU tensor op for consumer RDNA 2 (`gfx1030`). Therefore, **M0 includes a 15-minute GPU compute smoke test** targeting **native Windows PyTorch ROCm nightly (`TheRock` `gfx1030` wheels)** (or bare-metal Linux dual-boot if preferred), before writing training pipelines.

---

## Parallel Execution DAG & Validation-First Ordering

```mermaid
flowchart LR
    M0["Day 1: M0 Foundation + GPU Smoke Test + RFC 001 (Human Gate 1)"]

    subgraph P1["Days 2-3: Parallel Validation Track (No Browser UI Yet)"]
        direction TB
        T1["Agent A: Synthetic CSV Generator + Native DuckDB Loader"]
        T2["Agent B: Local Family-A Golden Eval Drafting + Critic Audit Pack"]
        T3["Agent C: Headless Local Eval Runner + 1.5B-4B Baseline via Ollama/Vulkan"]
    end

    G2["Human Gate 2: Stratified Eval Audit (~30 min) + Go/No-Go Baseline Review (~15 min)"]

    subgraph P2["Days 4-6: Parallel Local Fine-Tuning & Offline Browser Harness"]
        direction TB
        T4["Agent D (Autoresearch Loop): Local Family-B Teacher Distillation -> DuckDB Rejection Sampling -> Local bf16 LoRA -> Q4 Quant"]
        T5["Agent E (Web Track): Offline Vite App + DuckDB-Wasm Worker + WebLLM/wllama + Playwright Zero-Network CI"]
    end

    G3["Human Gate 3: Fine-Tuned Eval Diff Review (~20 min) + Offline Smoke Test on Personal CSVs (~20 min)"]
    DOG["~1 Month Personal Dogfooding (Verify WAI)"]

    M0 --> T1
    M0 --> T2
    M0 --> T3
    T1 --> G2
    T2 --> G2
    T3 --> G2
    G2 --> T4
    G2 --> T5
    T4 --> G3
    T5 --> G3
    G3 --> DOG
```

### Concrete Speedup Mechanisms
1. **Contract-first Day 1 freeze (`AGENTS.md` + `RFC 001`):** Lock exact CSV headers, DuckDB DDL, tool-call JSON schema (`run_sql`), and eval JSON format plus non-overlapping directory ownership (`ml/synth/`, `evals/stage1/`, `ml/train/`, `apps/web/`) so parallel subagents never conflict.
2. **Validate local GPU & LLM plausibility *before* touching UI:** Day 1 proves local RX 6800 Vulkan inference + PyTorch bf16 LoRA training work cleanly; Days 2–3 run headless DuckDB evals against off-the-shelf 1.5B–4B models before writing any browser UI or DuckDB-Wasm populators.
3. **Overlap local fine-tuning with offline browser build:** Once the tool-call JSON contract and plausibility gate pass, `Agent D` (local distillation + bf16 LoRA + Q4 quantization) and `Agent E` (offline browser app) run in parallel—plugging the fine-tuned Q4 artifact in at the end.
4. **Overnight local batch generation & autoresearch loops:** Since local inference costs $0/token on the RX 6800, teacher trajectory generation (5k–15k samples) and bounded LoRA sweeps can run unattended overnight with DuckDB rejection sampling keeping only verified wins.
5. **Machine-verifiable oracles on every PR:** Automated DuckDB SQL tests, synthetic ground-truth assertions, Playwright offline zero-network tests, and privacy/PII regex scans gate every PR before human review.

---

## Milestone 0 — Repo Foundation & Local Compute Verification *(Day 1, ~0.5 Day)*

**Goal:** Establish repo hygiene, core ADRs, privacy guardrails, agent contracts, and verify local RX 6800 inference + training readiness.

### Concrete Issues & Signed PRs
1. **Issue / PR 0.1 — Repo Hygiene, Templates & Privacy Guard (`agy/m0-repo-foundation`):**
   - MIT `LICENSE`, `.gitignore`, directory layout (`docs/adr/`, `docs/rfcs/`, `docs/logs/`, `evals/`, `ml/`, `apps/web/`).
   - GitHub Issue/PR templates, `docs/logs/TEMPLATE.md` (standard execution & learning logbook template), and labels (`stage-1`, `rfc`, `adr`, `eval`, `ml`, `web`).
   - Standard privacy & hygiene hooks (`.pre-commit-config.yaml` with `pre-commit-hooks` + `gitleaks` + `.gitleaks.toml`) blocking secrets, private Google Workspace URLs, non-synthetic emails, private data paths, and oversized binary artifacts.
   - `AGENTS.md`: directory ownership boundaries, signed-commit PR rules, logbook update protocol, and automated test gates for parallel subagents.
2. **Issue / PR 0.2 — Core ADRs (`agy/m0-core-adrs`):**
   - `ADR-001`: **Offline-First Multi-CSV Upload Architecture** (zero external connectivity after page load; universal support across export methodologies).
   - `ADR-002`: **Compound AI (`DuckDB-Wasm` + Fine-Tuned Local LLM) & Verifiable Synthetic Training Data** (statistical verifiability at creation time + exact local SQL execution).
   - `ADR-003`: **In-House Local Model Separation & RX 6800 Compute Stack** (distinct local open-weight model families for Eval Drafting vs. Teacher Distillation on Ollama/Vulkan + native Windows PyTorch `TheRock` `gfx1030` bf16 LoRA training).
3. **Issue 0.3 — Local RX 6800 Compute Smoke Test (`ml/scripts/smoke_gpu.py`):**
   - Verify native Windows Ollama (Vulkan) serves a 14B Q4 model at full RX 6800 speed and is reachable from WSL2 scripts.
   - Verify a 10-step **bf16 LoRA** smoke test on a 1.5B model executes cleanly on the RX 6800 (`gfx1030`) without hanging or OOM.

**Exit Criteria:** Privacy checks green, `ADR-001`–`003` and `AGENTS.md` merged, M0 + M1 GitHub Milestones created, and both local RX 6800 inference and 10-step LoRA smoke tests verified.

---

## Milestone 1 — Stage 1: Personal Logging Format *(~5–7 Focused Days + ~1 Month Dogfooding)*

**Goal:** Validate small-model plausibility headlessly, fine-tune a 1.5B–3B local student completely in-house for a personal data collection format, ship the offline browser app, and dogfood it for ~1 month.

### Phase 1.1 — Spec & Interface Freeze *(Day 1)*
- **Issue 1.1 (`RFC 001` — Stage 1 Personal Format Spec):**
  - Specify expected CSV inputs, DuckDB normalization rules, and explicit domain-trap invariants (rolling pre-observation windows, isolating incompatible measurement devices, filtering skipped session placeholders, distinguishing untracked `NULL` vs. missed `FALSE`, and joining free-text notes).
  - Freeze the **tool-call JSON contract** (`run_sql`) and **eval JSON schema**.

### Phase 1.2 — Parallel Plausibility Validation *(Days 2–3 — Headless Only, No Browser UI)*
- **Issue 1.2 (Track A — `ml/synth/`):** Build the deterministic **Synthetic Longitudinal CSV Generator** + native Python **DuckDB Loader** producing multi-CSV user histories with planted statistical ground truth (lagged sleep→weight signals, null-effect controls, device offsets, sparse weigh-ins, skipped workouts, synthetic notes) and unit tests verifying exact planted statistics.
- **Issue 1.3 (Track B — `evals/stage1/`):** Draft **~150–250 held-out synthetic golden eval questions** across 5–10 synthetic profiles using local **Model Family A** (via Ollama/Vulkan). Run an automated **Critic Subagent** that executes every SQL query in DuckDB, verifies domain traps break naive SQL, and generates a compact **Stratified Audit Pack (~25–30 representative + edge-case rows)** for fast human review.
- **Issue 1.4 (Track C — `ml/eval/`):** Build the **Headless Local Eval Runner** (DuckDB + JSON-grammar constrained tool calling against local Ollama/Vulkan) and benchmark off-the-shelf **1.5B–4B** open models. Generate a categorized failure taxonomy and populate Row 1 of the `README.md` Benchmark Scoreboard.

> **Go/No-Go Plausibility Gate:** Confirm small local models (1.5B–4B) hit plausible baseline SQL competence and failures are systematically addressable via local fine-tuning **before building any browser UI or DuckDB-Wasm populators**.

### Phase 1.3 — Parallel In-House Fine-Tuning & Offline Browser App *(Days 4–6)*
- **Issue 1.5 (Track D — `ml/distill/`, `ml/train/`, `ml/export/` — Local Autoresearch Loop):**
  1. Generate **5,000–15,000 verified multi-step trajectories** across 100–200 synthetic profiles locally overnight using **Model Family B** (distinct from Eval Family A) via Ollama/Vulkan, filtered through automated **DuckDB execution rejection sampling** and domain-trap checks.
  2. Run bounded **bf16 LoRA SFT** sweeps on a **1.5B–3B** student on the RX 6800 (assistant-only loss masking, gradient checkpointing), merge adapters, quantize to **Q4_K_M / INT4** (`GGUF` + `MLC`/`ONNX`), and verify FP16 vs. Q4 parity on the held-out golden eval suite.
  3. Run optional **RLVR (GRPO)** / **DPO** polish locally if specific failure buckets remain after SFT.
  4. Update `README.md` Benchmark Scoreboard with reproducible metrics.
- **Issue 1.6 (Track E — `apps/web/` — Offline Browser Harness):**
  1. Build static Vite/TS app with multi-file CSV drag-and-drop + bundled synthetic CSV demo pack.
  2. Wire **`DuckDB-Wasm`** in a Web Worker with deterministic Stage 1 CSV normalizers verified byte-for-byte against native Python DuckDB test fixtures.
  3. Integrate **WebLLM** (WebGPU primary) + **wllama / Transformers.js** (WASM CPU fallback) with grammar/JSON-schema constrained decoding, rendering executed SQL, result table/chart, and answer.
  4. Add automated **Playwright offline CI test**: loads app, cuts network completely, uploads synthetic CSVs, executes queries, and asserts zero outbound network calls + exact query parity.
  5. Deploy static site (GitHub Pages / Cloudflare Pages with `COOP`/`COEP` headers) + host quantized weights (Hugging Face Hub / Cloudflare R2).

### Phase 1.4 — Personal Dogfooding Gate *(~1 Month)*
- Export live trackers as CSVs, turn off internet connectivity after page load, and use Longitudinal organically for ~1 month to verify it is working as intended (WAI) before scoping any future stages.

**Exit Criteria:** Fine-tuned 1.5B–3B Q4 student outperforms the off-the-shelf baseline on Exec Accuracy & Domain-Trap Pass Rate; runs offline in desktop browser (WebGPU + CPU WASM fallback); passes ~1 month of real personal dogfooding.

---

## Human-in-the-Loop Checkpoints & Agent Verification Accelerators

Human involvement stays focused on **high-leverage engineering and ML judgment (~2.5–3.5 hours total across M0 + M1)**. Every checkpoint uses an agent-prepared accelerator to remove manual drudgery:

| Checkpoint | Timing | Human Role (Est. Time) | How Agents Speed Up Verification |
| :--- | :--- | :--- | :--- |
| **1. Foundation, GPU Setup & Spec Sign-Off** | Day 1 | Review & approve M0 PRs + `RFC 001`; verify Windows Ollama (Vulkan) + PyTorch `TheRock` `gfx1030` setup (~30 min) | Agent attaches a **1-page Decision Summary** per PR highlighting only trade-offs/open questions and provides copy-paste smoke-test commands verifying RX 6800 throughput + 10-step LoRA health. |
| **2. Golden Eval Suite Audit** | Day 2–3 | Confirm eval questions match real queries & statistical caveats are sound (~30–45 min) | A **Critic Subagent** deterministically executes all ~150–250 SQL queries in DuckDB, verifies naive SQL *fails* each domain trap, flags ambiguous rows, and compiles a **Stratified Audit Pack (~25–30 representative + edge-case rows)** so you audit *patterns & traps* in 30 min instead of reading 200 raw JSONL lines. |
| **3. Baseline Go/No-Go Gate** | Day 3 | Verify baseline failure modes justify fine-tuning and green-light Phase 1.3 (~15 min) | Agent emits a **Failure Taxonomy Report** clustering every error into crisp buckets (syntax, rolling window, skipped sessions, device mixing, small-`n` caveat) with 2 concrete examples per bucket. |
| **4. Fine-Tuned & Quantized Diff Review** | Day 5 | Review bf16 vs. Q4 student vs. baseline results; approve shipping weights (~20 min) | Agent generates a **Side-by-Side Regression Diff Table** showing exact fail→pass wins, any pass→fail regressions, bf16→Q4 quantization delta, and measured RAM/tok-s—highlighting only anomalies. |
| **5. Offline Personal CSV Smoke Test** | Day 6 | Test the app offline on private exported CSVs (~20 min) | Agent runs **Playwright zero-network tests**, **Python DuckDB vs. DuckDB-Wasm parity tests**, and **chat-template parity tests** beforehand so manual testing only checks real UX feel and domain answer quality. |

### Per-Milestone / Effort Learning & Execution Logbooks (`docs/logs/`)

To enable asynchronous progress tracking and hands-on ML/systems learning **without slowing down parallel execution**, the orchestrator maintains a dedicated Markdown logbook per milestone/effort (following [`docs/logs/TEMPLATE.md`](logs/TEMPLATE.md)):

1. **Synopsis & Steps Taken:** High-level summary of what the orchestrator/subagents aimed to achieve, ordered steps taken (including parallel tracks), and verified outcomes/metrics.
2. **Technical Details & Reproducibility Log:**
   - **Code & Artifact References:** Direct links to generated files, PRs, commits, configs, and benchmark outputs.
   - **CLI Commands Executed:** Exact reproducible commands (sanitized—never tokens or secrets).
   - **Roadblocks Hit & Overcome:** Concrete bugs, hardware quirks (e.g., RX 6800 `gfx1030`), SQL traps, or runtime mismatches encountered, along with root cause and resolution.
   - **Pertinent ML / Systems Takeaways:** Brief notes explaining *why* specific technical decisions worked.

---

## Estimated Direct Spend (M0 + M1)

| Item | Spend | Notes |
| :--- | :--- | :--- |
| **Eval Drafting, Baseline & Teacher Distillation** | **$0** | 100% local on RX 6800 (16 GB VRAM) via Ollama/Vulkan |
| **Fine-Tuning (bf16 LoRA SFT + Optional GRPO)** | **$0** | 100% local on RX 6800 (16 GB VRAM) via Windows native PyTorch ROCm (`TheRock`) or native Linux |
| **Hosting (Static Web App + Q4 Weights)** | **~$0 / month** | GitHub Pages / Cloudflare Pages + HF Hub / Cloudflare R2 |
| **Total Direct Spend** | **$0** | Electricity only |
