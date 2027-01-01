"""Single-purpose unit tests for the Track C headless Stage 1 eval runner."""

from __future__ import annotations

import pathlib
from typing import Any

import pytest

from ml.eval import runner
from ml.synth.duckdb_loader import load_csv_dir_to_duckdb

SEED_CASES_DIR = pathlib.Path(__file__).resolve().parents[3] / "evals/stage1/cases"


def test_oracle_mode_achieves_perfect_exec_accuracy(oracle_report: dict[str, Any]) -> None:
    assert oracle_report["exec_accuracy"] == 1.0


def test_oracle_mode_achieves_perfect_domain_trap_pass_rate(oracle_report: dict[str, Any]) -> None:
    assert oracle_report["domain_trap_pass_rate"] == 1.0


def test_oracle_mode_achieves_perfect_overall_pass_rate(oracle_report: dict[str, Any]) -> None:
    assert oracle_report["overall_pass_rate"] == 1.0


def test_naive_trap_mode_drops_exec_accuracy_below_15_pct(
    naive_trap_report: dict[str, Any],
) -> None:
    assert naive_trap_report["exec_accuracy"] < 0.15


def test_naive_trap_mode_drops_domain_trap_pass_rate_to_zero(
    naive_trap_report: dict[str, Any],
) -> None:
    assert naive_trap_report["domain_trap_pass_rate"] == 0.0


def test_check_caveats_flags_missing_small_n_warning() -> None:
    missing = runner.check_caveats("Based on 25 weigh-ins, weight decreased.", ["small_n_warning"])
    assert missing == ["small_n_warning"]


def test_check_caveats_accepts_zero_sample_size_report() -> None:
    missing = runner.check_caveats(
        "There are 0 nights of meal data (n=0); no meal data is available.",
        ["sample_size_n", "small_n_warning"],
    )
    assert missing == []


def test_run_eval_suite_rejects_unknown_mode() -> None:
    with pytest.raises(ValueError, match="Unsupported mode"):
        runner.run_eval_suite(SEED_CASES_DIR, mode="invalid-mode")


def test_ollama_episode_executes_tool_call_and_returns_final_answer(
    tmp_path: pathlib.Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    replies = iter(
        [
            {"tool": "run_sql", "arguments": {"sql": "SELECT 42 AS answer", "purpose": "test"}},
            {"final_answer": "The answer is 42 (n=1 observation)."},
        ]
    )
    monkeypatch.setattr(runner, "_ollama_chat_json", lambda *_args, **_kwargs: next(replies))
    con = load_csv_dir_to_duckdb(tmp_path)
    try:
        sql, res, answer, err = runner._run_ollama_episode(
            con, "Test question", ollama_url="http://localhost:11434", model="test-model"
        )
        assert (sql, res["rows"] if res else None, answer, err) == (
            "SELECT 42 AS answer",
            [[42]],
            "The answer is 42 (n=1 observation).",
            None,
        )
    finally:
        con.close()


def test_ollama_episode_reports_tool_json_error_on_unexpected_payload(
    tmp_path: pathlib.Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setattr(runner, "_ollama_chat_json", lambda *_args, **_kwargs: {"bad_key": 1})
    con = load_csv_dir_to_duckdb(tmp_path)
    try:
        _, _, _, err = runner._run_ollama_episode(
            con, "Test question", ollama_url="http://localhost:11434", model="test-model"
        )
        assert err is not None and err.startswith("tool_json_error:")
    finally:
        con.close()
