"""Pytest fixtures providing preloaded synthetic Stage 1 DuckDB instances."""

from __future__ import annotations

import pathlib
from collections.abc import Iterator

import duckdb
import pytest

from ml.synth.duckdb_loader import load_csv_dir_to_duckdb
from ml.synth.generator import ProfileGroundTruth, generate_profile


@pytest.fixture(scope="module")
def eval_profile_000(
    tmp_path_factory: pytest.TempPathFactory,
) -> Iterator[tuple[ProfileGroundTruth, duckdb.DuckDBPyConnection]]:
    out_dir: pathlib.Path = tmp_path_factory.mktemp("eval_000")
    gt = generate_profile(
        out_dir,
        split="eval",
        seed=1000,
        sleep_weight_effect="negative",
        weighin_regime="dense_medium_n",
        empty_meals=True,
        include_oura=True,
    )
    con = load_csv_dir_to_duckdb(out_dir)
    try:
        yield gt, con
    finally:
        con.close()


@pytest.fixture(scope="module")
def eval_profile_with_meals(
    tmp_path_factory: pytest.TempPathFactory,
) -> Iterator[tuple[ProfileGroundTruth, duckdb.DuckDBPyConnection]]:
    out_dir: pathlib.Path = tmp_path_factory.mktemp("eval_001")
    gt = generate_profile(
        out_dir,
        split="eval",
        seed=1001,
        empty_meals=False,
        include_oura=True,
    )
    con = load_csv_dir_to_duckdb(out_dir)
    try:
        yield gt, con
    finally:
        con.close()


@pytest.fixture(scope="module")
def eval_profile_no_oura(
    tmp_path_factory: pytest.TempPathFactory,
) -> Iterator[tuple[ProfileGroundTruth, duckdb.DuckDBPyConnection]]:
    out_dir: pathlib.Path = tmp_path_factory.mktemp("eval_no_oura")
    gt = generate_profile(out_dir, split="eval", seed=1002, include_oura=False)
    con = load_csv_dir_to_duckdb(out_dir)
    try:
        yield gt, con
    finally:
        con.close()
