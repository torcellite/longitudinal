#!/usr/bin/env python3
"""Compile a compact Stratified Critic Audit Pack Markdown table for Human Gate 2 (#7).

Summarizes verified eval cases grouped by category, showing golden DuckDB output
next to naive-SQL trap divergence so human reviewers can audit patterns and edge
cases in minutes instead of reading raw JSONL lines.
"""

from __future__ import annotations

import argparse
import collections
import pathlib
from typing import Any

from evals.stage1.verify_evals import verify_eval_file


def _fmt_preview(res: dict[str, Any] | None) -> str:
    if res is None:
        return "—"
    if not res["ok"]:
        return f"ERROR: `{res['error']}`"
    rows = res["rows"]
    if not rows:
        return "*(0 rows)*"
    first = ", ".join(f"{c}={v}" for c, v in zip(res["columns"], rows[0], strict=True))
    suffix = f" *(+{len(rows) - 1} rows)*" if len(rows) > 1 else ""
    return f"`{first}`{suffix}"


def build_audit_pack_markdown(jsonl_path: pathlib.Path, max_per_category: int = 5) -> str:
    """Build a Stratified Critic Audit Pack Markdown document for a golden eval suite.

    Args:
        jsonl_path: Path to the verified golden eval JSONL suite.
        max_per_category: Maximum representative rows emitted per query category.

    Returns:
        Formatted Markdown report string.

    Raises:
        RuntimeError: If any case in ``jsonl_path`` fails deterministic verification.
    """
    summary = verify_eval_file(jsonl_path)
    if summary["failed"] > 0:
        raise RuntimeError(
            f"Cannot build Audit Pack: {summary['failed']} eval cases failed verification: "
            f"{summary['failures']}"
        )

    by_cat: dict[str, list[dict[str, Any]]] = collections.defaultdict(list)
    trap_counts: collections.Counter[str] = collections.Counter()
    for rec in summary["records"]:
        case = rec["case"]
        by_cat[case["category"]].append(rec)
        for dt_tag in case.get("domain_traps", []):
            trap_counts[dt_tag] += 1

    traps_summary = ", ".join(f"`{k}` ({v})" for k, v in sorted(trap_counts.items()))
    lines = [
        "# Stage 1 Held-Out Golden Eval — Stratified Critic Audit Pack",
        "",
        f"- **Source Suite:** `{jsonl_path.name}`",
        f"- **Verified Cases:** `{summary['passed']}/{summary['total']}` passed DuckDB execution "
        "& naive-trap divergence checks",
        f"- **Domain-Trap Coverage:** {traps_summary}",
        "",
        "Use this table at **Human Gate 2** to audit question quality, statistical framing, "
        "and trap coverage without reading raw JSONL.",
        "",
    ]

    for cat in sorted(by_cat):
        lines.extend(
            [
                f"## Category: `{cat}` ({len(by_cat[cat])} cases)",
                "",
                "| ID | Profile | Question | Traps | Golden Result | "
                "Naive-Trap Result (Diff Verified) | Required Caveats |",
                "| :--- | :--- | :--- | :--- | :--- | :--- | :--- |",
            ]
        )
        for rec in by_cat[cat][:max_per_category]:
            case = rec["case"]
            traps = ", ".join(case.get("domain_traps", [])) or "—"
            caveats = ", ".join(case.get("required_caveats", [])) or "—"
            question = case["question"].replace("|", "\\|")
            lines.append(
                f"| `{case['id']}` | `{case['profile_id']}` | {question} | {traps} | "
                f"{_fmt_preview(rec['golden_result'])} | "
                f"{_fmt_preview(rec['naive_trap_result'])} | {caveats} |"
            )
        lines.append("")

    return "\n".join(lines)


def main() -> int:
    """CLI entrypoint writing a Stratified Critic Audit Pack Markdown file."""
    parser = argparse.ArgumentParser(description="Build Stratified Critic Audit Pack Markdown")
    parser.add_argument("jsonl", type=pathlib.Path, help="Input golden eval JSONL")
    parser.add_argument("--out", type=pathlib.Path, required=True, help="Output Markdown path")
    parser.add_argument("--max-per-category", type=int, default=5)
    args = parser.parse_args()

    md = build_audit_pack_markdown(args.jsonl, max_per_category=args.max_per_category)
    args.out.write_text(md, encoding="utf-8")
    print(f"Wrote Critic Audit Pack to {args.out} ({len(md)} bytes)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
