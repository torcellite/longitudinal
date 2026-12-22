"""Single-purpose unit tests for synthetic profile generation and seed isolation."""

from __future__ import annotations

import pathlib

import pytest

from ml.synth.generator import generate_profile


def test_generate_profile_ground_truth_is_deterministic(tmp_path: pathlib.Path) -> None:
    gt1 = generate_profile(tmp_path / "run1", split="eval", seed=1000)
    gt2 = generate_profile(tmp_path / "run2", split="eval", seed=1000)
    assert gt1 == gt2


def test_generate_profile_csv_bytes_are_deterministic(tmp_path: pathlib.Path) -> None:
    d1, d2 = tmp_path / "run1", tmp_path / "run2"
    generate_profile(d1, split="eval", seed=1000)
    generate_profile(d2, split="eval", seed=1000)
    files1 = {p.name: p.read_bytes() for p in sorted(d1.glob("*.csv"))}
    files2 = {p.name: p.read_bytes() for p in sorted(d2.glob("*.csv"))}
    assert files1 == files2


def test_train_split_rejects_eval_seed(tmp_path: pathlib.Path) -> None:
    with pytest.raises(ValueError, match="train seed"):
        generate_profile(tmp_path / "bad_train", split="train", seed=1000)


def test_eval_split_rejects_train_seed(tmp_path: pathlib.Path) -> None:
    with pytest.raises(ValueError, match="eval seed"):
        generate_profile(tmp_path / "bad_eval", split="eval", seed=5)


def test_invalid_split_name_raises_value_error(tmp_path: pathlib.Path) -> None:
    with pytest.raises(ValueError, match="split must be"):
        generate_profile(tmp_path / "bad_split", split="test", seed=10)
