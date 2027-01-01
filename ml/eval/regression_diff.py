#!/usr/bin/env python3
"""Side-by-Side Regression Diff generator for Human Gate 3 (#8, #9).

Compares a baseline eval report against a candidate model report (e.g., bf16 LoRA
or Q4 quantized student), highlighting fail->pass wins and any pass->fail regressions.
"""

from __future__ import annotations

import argparse
import json
import pathlib
from typing import Any


def compute_regression_diff(
    base_report: dict[str, Any],
    cand_report: dict[str, Any],
) -> dict[str, Any]:
    """Compute metric deltas, fail->pass wins, and pass->fail regressions across two runs.

    Args:
        base_report: Baseline report dictionary returned by ``run_eval_suite``.
        cand_report: Candidate report dictionary returned by ``run_eval_suite``.

    Returns:
        Structured regression diff dictionary.
    """
    base_by_id = {r["id"]: r for r in base_report["results"]}
    cand_by_id = {r["id"]: r for r in cand_report["results"]}
    common_ids = sorted(set(base_by_id) & set(cand_by_id))

    wins: list[dict[str, Any]] = []
    regressions: list[dict[str, Any]] = []
    unchanged_pass = 0
    unchanged_fail = 0

    for cid in common_ids:
        base_pass = base_by_id[cid]["overall_pass"]
        cand_pass = cand_by_id[cid]["overall_pass"]
        if not base_pass and cand_pass:
            wins.append(cand_by_id[cid])
        elif base_pass and not cand_pass:
            regressions.append(cand_by_id[cid])
        elif base_pass and cand_pass:
            unchanged_pass += 1
        else:
            unchanged_fail += 1

    return {
        "baseline_model": base_report["model"],
        "candidate_model": cand_report["model"],
        "exec_delta": round(cand_report["exec_accuracy"] - base_report["exec_accuracy"], 4),
        "trap_delta": round(
            cand_report["domain_trap_pass_rate"] - base_report["domain_trap_pass_rate"], 4
        ),
        "overall_delta": round(
            cand_report["overall_pass_rate"] - base_report["overall_pass_rate"], 4
        ),
        "wins": wins,
        "regressions": regressions,
        "unchanged_pass": unchanged_pass,
        "unchanged_fail": unchanged_fail,
    }


def format_diff_markdown(diff: dict[str, Any]) -> str:
    """Render a regression diff dictionary as a review-ready Markdown summary.

    Args:
        diff: Output dictionary from ``compute_regression_diff``.

    Returns:
        Formatted Markdown summary string.
    """
    lines = [
        f"# Regression Diff: `{diff['baseline_model']}` → `{diff['candidate_model']}`",
        "",
        "| Metric | Delta |",
        "| :--- | :---: |",
        f"| Exec Accuracy | `{diff['exec_delta']:+.1%}` |",
        f"| Domain-Trap Pass Rate | `{diff['trap_delta']:+.1%}` |",
        f"| Overall Pass Rate | `{diff['overall_delta']:+.1%}` |",
        f"| Flipped `fail -> pass` (Wins) | `{len(diff['wins'])}` |",
        f"| Flipped `pass -> fail` (Regressions) | `{len(diff['regressions'])}` |",
        "",
    ]
    if diff["regressions"]:
        lines.append("## Regressions (`pass -> fail`)")
        for rec in diff["regressions"]:
            lines.append(
                f"- **`{rec['id']}`** ({rec['category']}): {rec['question']} — "
                f"missing caveats={rec['missing_caveats']}, sql_error={rec['sql_error']}"
            )
        lines.append("")
    if diff["wins"]:
        lines.append("## Wins (`fail -> pass`)")
        for win in diff["wins"][:15]:
            lines.append(f"- **`{win['id']}`** ({win['category']}): {win['question']}")
    return "\n".join(lines) + "\n"


def main() -> int:
    """CLI entrypoint writing a side-by-side Regression Diff Markdown report."""
    parser = argparse.ArgumentParser(description="Compare baseline vs candidate eval JSON reports")
    parser.add_argument("baseline_json", type=pathlib.Path)
    parser.add_argument("candidate_json", type=pathlib.Path)
    parser.add_argument("--out", type=pathlib.Path, required=True)
    args = parser.parse_args()

    base = json.loads(args.baseline_json.read_text(encoding="utf-8"))
    cand = json.loads(args.candidate_json.read_text(encoding="utf-8"))
    args.out.write_text(format_diff_markdown(compute_regression_diff(base, cand)), encoding="utf-8")
    print(f"Wrote Regression Diff to {args.out}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
