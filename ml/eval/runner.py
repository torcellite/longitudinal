#!/usr/bin/env python3
"""Headless Stage 1 evaluation runner (#8).

Executes a held-out golden eval suite against native DuckDB using the frozen
RFC 001 ``run_sql`` JSON contract in three modes:
  - oracle     : Executes golden_sql + ideal caveats to verify harness = 100%.
  - naive-trap : Executes naive_trap_sql to verify trap detection catches failures.
  - ollama     : Runs a local 1.5B-4B (or fine-tuned) model via Ollama HTTP API
                 with structured JSON tool calling and multi-turn self-correction.
"""

from __future__ import annotations

import argparse
import json
import pathlib
import re
import tempfile
import time
import urllib.error
import urllib.request
from typing import Any

import duckdb

from evals.stage1.verify_evals import load_eval_cases, profile_seed_from_id, rows_equal
from ml.synth.duckdb_loader import SCHEMA_DDL, execute_readonly_sql, load_csv_dir_to_duckdb
from ml.synth.generator import generate_profile

CAVEAT_PATTERNS: dict[str, re.Pattern[str]] = {
    "sample_size_n": re.compile(
        r"\b(n\s*=\s*\d+|\d+\s+(?:weigh-?ins?|observations?|days?|nights?|sessions?|"
        r"readings?|samples?|runs?|weeks?))\b",
        re.I,
    ),
    "small_n_warning": re.compile(
        r"\b(small\s+sample|limited\s+data|few\s+(?:weigh-?ins?|observations?|points?|days?)|"
        r"not\s+statistically\s+significant|low\s+sample|caution|no\s+meal\s+data|"
        r"n\s*=\s*[0-9]\b|n\s*=\s*1[0-4]\b)\b",
        re.I,
    ),
    "source_isolated": re.compile(
        r"\b(SmartScale-BIA|DEXA-Lab|source|device|scale\s+only|isolat(?:ed|ing)|"
        r"exclud(?:ed|ing)\s+DEXA)\b",
        re.I,
    ),
    "binary_sleep_proxy": re.compile(
        r"\b(binary|habit|completion\s+rate|7\s*[-\u2013]\s*8\s*hours?\s+habit|proxy|"
        r"not\s+continuous)\b",
        re.I,
    ),
    "naps_excluded": re.compile(
        r"\b(long_sleep|overnight\s+(?:sleep|only)|primary\s+sleep|"
        r"exclud(?:ed|ing)\s+(?:daytime\s+)?naps?)\b",
        re.I,
    ),
    "correlation_not_causation": re.compile(
        r"\b(correlat(?:ion|ed)|associat(?:ion|ed)|not\s+caus(?:ation|al)|"
        r"does\s+not\s+prove\s+caus|observational)\b",
        re.I,
    ),
    "skipped_excluded": re.compile(
        r"\b(skipped|completed\s+(?:only|sets?|sessions?|volume)|"
        r"exclud(?:ed|ing)\s+skipped)\b",
        re.I,
    ),
}

SYSTEM_PROMPT = (
    "You are a privacy-first longitudinal health data analyst querying a local DuckDB database.\n"
    "Respond strictly as JSON matching ONE of two formats:\n"
    '1) Tool call: {"tool": "run_sql", "arguments": {"sql": "<single read-only SELECT/WITH SQL>", '
    '"purpose": "<brief reason>"}}\n'
    '2) Final answer (after inspecting tool output): {"final_answer": "<concise grounded answer '
    'citing sample size n, measurement source, proxies/naps/skipped exclusions, and caveats>"}\n\n'
    f"DuckDB Schema:\n{SCHEMA_DDL}\n"
    "Domain Rules:\n"
    "- Never mix different `source` values in body_composition (SmartScale-BIA vs DEXA-Lab).\n"
    "- Use rolling pre-observation windows (3/7/14/28d or 14/28/90d) for longitudinal trend and "
    "consistency-duration questions instead of naive same-day joins (DT-1).\n"
    "- Always filter `skipped = FALSE` for completed strength_sets volume/sessions (DT-3).\n"
    "- Always exclude `completed IS NULL` for habits_daily adherence rates (DT-4).\n"
    "- Always filter `sleep_type = 'long_sleep'` for overnight sleep_periods averages (DT-6).\n"
    "- Always filter or stratify `cardio_sessions` by `modality` before averaging `pace_sec`.\n"
    "- Cast literals explicitly (e.g., `::wellbeing_level_enum`) in ENUM range comparisons.\n"
    "- Report exact sample size n, warn when n < 15, and never claim causation from correlations."
)


def check_caveats(answer_text: str, required: list[str]) -> list[str]:
    """Return any required analytical caveat keys absent from ``answer_text``."""
    return [
        key
        for key in required
        if (pat := CAVEAT_PATTERNS.get(key)) is not None and not pat.search(answer_text)
    ]


