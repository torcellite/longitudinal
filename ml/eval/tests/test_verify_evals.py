"""Single-purpose unit tests for Track B eval loading, JSONL export, and verification."""

from __future__ import annotations

import json
import pathlib
from typing import Any

import pytest

from evals.stage1.verify_evals import (
    load_eval_cases,
    profile_seed_from_id,
    rows_equal,
    verify_eval_file,
    write_eval_jsonl,
)

ROOT = pathlib.Path(__file__).resolve().parents[3]
SEED_CASES_DIR = ROOT / "evals/stage1/cases"
GOLDEN_SUITE_PATH = ROOT / "evals/stage1/golden_v1.jsonl"


@pytest.fixture(scope="module")
def verified_seed_summary() -> dict[str, Any]:
    return verify_eval_file(SEED_CASES_DIR)


@pytest.fixture(scope="module")
def verified_golden_summary() -> dict[str, Any]:
    return verify_eval_file(GOLDEN_SUITE_PATH)


def test_seed_cases_dir_has_zero_verification_failures(
    verified_seed_summary: dict[str, Any],
) -> None:
    assert verified_seed_summary["failed"] == 0, verified_seed_summary["failures"]


def test_seed_cases_dir_verifies_every_committed_case(
    verified_seed_summary: dict[str, Any],
) -> None:
    assert verified_seed_summary["passed"] == len(load_eval_cases(SEED_CASES_DIR)) == 32


def test_golden_v1_suite_has_zero_verification_failures(
    verified_golden_summary: dict[str, Any],
) -> None:
    assert verified_golden_summary["failed"] == 0, verified_golden_summary["failures"]


def test_golden_v1_suite_verifies_all_180_held_out_cases(
    verified_golden_summary: dict[str, Any],
) -> None:
    assert verified_golden_summary["passed"] == len(load_eval_cases(GOLDEN_SUITE_PATH)) == 180


def test_write_eval_jsonl_roundtrips_pretty_json_cases(tmp_path: pathlib.Path) -> None:
    cases = load_eval_cases(SEED_CASES_DIR)
    out_jsonl = tmp_path / "compiled.jsonl"
    write_eval_jsonl(cases, out_jsonl)
    assert load_eval_cases(out_jsonl) == cases


def test_load_eval_cases_rejects_non_list_json(tmp_path: pathlib.Path) -> None:
    bad_json = tmp_path / "bad.json"
    bad_json.write_text('{"id": "not-a-list"}\n', encoding="utf-8")
    with pytest.raises(ValueError, match="JSON array"):
        load_eval_cases(bad_json)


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
    p = tmp_path / "bad.json"
    p.write_text(json.dumps([bad_case], indent=2) + "\n", encoding="utf-8")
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
    p = tmp_path / "bad_trap.json"
    p.write_text(json.dumps([bad_trap], indent=2) + "\n", encoding="utf-8")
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
    p = tmp_path / "bad_sql.json"
    p.write_text(json.dumps([bad_sql], indent=2) + "\n", encoding="utf-8")
    summary = verify_eval_file(p)
    assert summary["failed"] == 1 and "golden_sql failed" in summary["failures"][0]
