#!/usr/bin/env python3
"""Expand Stage 1 seed evals to 150-250 held-out cases via local Eval Model Family A (#7).

Run on bare-metal Linux with Ollama serving Family A (e.g., phi4:14b or gemma3:12b —
strictly separate from the Family B Qwen distillation teacher per ADR-003).
Every drafted candidate is deterministically validated against DuckDB before
acceptance and written as pretty-printed JSON (or JSONL if requested).
"""

from __future__ import annotations

import argparse
import json
import pathlib
import tempfile
import urllib.error
import urllib.request
from typing import Any

import duckdb

from evals.stage1.verify_evals import (
    load_eval_cases,
    profile_seed_from_id,
    rows_equal,
    write_eval_jsonl,
)
from ml.synth.duckdb_loader import SCHEMA_DDL, execute_readonly_sql, load_csv_dir_to_duckdb
from ml.synth.generator import generate_profile

CATEGORIES: tuple[str, ...] = (
    "cross_sheet_lagged_correlation",
    "device_isolation",
    "strength_volume_progression",
    "habit_adherence",
    "oura_sleep_analytics",
    "oura_daily_biometrics",
    "body_measurements",
    "cardio_analytics",
    "supplements_and_biomarkers",
    "qualitative_context",
)


def _ollama_json(base_url: str, model: str, prompt: str) -> dict[str, Any]:
    payload = json.dumps(
        {
            "model": model,
            "prompt": prompt,
            "format": "json",
            "stream": False,
            "options": {"temperature": 0.4, "num_predict": 1024},
        }
    ).encode("utf-8")
    req = urllib.request.Request(
        f"{base_url.rstrip('/')}/api/generate",
        data=payload,
        headers={"Content-Type": "application/json"},
        method="POST",
    )
    with urllib.request.urlopen(req, timeout=180) as resp:
        outer = json.loads(resp.read().decode("utf-8"))
    parsed = json.loads(outer["response"])
    if not isinstance(parsed, dict):
        raise ValueError("Expected JSON object from Ollama response")
    return parsed


def _build_draft_prompt(category: str) -> str:
    return (
        "Generate ONE novel longitudinal analytics evaluation case as strict JSON with keys: "
        "question, golden_sql, naive_trap_sql (or null), domain_traps (subset of DT-1..DT-6), "
        "required_caveats (subset of sample_size_n, small_n_warning, source_isolated, "
        "binary_sleep_proxy, naps_excluded, correlation_not_causation, skipped_excluded), "
        "difficulty (easy|medium|hard), notes.\n"
        f"Target category: {category}\n"
        f"Schema:\n{SCHEMA_DDL}\n"
        "Rules:\n"
        "- Write `question` in natural everyday language without leaking SQL/table/column/device "
        "hints (e.g., 'How does sleep affect my weight?').\n"
        "- NEVER generate spreadsheet-trivial single-table counts, averages, min/max, or simple "
        "filters (e.g., single-habit adherence %, simple supplement avg dose, simple RMR range).\n"
        "- Target genuine longitudinal insights: cross-table joins, multi-window lag thresholds "
        "(3d/7d/14d/28d or 14d/28d/90d), dose-phase or treatment effects, meal/habit consistency "
        "impacts, or multi-factor condition discovery (e.g., top drivers of good sleep/mood).\n"
        "- golden_sql MUST be valid read-only DuckDB SELECT/WITH SQL using exact column names.\n"
        "- Include a realistic `naive_trap_sql` that omits a key domain safeguard so divergence "
        "is deterministically testable.\n"
        "- Never mix DEXA-Lab and SmartScale-BIA in body_composition (DT-2).\n"
        "- Always filter skipped = FALSE for completed strength_sets volume_kg (DT-3).\n"
        "- Always exclude completed IS NULL for habits_daily adherence (DT-4).\n"
        "- Always filter sleep_type = 'long_sleep' for overnight sleep_periods averages (DT-6).\n"
        "- Cast string literals explicitly (e.g. ::wellbeing_level_enum) in ENUM range comparisons."
    )


