"""Pytest fixtures caching seed eval verifier and headless runner reports."""

from __future__ import annotations

import pathlib
from typing import Any

import pytest

from evals.stage1.build_audit_pack import build_audit_pack_markdown
from evals.stage1.verify_evals import verify_eval_file
from ml.eval.runner import run_eval_suite

SEED_JSONL = pathlib.Path(__file__).resolve().parents[3] / "evals/stage1/seed_golden.jsonl"


@pytest.fixture(scope="module")
def verified_seed_summary() -> dict[str, Any]:
    return verify_eval_file(SEED_JSONL)


@pytest.fixture(scope="module")
def seed_audit_pack_markdown() -> str:
    return build_audit_pack_markdown(SEED_JSONL)


@pytest.fixture(scope="module")
def oracle_report() -> dict[str, Any]:
    return run_eval_suite(SEED_JSONL, mode="oracle")


@pytest.fixture(scope="module")
def naive_trap_report() -> dict[str, Any]:
    return run_eval_suite(SEED_JSONL, mode="naive-trap")
