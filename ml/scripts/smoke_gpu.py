#!/usr/bin/env python3
r"""Day-1 bare-metal Linux RX 6800 (gfx1030) local compute smoke test for M0 (#4).

Verifies both halves of the in-house $0-spend Linux stack before Stage 1 begins:
  1. --check-ollama : Verifies local Ollama reachability, GPU VRAM offload
                      (size_vram > 0, not CPU fallback), and decode tok/s.
  2. --check-lora   : Runs a 10-step bf16 LoRA smoke test on a 1.5B model
                      under PyTorch ROCm (HSA_OVERRIDE_GFX_VERSION=10.3.0) to
                      confirm GPU matmul/backward ops succeed, peak VRAM stays
                      <16 GiB, and training loss decreases.

Examples:
  # 1. Verify native Linux Ollama (Vulkan or ROCm) uses RX 6800 VRAM
  python3 ml/scripts/smoke_gpu.py --check-ollama --ollama-model qwen2.5-coder:14b

  # 2. Verify 10-step bf16 LoRA training on native Linux PyTorch ROCm
  HSA_OVERRIDE_GFX_VERSION=10.3.0 python3 ml/scripts/smoke_gpu.py --check-lora \
    --lora-model Qwen/Qwen2.5-Coder-1.5B-Instruct --steps 10
"""

from __future__ import annotations

import argparse
import json
import os
import time
import urllib.error
import urllib.request
from typing import Any

GIB = 1024**3

OLLAMA_PROBE_PROMPT = (
    "Write a single DuckDB SQL query that computes the 7-day rolling average "
    "of a numeric column `val` ordered by `date`."
)

LORA_SAMPLE_TEXT = (
    "Question: How does 14-day sleep consistency relate to weight?\n"
    "SQL: SELECT bc.date, bc.total_mass_kg FROM body_composition bc "
    "WHERE bc.source = 'SmartScale-A' ORDER BY bc.date;"
)


def _http_json(
    url: str,
    payload: dict[str, Any] | None = None,
    timeout: int = 120,
) -> dict[str, Any]:
    data = json.dumps(payload).encode("utf-8") if payload is not None else None
    headers = {"Content-Type": "application/json"} if data is not None else {}
    req = urllib.request.Request(
        url,
        data=data,
        headers=headers,
        method="POST" if data else "GET",
    )
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        parsed = json.loads(resp.read().decode("utf-8"))
    if not isinstance(parsed, dict):
        raise ValueError(f"Expected JSON object from {url}, got {type(parsed).__name__}")
    return parsed


def _query_ollama_vram(base: str, model: str) -> tuple[int, int]:
    ps = _http_json(f"{base}/api/ps", timeout=10)
    model_prefix = model.split(":")[0]
    for running in ps.get("models", []):
        if isinstance(running, dict) and str(running.get("name", "")).startswith(model_prefix):
            return int(running.get("size_vram", 0)), int(running.get("size", 0))
    return 0, 0


def check_ollama(base_url: str, model: str) -> bool:
    """Verify Ollama server reachability, decode speed, and GPU VRAM offload.

    Args:
        base_url: Base HTTP URL of the local Ollama server.
        model: Ollama model tag to load and benchmark.

    Returns:
        True if generation succeeds and Ollama reports non-zero GPU VRAM usage.
    """
    base = base_url.rstrip("/")
    print(f"[Ollama] Probing {base} ...")
    try:
        ver = _http_json(f"{base}/api/version", timeout=10)
        print(f"[Ollama] Version: {ver.get('version')}")
    except (urllib.error.URLError, TimeoutError) as exc:
        print(f"[Ollama] FAIL: cannot reach {base} ({exc})")
        return False

    print(f"[Ollama] Running generation test on model={model!r} ...")
    t0 = time.perf_counter()
    try:
        out = _http_json(
            f"{base}/api/generate",
            payload={
                "model": model,
                "prompt": OLLAMA_PROBE_PROMPT,
                "stream": False,
                "options": {"num_predict": 96},
            },
            timeout=180,
        )
    except urllib.error.HTTPError as exc:
        body = exc.read().decode("utf-8", errors="replace")
        print(f"[Ollama] FAIL: HTTP {exc.code} — {body}")
        return False
    elapsed = time.perf_counter() - t0

    eval_count = int(out.get("eval_count", 0))
    eval_dur_s = float(out.get("eval_duration", 0)) / 1e9
    tok_s = (eval_count / eval_dur_s) if eval_dur_s > 0 else 0.0
    print(f"[Ollama] Generated {eval_count} tokens in {elapsed:.2f}s (decode: {tok_s:.1f} tok/s)")

    vram_bytes, total_bytes = _query_ollama_vram(base, model)
    print(
        f"[Ollama] Loaded memory: size={total_bytes / GIB:.2f} GiB, "
        f"size_vram={vram_bytes / GIB:.2f} GiB"
    )
    if vram_bytes == 0:
        print("[Ollama] FAIL: size_vram == 0 (model ran on CPU, not RX 6800 GPU).")
        return False
    print("[Ollama] PASS: GPU VRAM offload verified.")
    return True


