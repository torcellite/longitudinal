"""Single-purpose unit tests for the Critic Audit Pack and local eval drafter."""

from __future__ import annotations

import pathlib

import pytest

from evals.stage1.build_audit_pack import build_audit_pack_markdown
from evals.stage1.draft_evals_local import _validate_candidate
from ml.synth.duckdb_loader import load_csv_dir_to_duckdb

ROOT = pathlib.Path(__file__).resolve().parents[3]
GOLDEN_SUITE_PATH = ROOT / "evals/stage1/golden_v1.jsonl"
COMMITTED_AUDIT_PACK = ROOT / "evals/stage1/AUDIT_PACK.md"


@pytest.fixture(scope="module")
def golden_audit_pack_markdown() -> str:
    return build_audit_pack_markdown(GOLDEN_SUITE_PATH, max_per_category=3)


@pytest.mark.parametrize("trap_code", ["DT-1", "DT-2", "DT-3", "DT-4", "DT-5", "DT-6"])
def test_audit_pack_covers_domain_trap(golden_audit_pack_markdown: str, trap_code: str) -> None:
    assert trap_code in golden_audit_pack_markdown


def test_committed_audit_pack_matches_generated_output(golden_audit_pack_markdown: str) -> None:
    assert COMMITTED_AUDIT_PACK.read_text(encoding="utf-8") == golden_audit_pack_markdown


def test_validate_candidate_rejects_non_divergent_trap(tmp_path: pathlib.Path) -> None:
    con = load_csv_dir_to_duckdb(tmp_path)
    try:
        cand = {
            "question": "Count tables",
            "golden_sql": "SELECT 1 AS n",
            "naive_trap_sql": "SELECT 1 AS n",
        }
        assert _validate_candidate(cand, con, set(), "s1-test-1", "eval_000", "test") is None
    finally:
        con.close()
