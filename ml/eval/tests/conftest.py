"""Pytest fixtures caching Stage 1 headless eval runner reports."""

from __future__ import annotations

import pathlib
from typing import Any

import pytest

from ml.eval.runner import run_eval_suite

SEED_CASES_DIR = pathlib.Path(__file__).resolve().parents[3] / "evals/stage1/cases"


@pytest.fixture(scope="module")
def oracle_report() -> dict[str, Any]:
    return run_eval_suite(SEED_CASES_DIR, mode="oracle")


@pytest.fixture(scope="module")
def naive_trap_report() -> dict[str, Any]:
    return run_eval_suite(SEED_CASES_DIR, mode="naive-trap")