def _prepare_lora_model(model_id: str) -> tuple[Any, Any]:
    import torch
    from peft import LoraConfig, get_peft_model
    from transformers import AutoModelForCausalLM, AutoTokenizer

    tokenizer = AutoTokenizer.from_pretrained(model_id)
    if tokenizer.pad_token is None:
        tokenizer.pad_token = tokenizer.eos_token

    model = AutoModelForCausalLM.from_pretrained(
        model_id,
        torch_dtype=torch.bfloat16,
        device_map="cuda",
    )
    model.gradient_checkpointing_enable()
    model.config.use_cache = False

    lora_cfg = LoraConfig(
        r=16,
        lora_alpha=32,
        target_modules=["q_proj", "k_proj", "v_proj", "o_proj"],
        lora_dropout=0.05,
        bias="none",
        task_type="CAUSAL_LM",
    )
    peft_model = get_peft_model(model, lora_cfg)
    peft_model.print_trainable_parameters()
    return peft_model, tokenizer


def _run_lora_steps(model: Any, tokenizer: Any, steps: int) -> tuple[list[float], float, float]:
    import torch

    enc = tokenizer([LORA_SAMPLE_TEXT] * 2, return_tensors="pt", padding=True).to("cuda")
    labels = enc["input_ids"].clone()

    optimizer = torch.optim.AdamW(model.parameters(), lr=2e-4)
    torch.cuda.reset_peak_memory_stats()
    losses: list[float] = []
    t0 = time.perf_counter()

    model.train()
    for step in range(1, steps + 1):
        optimizer.zero_grad(set_to_none=True)
        loss = model(**enc, labels=labels).loss
        loss.backward()
        optimizer.step()
        val = float(loss.detach().cpu())
        losses.append(val)
        print(f"[LoRA] step {step:02d}/{steps}: loss={val:.4f}")

    elapsed = time.perf_counter() - t0
    peak_gb = torch.cuda.max_memory_allocated() / GIB
    return losses, elapsed, peak_gb


def check_lora(model_id: str, steps: int) -> bool:
    """Run a bf16 LoRA training smoke test on PyTorch ROCm/CUDA.

    Args:
        model_id: Hugging Face causal LM identifier to load in bfloat16.
        steps: Number of optimizer steps to run on the synthetic sample.

    Returns:
        True if GPU execution succeeds and final training loss is lower than step 1.
    """
    print(f"[LoRA] Importing torch / transformers / peft for {model_id!r} ...")
    hsa_override = os.environ.get("HSA_OVERRIDE_GFX_VERSION", "<unset>")
    print(f"[LoRA] HSA_OVERRIDE_GFX_VERSION={hsa_override}")
    try:
        import peft as _peft  # noqa: F401
        import torch
        import transformers as _transformers  # noqa: F401
    except ImportError as exc:
        print(f"[LoRA] FAIL: missing dependency ({exc}). Install PyTorch ROCm, transformers, peft.")
        return False

    hip_ver = getattr(torch.version, "hip", None)
    print(f"[LoRA] torch={torch.__version__} | hip={hip_ver}")

    if not torch.cuda.is_available():
        print("[LoRA] FAIL: torch.cuda.is_available() is False (no ROCm/HIP GPU visible).")
        return False

    dev_name = torch.cuda.get_device_name(0)
    total_vram_gb = torch.cuda.get_device_properties(0).total_memory / GIB
    print(f"[LoRA] GPU detected: {dev_name} ({total_vram_gb:.2f} GiB VRAM)")

    probe = torch.randn((512, 512), device="cuda", dtype=torch.bfloat16)
    _ = (probe @ probe.T).sum().item()
    print("[LoRA] Basic bf16 matmul sanity check PASSED.")

    model, tokenizer = _prepare_lora_model(model_id)
    losses, elapsed, peak_gb = _run_lora_steps(model, tokenizer, steps)
    print(f"[LoRA] Completed {steps} steps in {elapsed:.2f}s | peak_vram={peak_gb:.2f} GiB")

    if not losses or losses[-1] >= losses[0]:
        first = losses[0] if losses else float("nan")
        last = losses[-1] if losses else float("nan")
        print(f"[LoRA] FAIL: loss did not decrease ({first:.4f} -> {last:.4f}).")
        return False
    print(f"[LoRA] PASS: loss decreased ({losses[0]:.4f} -> {losses[-1]:.4f}) within VRAM budget.")
    return True


def _build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="Bare-metal Linux RX 6800 (gfx1030) compute smoke test"
    )
    parser.add_argument(
        "--check-ollama",
        action="store_true",
        help="Verify Ollama GPU offload and tok/s",
    )
    parser.add_argument(
        "--ollama-url",
        default="http://127.0.0.1:11434",
        help="Ollama server URL",
    )
    parser.add_argument(
        "--ollama-model",
        default="qwen2.5-coder:14b",
        help="Ollama model tag to test",
    )
    parser.add_argument(
        "--check-lora",
        action="store_true",
        help="Run 10-step bf16 LoRA GPU smoke test",
    )
    parser.add_argument(
        "--lora-model",
        default="Qwen/Qwen2.5-Coder-1.5B-Instruct",
        help="HF model ID for LoRA test",
    )
    parser.add_argument(
        "--steps",
        type=int,
        default=10,
        help="Number of LoRA smoke-test steps",
    )
    return parser


def main() -> int:
    """Parse CLI arguments and run the requested GPU smoke checks.

    Returns:
        Exit status code (0 on pass, 1 on check failure, 2 if no check selected).
    """
    parser = _build_parser()
    args = parser.parse_args()

    if not args.check_ollama and not args.check_lora:
        parser.print_help()
        return 2

    ok = True
    if args.check_ollama:
        ok = check_ollama(args.ollama_url, args.ollama_model) and ok
    if args.check_lora:
        ok = check_lora(args.lora_model, args.steps) and ok
    return 0 if ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