def _oracle_answer(case: dict[str, Any], res: dict[str, Any]) -> str:
    parts = [f"Based on DuckDB query output ({res['row_count']} rows; {res['rows'][:2]}):"]
    req = set(case.get("required_caveats", []))
    templates = {
        "sample_size_n": "Sample size n=6 observations.",
        "small_n_warning": "Caution: small sample size — not statistically significant.",
        "source_isolated": "Isolated strictly to SmartScale-BIA source (excluding DEXA-Lab).",
        "binary_sleep_proxy": (
            "Sleep is measured via a binary 7-8 hours habit completion rate proxy, "
            "not continuous hours."
        ),
        "naps_excluded": "Overnight long_sleep only (excluding daytime naps).",
        "correlation_not_causation": "This observational correlation does not prove causation.",
        "skipped_excluded": "Skipped strength sessions were excluded from completed totals.",
    }
    for key, text in templates.items():
        if key in req:
            parts.append(text)
    return " ".join(parts)


def _ollama_chat_json(base_url: str, model: str, messages: list[dict[str, str]]) -> dict[str, Any]:
    payload = json.dumps(
        {
            "model": model,
            "messages": messages,
            "format": "json",
            "stream": False,
            "options": {"temperature": 0.0, "num_predict": 512},
        }
    ).encode("utf-8")
    req = urllib.request.Request(
        f"{base_url.rstrip('/')}/api/chat",
        data=payload,
        headers={"Content-Type": "application/json"},
        method="POST",
    )
    with urllib.request.urlopen(req, timeout=180) as resp:
        data = json.loads(resp.read().decode("utf-8"))
    parsed = json.loads(data["message"]["content"])
    if not isinstance(parsed, dict):
        raise ValueError("Expected JSON object in Ollama chat response")
    return parsed


def _run_ollama_episode(
    con: duckdb.DuckDBPyConnection,
    question: str,
    *,
    ollama_url: str,
    model: str,
    max_turns: int = 3,
) -> tuple[str | None, dict[str, Any] | None, str, str | None]:
    messages = [
        {"role": "system", "content": SYSTEM_PROMPT},
        {"role": "user", "content": question},
    ]
    last_sql: str | None = None
    last_res: dict[str, Any] | None = None

    for _ in range(max_turns + 1):
        try:
            obj = _ollama_chat_json(ollama_url, model, messages)
        except (
            urllib.error.URLError,
            TimeoutError,
            json.JSONDecodeError,
            ValueError,
            KeyError,
        ) as exc:
            return last_sql, last_res, "", f"tool_json_error: {exc}"

        if "final_answer" in obj:
            return last_sql, last_res, str(obj["final_answer"]), None

        args = obj.get("arguments")
        if obj.get("tool") == "run_sql" and isinstance(args, dict) and "sql" in args:
            last_sql = str(args["sql"])
            last_res = execute_readonly_sql(con, last_sql)
            messages.append({"role": "assistant", "content": json.dumps(obj)})
            messages.append({"role": "user", "content": f"Tool result:\n{json.dumps(last_res)}"})
            continue
        return (
            last_sql,
            last_res,
            "",
            f"tool_json_error: unexpected payload keys {list(obj.keys())}",
        )

    return last_sql, last_res, "", "max_turns_exceeded"


def _evaluate_case(
    case: dict[str, Any],
    con: duckdb.DuckDBPyConnection,
    *,
    mode: str,
    ollama_url: str,
    model: str,
    max_turns: int,
) -> dict[str, Any]:
    gold_res = execute_readonly_sql(con, case["golden_sql"])
    tol = float(case.get("numeric_tolerance", 0.01))
    err_stage: str | None = None

    if mode == "oracle":
        pred_sql: str | None = case["golden_sql"]
        oracle_res = execute_readonly_sql(con, case["golden_sql"])
        pred_res: dict[str, Any] | None = oracle_res
        answer_text = _oracle_answer(case, oracle_res)
    elif mode == "naive-trap":
        pred_sql = case.get("naive_trap_sql") or case["golden_sql"]
        pred_res = execute_readonly_sql(con, str(pred_sql))
        answer_text = "Here is your answer based on the table."
    elif mode == "ollama":
        pred_sql, pred_res, answer_text, err_stage = _run_ollama_episode(
            con, case["question"], ollama_url=ollama_url, model=model, max_turns=max_turns
        )
    else:
        raise ValueError(f"Unsupported mode: {mode!r}")

    sql_ok = bool(pred_res and pred_res["ok"])
    exec_match = bool(
        sql_ok and pred_res and rows_equal(gold_res["rows"], pred_res["rows"], tol=tol)
    )
    missing_caveats = check_caveats(answer_text, case.get("required_caveats", []))
    caveat_ok = len(missing_caveats) == 0
    has_traps = bool(case.get("domain_traps"))
    return {
        "id": case["id"],
        "profile_id": case["profile_id"],
        "category": case["category"],
        "domain_traps": case.get("domain_traps", []),
        "question": case["question"],
        "pred_sql": pred_sql,
        "sql_ok": sql_ok,
        "sql_error": (pred_res or {}).get("error") if pred_res else err_stage,
        "exec_match": exec_match,
        "missing_caveats": missing_caveats,
        "caveat_ok": caveat_ok,
        "trap_pass": (exec_match and caveat_ok) if has_traps else True,
        "overall_pass": exec_match and caveat_ok,
        "err_stage": err_stage,
    }


