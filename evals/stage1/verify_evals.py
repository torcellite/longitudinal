#!/usr/bin/env python3
"""Deterministic Critic Verifier for Stage 1 held-out golden eval suites (#7).

Loads held-out eval cases from pretty-printed ``*.json`` files, a directory of
``*.json`` / ``*.jsonl`` files, or a ``*.jsonl`` file, and verifies every case
against deterministically generated held-out synthetic profiles (seeds 1000..1999):
  1. Enforces split == 'eval' and eval_XXX profile IDs (zero train leakage).
  2. Executes golden_sql via the RFC 001 read-only DuckDB sandbox.
  3. Executes naive_trap_sql (when present) and proves it produces a measurably
     different result from golden_sql—confirming the trap actually bites naive SQL.
  4. Optionally compiles verified cases into standard 1-line-per-case ``.jsonl``.
"""

from __future__ import annotations

import argparse
import json
import pathlib
import tempfile
from typing import Any

import duckdb

from ml.synth.duckdb_loader import execute_readonly_sql, load_csv_dir_to_duckdb
from ml.synth.generator import generate_profile


def load_eval_cases(path: pathlib.Path) -> list[dict[str, Any]]:
    """Load Stage 1 eval cases from a ``.json`` array, ``.jsonl`` file, or directory.

    Args:
        path: Path to a pretty-printed ``.json`` file, a ``.jsonl`` file, or a
            directory containing ``*.json`` / ``*.jsonl`` files.

    Returns:
        Ordered list of eval case dictionaries.

    Raises:
        ValueError: If a JSON file does not contain a top-level list of objects.
    """
    if path.is_dir():
        files = sorted(p for p in path.iterdir() if p.is_file() and p.suffix in (".json", ".jsonl"))
        cases: list[dict[str, Any]] = []
        for file_path in files:
            cases.extend(load_eval_cases(file_path))
        return cases

    text = path.read_text(encoding="utf-8")
    if path.suffix == ".json":
        parsed = json.loads(text)
        if not isinstance(parsed, list):
            raise ValueError(f"Expected JSON array of eval cases in {path}")
        return parsed
    return [json.loads(line) for line in text.splitlines() if line.strip()]


def write_eval_jsonl(cases: list[dict[str, Any]], out_path: pathlib.Path) -> None:
    """Write eval cases as compact 1-object-per-line ``.jsonl``."""
    out_path.parent.mkdir(parents=True, exist_ok=True)
    lines = [json.dumps(case, ensure_ascii=False) for case in cases]
    out_path.write_text("\n".join(lines) + ("\n" if lines else ""), encoding="utf-8")


def profile_seed_from_id(profile_id: str) -> int:
    """Map a held-out ``eval_XXX`` profile identifier to its deterministic seed."""
    if not profile_id.startswith("eval_"):
        raise ValueError(f"Held-out eval profile_id must start with 'eval_', got {profile_id!r}")
    return 1000 + int(profile_id.split("_", 1)[1])


def _values_equal(val_a: Any, val_b: Any, tol: float) -> bool:
    if val_a is None or val_b is None:
        return val_a is None and val_b is None
    both_num = (
        isinstance(val_a, (int, float))
        and not isinstance(val_a, bool)
        and isinstance(val_b, (int, float))
        and not isinstance(val_b, bool)
    )
    if both_num:
        return abs(float(val_a) - float(val_b)) <= tol
    return bool(val_a == val_b)


def rows_equal(
    rows_a: list[list[Any]],
    rows_b: list[list[Any]],
    tol: float = 0.01,
) -> bool:
    """Compare two DuckDB result row tables with numeric floating-point tolerance."""
    if len(rows_a) != len(rows_b):
        return False
    for row_a, row_b in zip(rows_a, rows_b, strict=True):
        if len(row_a) != len(row_b):
            return False
        if not all(_values_equal(va, vb, tol) for va, vb in zip(row_a, row_b, strict=True)):
            return False
    return True


