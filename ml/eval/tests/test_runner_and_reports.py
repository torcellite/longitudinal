"""Single-purpose unit tests for Track C headless runner, taxonomy, and regression diff."""

from __future__ import annotations

from typing import Any

import pytest

from ml.eval.regression_diff import compute_regression_diff, format_diff_markdown
from ml.eval.taxonomy import build_taxonomy_markdown


def test_oracle_mode_achieves_perfect_exec_accuracy(oracle_report: dict[str, Any]) -> None:
    assert oracle_report["exec_accuracy"] == 1.0


def test_oracle_mode_achieves_perfect_domain_trap_pass_rate(oracle_report: dict[str, Any]) -> None:
    assert oracle_report["domain_trap_pass_rate"] == 1.0


def test_oracle_mode_achieves_perfect_overall_pass_rate(oracle_report: dict[str, Any]) -> None:
    assert oracle_report["overall_pass_rate"] == 1.0


def test_naive_trap_mode_drops_exec_accuracy_below_half(naive_trap_report: dict[str, Any]) -> None:
    assert naive_trap_report["exec_accuracy"] < 0.5


def test_naive_trap_mode_drops_domain_trap_pass_rate_below_15_pct(
    naive_trap_report: dict[str, Any],
) -> None:
    assert naive_trap_report["domain_trap_pass_rate"] < 0.15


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


def test_regression_diff_records_wins_from_naive_to_oracle(
    naive_trap_report: dict[str, Any],
    oracle_report: dict[str, Any],
) -> None:
    diff = compute_regression_diff(naive_trap_report, oracle_report)
    assert len(diff["wins"]) > 20


def test_regression_diff_records_zero_regressions_from_naive_to_oracle(
    naive_trap_report: dict[str, Any],
    oracle_report: dict[str, Any],
) -> None:
    diff = compute_regression_diff(naive_trap_report, oracle_report)
    assert len(diff["regressions"]) == 0


def test_regression_diff_markdown_contains_wins_summary(
    naive_trap_report: dict[str, Any],
    oracle_report: dict[str, Any],
) -> None:
    diff = compute_regression_diff(naive_trap_report, oracle_report)
    assert "Flipped `fail -> pass` (Wins)" in format_diff_markdown(diff)
