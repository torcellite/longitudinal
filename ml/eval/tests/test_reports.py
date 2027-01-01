"""Single-purpose unit tests for Track C failure taxonomy and regression diff reports."""

from __future__ import annotations

from typing import Any

import pytest

from ml.eval.regression_diff import compute_regression_diff, format_diff_markdown
from ml.eval.taxonomy import build_taxonomy_markdown, classify_failure


@pytest.mark.parametrize(
    "bucket",
    [
        "DT-1_sql_trap_mismatch",
        "DT-2_sql_trap_mismatch",
        "DT-3_sql_trap_mismatch",
        "DT-4_sql_trap_mismatch",
        "DT-5_missing_caveat",
        "DT-6_sql_trap_mismatch",
    ],
)
def test_failure_taxonomy_captures_all_domain_trap_buckets(
    naive_trap_report: dict[str, Any],
    bucket: str,
) -> None:
    taxonomy_md = build_taxonomy_markdown(naive_trap_report)
    assert bucket in taxonomy_md


def test_classify_failure_identifies_tool_json_error() -> None:
    rec = {"overall_pass": False, "err_stage": "tool_json_error: invalid json", "sql_ok": False}
    assert classify_failure(rec) == "tool_json_error"


def test_classify_failure_identifies_sql_syntax_error() -> None:
    rec = {"overall_pass": False, "err_stage": None, "sql_ok": False}
    assert classify_failure(rec) == "sql_syntax_or_sandbox_error"


def test_regression_diff_records_all_32_wins_from_naive_to_oracle(
    naive_trap_report: dict[str, Any],
    oracle_report: dict[str, Any],
) -> None:
    diff = compute_regression_diff(naive_trap_report, oracle_report)
    assert len(diff["wins"]) == 32


def test_regression_diff_records_zero_regressions_from_naive_to_oracle(
    naive_trap_report: dict[str, Any],
    oracle_report: dict[str, Any],
) -> None:
    diff = compute_regression_diff(naive_trap_report, oracle_report)
    assert len(diff["regressions"]) == 0


def test_regression_diff_flags_pass_to_fail_regressions_when_reversed(
    oracle_report: dict[str, Any],
    naive_trap_report: dict[str, Any],
) -> None:
    diff = compute_regression_diff(oracle_report, naive_trap_report)
    assert len(diff["regressions"]) == 32


def test_regression_diff_markdown_contains_wins_summary(
    naive_trap_report: dict[str, Any],
    oracle_report: dict[str, Any],
) -> None:
    diff = compute_regression_diff(naive_trap_report, oracle_report)
    assert "Flipped `fail -> pass` (Wins)" in format_diff_markdown(diff)
