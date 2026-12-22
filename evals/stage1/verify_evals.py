#!/usr/bin/env python3
"""Deterministic Critic Verifier for Stage 1 held-out golden eval suites (#7).

Checks every eval case in a JSONL file against deterministically generated
held-out synthetic profiles (seeds 1000..1999):
  1. Enforces split == 'eval' and eval_XXX profile IDs (zero train leakage).
  2. Executes golden_sql via the RFC 001 read-only DuckDB sandbox.
  3. Executes naive_trap_sql (when present) and proves it produces a measurably
     different result from golden_sql—confirming the trap actually bites naive SQL.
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


def profile_seed_from_id(profile_id: str) -> int:
    """Map a held-out ``eval_XXX`` profile identifier to its deterministic seed.

    Args:
        profile_id: Profile ID string starting with ``"eval_"``.

    Returns:
        Integer seed in the reserved eval namespace (``1000..1999``).

    Raises:
        ValueError: If ``profile_id`` does not start with ``"eval_"``.
    """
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
    """Compare two DuckDB result row tables with numeric floating-point tolerance.

    Args:
        rows_a: First list of result rows.
        rows_b: Second list of result rows.
        tol: Maximum absolute tolerance for numeric cell differences.

    Returns:
        True when row counts, column widths, and all cell values match within ``tol``.
    """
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
) -> tuple[dict[str, Any] | None, str | None]:
    cid = case["id"]
    gold_res = execute_readonly_sql(con, case["golden_sql"])
    if not gold_res["ok"]:
        return None, f"{cid}: golden_sql failed: {gold_res['error']}"
    if gold_res["row_count"] == 0 and not case.get("allow_empty", False):
        return None, f"{cid}: golden_sql returned 0 rows unexpectedly"

    trap_res: dict[str, Any] | None = None
    trap_diverged: bool | None = None
    if case.get("naive_trap_sql"):
        trap_res = execute_readonly_sql(con, case["naive_trap_sql"])
        tol = float(case.get("numeric_tolerance", 0.01))
        trap_diverged = (not trap_res["ok"]) or (
            not rows_equal(gold_res["rows"], trap_res["rows"], tol=tol)
        )
        if not trap_diverged:
            return (
                None,
                f"{cid}: naive_trap_sql matched golden_sql (trap did not bite!): "
                f"{gold_res['rows'][:2]}",
            )

    return (
        {
            "case": case,
            "golden_result": gold_res,
            "naive_trap_result": trap_res,
            "trap_diverged": trap_diverged,
        },
        None,
    )


def verify_eval_file(
    jsonl_path: pathlib.Path,
    cache_dir: pathlib.Path | None = None,
) -> dict[str, Any]:
    """Verify all held-out golden eval cases in a JSONL suite against DuckDB.

    Args:
        jsonl_path: Path to the golden eval JSONL file.
        cache_dir: Optional directory to cache generated eval CSV profiles.

    Returns:
        Verification summary dictionary with ``total``, ``passed``, ``failed``,
        ``failures``, and verified ``records``.
    """
    cases = [
        json.loads(line)
        for line in jsonl_path.read_text(encoding="utf-8").splitlines()
        if line.strip()
    ]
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
            con = _get_eval_connection(connections, work_dir, case["profile_id"])
            record, err = _verify_single_case(case, con)
            if err is not None:
                failures.append(err)
            elif record is not None:
                verified_records.append(record)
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
    """CLI entrypoint verifying a Stage 1 golden eval JSONL file."""
    parser = argparse.ArgumentParser(
        description="Verify Stage 1 golden eval JSONL against native DuckDB"
    )
    parser.add_argument("jsonl", type=pathlib.Path, help="Path to eval JSONL file")
    args = parser.parse_args()

    summary = verify_eval_file(args.jsonl)
    print(
        f"Verified {summary['passed']}/{summary['total']} eval cases ({summary['failed']} failed)."
    )
    for err in summary["failures"]:
        print(f"  FAIL: {err}")
    return 0 if summary["failed"] == 0 else 1


if __name__ == "__main__":
    raise SystemExit(main())