def _validate_candidate(
    cand: dict[str, Any],
    con: duckdb.DuckDBPyConnection,
    seen_questions: set[str],
    case_id: str,
    profile_id: str,
    category: str,
) -> dict[str, Any] | None:
    question = str(cand.get("question", "")).strip()
    golden_sql = str(cand.get("golden_sql", "")).strip()
    if not question or not golden_sql or question.lower() in seen_questions:
        return None

    gold_res = execute_readonly_sql(con, golden_sql)
    if not gold_res["ok"] or gold_res["row_count"] == 0:
        return None

    trap_sql = cand.get("naive_trap_sql")
    if trap_sql:
        trap_res = execute_readonly_sql(con, str(trap_sql))
        if trap_res["ok"] and rows_equal(gold_res["rows"], trap_res["rows"], tol=0.01):
            return None

    return {
        "id": case_id,
        "profile_id": profile_id,
        "split": "eval",
        "category": category,
        "difficulty": cand.get("difficulty", "medium"),
        "question": question,
        "golden_sql": golden_sql,
        "naive_trap_sql": trap_sql,
        "domain_traps": cand.get("domain_traps", []),
        "required_caveats": cand.get("required_caveats", []),
        "numeric_tolerance": 0.02,
        "notes": cand.get("notes", ""),
    }


def _write_output(cases: list[dict[str, Any]], out_path: pathlib.Path) -> None:
    out_path.parent.mkdir(parents=True, exist_ok=True)
    if out_path.suffix == ".jsonl":
        write_eval_jsonl(cases, out_path)
    else:
        out_path.write_text(
            json.dumps(cases, indent=2, ensure_ascii=False) + "\n", encoding="utf-8"
        )


def _build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="Draft expanded held-out golden evals via local Family A model"
    )
    parser.add_argument(
        "--seed-path",
        type=pathlib.Path,
        default=pathlib.Path("evals/stage1/cases"),
    )
    parser.add_argument(
        "--out-path",
        type=pathlib.Path,
        default=pathlib.Path("evals/stage1/golden_v1.json"),
    )
    parser.add_argument("--ollama-url", default="http://127.0.0.1:11434")
    parser.add_argument(
        "--model",
        default="phi4:14b",
        help="Eval Family A model (must differ from Family B distillation teacher)",
    )
    parser.add_argument("--target-total", type=int, default=180)
    parser.add_argument(
        "--num-profiles",
        type=int,
        default=8,
        help="Held-out eval profiles (eval_000..eval_00N)",
    )
    return parser


def main() -> int:
    """CLI entrypoint expanding Stage 1 seed evals with DuckDB-verified candidates."""
    args = _build_parser().parse_args()
    accepted = load_eval_cases(args.seed_path)
    seen_q = {c["question"].strip().lower() for c in accepted}

    with tempfile.TemporaryDirectory() as tmp:
        work = pathlib.Path(tmp)
        conns: dict[str, duckdb.DuckDBPyConnection] = {}
        try:
            for i in range(args.num_profiles):
                pid = f"eval_{i:03d}"
                pdir = work / pid
                generate_profile(pdir, split="eval", seed=profile_seed_from_id(pid))
                conns[pid] = load_csv_dir_to_duckdb(pdir)

            attempt = 0
            while len(accepted) < args.target_total and attempt < args.target_total * 4:
                attempt += 1
                pid = f"eval_{attempt % args.num_profiles:03d}"
                cat = CATEGORIES[attempt % len(CATEGORIES)]
                try:
                    cand = _ollama_json(args.ollama_url, args.model, _build_draft_prompt(cat))
                except (urllib.error.URLError, TimeoutError, json.JSONDecodeError, ValueError):
                    continue
                record = _validate_candidate(
                    cand, conns[pid], seen_q, f"s1-gen-{len(accepted) + 1:03d}", pid, cat
                )
                if record is not None:
                    accepted.append(record)
                    seen_q.add(record["question"].lower())
                    if len(accepted) % 10 == 0:
                        print(
                            f"Accepted {len(accepted)}/{args.target_total} verified eval cases "
                            f"(attempts={attempt})"
                        )
        finally:
            for con in conns.values():
                con.close()

    _write_output(accepted, args.out_path)
    print(f"Wrote {len(accepted)} verified eval cases to {args.out_path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