def _get_eval_connection(
    connections: dict[str, duckdb.DuckDBPyConnection],
    work_dir: pathlib.Path,
    profile_id: str,
) -> duckdb.DuckDBPyConnection:
    if profile_id not in connections:
        seed = profile_seed_from_id(profile_id)
        pdir = work_dir / profile_id
        if not (pdir / "ground_truth.json").exists():
            generate_profile(pdir, split="eval", seed=seed)
        connections[profile_id] = load_csv_dir_to_duckdb(pdir)
    return connections[profile_id]


def _verify_single_case(
    case: dict[str, Any],
    con: duckdb.DuckDBPyConnection,
) -> dict[str, Any]:
    cid = case["id"]
    gold_res = execute_readonly_sql(con, case["golden_sql"])
    if not gold_res["ok"]:
        raise ValueError(f"{cid}: golden_sql failed: {gold_res['error']}")
    if gold_res["row_count"] == 0 and not case.get("allow_empty", False):
        raise ValueError(f"{cid}: golden_sql returned 0 rows unexpectedly")

    trap_res: dict[str, Any] | None = None
    trap_diverged: bool | None = None
    if case.get("naive_trap_sql"):
        trap_res = execute_readonly_sql(con, case["naive_trap_sql"])
        tol = float(case.get("numeric_tolerance", 0.01))
        trap_diverged = (not trap_res["ok"]) or (
            not rows_equal(gold_res["rows"], trap_res["rows"], tol=tol)
        )
        if not trap_diverged:
            raise ValueError(
                f"{cid}: naive_trap_sql matched golden_sql (trap did not bite!): "
                f"{gold_res['rows'][:2]}"
            )

    return {
        "case": case,
        "golden_result": gold_res,
        "naive_trap_result": trap_res,
        "trap_diverged": trap_diverged,
    }


def verify_eval_file(
    eval_path: pathlib.Path,
    cache_dir: pathlib.Path | None = None,
) -> dict[str, Any]:
    """Verify all held-out golden eval cases at ``eval_path`` against DuckDB."""
    cases = load_eval_cases(eval_path)
    tmp_ctx = tempfile.TemporaryDirectory() if cache_dir is None else None
    work_dir = pathlib.Path(tmp_ctx.name) if tmp_ctx is not None else cache_dir
    assert work_dir is not None

    connections: dict[str, duckdb.DuckDBPyConnection] = {}
    failures: list[str] = []
    verified_records: list[dict[str, Any]] = []

    try:
        for case in cases:
            cid = case["id"]
            if case.get("split") != "eval":
                failures.append(f"{cid}: split must be 'eval', got {case.get('split')!r}")
                continue
            try:
                con = _get_eval_connection(connections, work_dir, case["profile_id"])
                verified_records.append(_verify_single_case(case, con))
            except ValueError as exc:
                failures.append(str(exc))
    finally:
        for con in connections.values():
            con.close()
        if tmp_ctx is not None:
            tmp_ctx.cleanup()

    return {
        "total": len(cases),
        "passed": len(verified_records),
        "failed": len(failures),
        "failures": failures,
        "records": verified_records,
    }


def main() -> int:
    """CLI entrypoint verifying Stage 1 golden eval cases and optionally exporting JSONL."""
    parser = argparse.ArgumentParser(
        description="Verify Stage 1 golden eval JSON/JSONL/directory against native DuckDB"
    )
    parser.add_argument("eval_path", type=pathlib.Path, help="Path to JSON, JSONL, or cases dir")
    parser.add_argument(
        "--export-jsonl",
        type=pathlib.Path,
        default=None,
        help="Optional destination path to emit verified cases as 1-line-per-case JSONL",
    )
    args = parser.parse_args()

    summary = verify_eval_file(args.eval_path)
    print(
        f"Verified {summary['passed']}/{summary['total']} eval cases ({summary['failed']} failed)."
    )
    for err in summary["failures"]:
        print(f"  FAIL: {err}")
    if summary["failed"] == 0 and args.export_jsonl is not None:
        write_eval_jsonl([r["case"] for r in summary["records"]], args.export_jsonl)
        print(f"Exported {summary['passed']} verified cases to {args.export_jsonl}")
    return 0 if summary["failed"] == 0 else 1


if __name__ == "__main__":
    raise SystemExit(main())
