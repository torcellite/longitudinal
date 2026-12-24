"""Single-purpose unit tests for Track B eval verification and seed golden suite."""

from __future__ import annotations

import json
import pathlib
from typing import Any

import pytest

from evals.stage1.verify_evals import profile_seed_from_id, rows_equal, verify_eval_file

SEED_JSONL = pathlib.Path(__file__).resolve().parents[3] / "evals/stage1/seed_golden.jsonl"


@pytest.fixture(scope="module")
def verified_seed_summary() -> dict[str, Any]:
    return verify_eval_file(SEED_JSONL)


def test_seed_golden_suite_has_zero_failures(verified_seed_summary: dict[str, Any]) -> None:
    assert verified_seed_summary["failed"] == 0, verified_seed_summary["failures"]


def test_seed_golden_suite_passes_all_32_cases(verified_seed_summary: dict[str, Any]) -> None:
    assert verified_seed_summary["passed"] == 32


def test_profile_seed_from_id_rejects_train_profile() -> None:
    with pytest.raises(ValueError, match="eval_"):
        profile_seed_from_id("train_000")


def test_rows_equal_accepts_values_within_numeric_tolerance() -> None:
    assert rows_equal([[1, 0.504]], [[1, 0.500]], tol=0.01) is True


def test_rows_equal_rejects_values_outside_numeric_tolerance() -> None:
    assert rows_equal([[1, 0.55]], [[1, 0.50]], tol=0.01) is False


def test_verify_eval_file_rejects_non_eval_split(tmp_path: pathlib.Path) -> None:
    bad_case: dict[str, Any] = {
        "id": "bad-split-001",
        "profile_id": "eval_000",
        "split": "train",
        "category": "habit_adherence",
        "question": "Count habits",
        "golden_sql": "SELECT COUNT(*) FROM habits_daily",
        "naive_trap_sql": None,
        "domain_traps": [],
        "required_caveats": [],
    }
    p = tmp_path / "bad.jsonl"
    p.write_text(json.dumps(bad_case) + "\n", encoding="utf-8")
    summary = verify_eval_file(p)
    assert summary["failed"] == 1


def test_verify_eval_file_rejects_non_divergent_naive_trap(tmp_path: pathlib.Path) -> None:
    bad_trap: dict[str, Any] = {
        "id": "bad-trap-001",
        "profile_id": "eval_000",
        "split": "eval",
        "category": "habit_adherence",
        "question": "Count habits",
        "golden_sql": "SELECT COUNT(*) FROM habits_daily",
        "naive_trap_sql": "SELECT COUNT(*) FROM habits_daily",
        "domain_traps": ["DT-4"],
        "required_caveats": [],
    }
    p = tmp_path / "bad_trap.jsonl"
    p.write_text(json.dumps(bad_trap) + "\n", encoding="utf-8")
    summary = verify_eval_file(p)
    assert summary["failed"] == 1


def test_verify_eval_file_records_failure_on_invalid_golden_sql(tmp_path: pathlib.Path) -> None:
    bad_sql: dict[str, Any] = {
        "id": "bad-sql-001",
        "profile_id": "eval_000",
        "split": "eval",
        "category": "habit_adherence",
        "question": "Bad query",
        "golden_sql": "SELECT * FROM nonexistent_table",
        "naive_trap_sql": None,
        "domain_traps": [],
        "required_caveats": [],
    }
    p = tmp_path / "bad_sql.jsonl"
    p.write_text(json.dumps(bad_sql) + "\n", encoding="utf-8")
    summary = verify_eval_file(p)
    assert summary["failed"] == 1 and "golden_sql failed" in summary["failures"][0]