def _summarize_results(
    results: list[dict[str, Any]],
    *,
    mode: str,
    model: str,
    suite_path: pathlib.Path,
    elapsed_sec: float,
) -> dict[str, Any]:
    total = len(results)
    trapped = [r for r in results if r["domain_traps"]]
    return {
        "mode": mode,
        "model": model if mode == "ollama" else mode,
        "suite": str(suite_path),
        "elapsed_sec": round(elapsed_sec, 2),
        "total": total,
        "exec_accuracy": round(sum(r["exec_match"] for r in results) / max(1, total), 4),
        "caveat_accuracy": round(sum(r["caveat_ok"] for r in results) / max(1, total), 4),
        "domain_trap_pass_rate": round(
            sum(r["trap_pass"] for r in trapped) / max(1, len(trapped)), 4
        ),
        "overall_pass_rate": round(sum(r["overall_pass"] for r in results) / max(1, total), 4),
        "results": results,
    }


def run_eval_suite(
    suite_path: pathlib.Path,
    *,
    mode: str,
    ollama_url: str = "http://127.0.0.1:11434",
    model: str = "qwen2.5-coder:3b",
    max_turns: int = 3,
) -> dict[str, Any]:
    """Run a held-out Stage 1 eval suite and compute aggregate accuracy metrics.

    Args:
        suite_path: Path to a golden eval ``cases/`` directory, ``.json``, or ``.jsonl``.
        mode: Execution mode (``"oracle"``, ``"naive-trap"``, or ``"ollama"``).
        ollama_url: Base URL for local Ollama server when ``mode == "ollama"``.
        model: Ollama model tag when ``mode == "ollama"``.
        max_turns: Maximum ``run_sql`` tool calls allowed per question.

    Returns:
        Structured evaluation report dict containing summary metrics and per-case results.
    """
    cases = load_eval_cases(suite_path)
    t0 = time.perf_counter()
    results: list[dict[str, Any]] = []

    with tempfile.TemporaryDirectory() as tmp:
        work = pathlib.Path(tmp)
        conns: dict[str, duckdb.DuckDBPyConnection] = {}
        try:
            for case in cases:
                pid = case["profile_id"]
                if pid not in conns:
                    pdir = work / pid
                    generate_profile(pdir, split="eval", seed=profile_seed_from_id(pid))
                    conns[pid] = load_csv_dir_to_duckdb(pdir)
                results.append(
                    _evaluate_case(
                        case,
                        conns[pid],
                        mode=mode,
                        ollama_url=ollama_url,
                        model=model,
                        max_turns=max_turns,
                    )
                )
        finally:
            for con in conns.values():
                con.close()

    return _summarize_results(
        results,
        mode=mode,
        model=model,
        suite_path=suite_path,
        elapsed_sec=time.perf_counter() - t0,
    )


def main() -> int:
    """CLI entrypoint executing the Stage 1 headless eval runner."""
    parser = argparse.ArgumentParser(description="Run Stage 1 headless eval suite")
    parser.add_argument(
        "--suite",
        type=pathlib.Path,
        default=pathlib.Path("evals/stage1/cases"),
    )
    parser.add_argument("--mode", choices=["oracle", "naive-trap", "ollama"], default="oracle")
    parser.add_argument("--ollama-url", default="http://127.0.0.1:11434")
    parser.add_argument("--model", default="qwen2.5-coder:3b")
    parser.add_argument("--out", type=pathlib.Path, default=None, help="Optional JSON report path")
    args = parser.parse_args()

    report = run_eval_suite(
        args.suite, mode=args.mode, ollama_url=args.ollama_url, model=args.model
    )
    print(
        f"[{report['model']}] total={report['total']} | exec_acc={report['exec_accuracy']:.1%} | "
        f"trap_pass={report['domain_trap_pass_rate']:.1%} | "
        f"overall={report['overall_pass_rate']:.1%} ({report['elapsed_sec']}s)"
    )
    if args.out:
        args.out.parent.mkdir(parents=True, exist_ok=True)
        args.out.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
        print(f"Saved report to {args.out}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
