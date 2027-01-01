#!/usr/bin/env python3
"""Failure Taxonomy Report generator for Human Gate 2 Go/No-Go reviews (#8).

Clusters failing eval cases into root-cause buckets (tool JSON error, SQL error,
DT-1..DT-4 & DT-6 SQL trap mismatch, DT-5 missing caveat, other) with examples.
"""

from __future__ import annotations

import argparse
import collections
import json
import pathlib
from typing import Any

_SQL_TRAP_ORDER: tuple[str, ...] = ("DT-1", "DT-2", "DT-3", "DT-4", "DT-6")


def classify_failure(rec: dict[str, Any]) -> str:
    """Assign a single root-cause failure bucket label to an eval case result.

    Args:
        rec: Per-case result dictionary produced by ``run_eval_suite``.

    Returns:
        Bucket identifier string (or ``"pass"`` when ``overall_pass`` is True).
    """
    if rec["overall_pass"]:
        return "pass"
    if rec.get("err_stage") and str(rec["err_stage"]).startswith("tool_json_error"):
        return "tool_json_error"
    if not rec["sql_ok"]:
        return "sql_syntax_or_sandbox_error"
    if not rec["exec_match"]:
        traps = rec.get("domain_traps", [])
        for dt_tag in _SQL_TRAP_ORDER:
            if dt_tag in traps:
                return f"{dt_tag}_sql_trap_mismatch"
        return "wrong_result_other"
    if not rec["caveat_ok"]:
        return "DT-5_missing_caveat"
    return "other"


def build_taxonomy_markdown(report: dict[str, Any], examples_per_bucket: int = 2) -> str:
    """Format an evaluation report's failing cases into a Failure Taxonomy Markdown doc.

    Args:
        report: Aggregate report dictionary returned by ``run_eval_suite``.
        examples_per_bucket: Number of representative failing examples per bucket.

    Returns:
        Markdown failure taxonomy summary string.
    """
    buckets: dict[str, list[dict[str, Any]]] = collections.defaultdict(list)
    for rec in report["results"]:
        bucket = classify_failure(rec)
        if bucket != "pass":
            buckets[bucket].append(rec)

    n_fail = sum(len(items) for items in buckets.values())
    lines = [
        f"# Failure Taxonomy Report — `{report['model']}`",
        "",
        f"- **Suite:** `{report['suite']}` (`{report['total']}` cases)",
        f"- **Exec Accuracy:** `{report['exec_accuracy']:.1%}` | "
        f"**Domain-Trap Pass Rate:** `{report['domain_trap_pass_rate']:.1%}` | "
        f"**Overall Pass Rate:** `{report['overall_pass_rate']:.1%}`",
        f"- **Total Failing Cases:** `{n_fail}`",
        "",
        "| Failure Bucket | Count | Share of Failures | Example Case IDs |",
        "| :--- | :---: | :---: | :--- |",
    ]
    ordered = sorted(buckets.items(), key=lambda kv: (-len(kv[1]), kv[0]))
    for bucket, items in ordered:
        share = (len(items) / n_fail) if n_fail else 0.0
        ex_ids = ", ".join(f"`{x['id']}`" for x in items[:examples_per_bucket])
        lines.append(f"| `{bucket}` | {len(items)} | {share:.1%} | {ex_ids} |")

    if ordered:
        lines.extend(["", "## Representative Failure Examples"])
        for bucket, items in ordered:
            lines.append(f"\n### `{bucket}` ({len(items)} cases)")
            for item in items[:examples_per_bucket]:
                lines.append(f"- **`{item['id']}`** ({item['category']}): {item['question']}")
                if item.get("sql_error"):
                    lines.append(f"  - SQL/Tool Error: `{item['sql_error']}`")
                if item.get("missing_caveats"):
                    lines.append(f"  - Missing Caveats: `{item['missing_caveats']}`")

    return "\n".join(lines) + "\n"


def main() -> int:
    """CLI entrypoint generating a Failure Taxonomy Markdown report from JSON."""
    parser = argparse.ArgumentParser(
        description="Build Failure Taxonomy Markdown from eval report JSON"
    )
    parser.add_argument("report_json", type=pathlib.Path)
    parser.add_argument("--out", type=pathlib.Path, required=True)
    args = parser.parse_args()

    rep = json.loads(args.report_json.read_text(encoding="utf-8"))
    args.out.write_text(build_taxonomy_markdown(rep), encoding="utf-8")
    print(f"Wrote Failure Taxonomy Report to {args.out}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
