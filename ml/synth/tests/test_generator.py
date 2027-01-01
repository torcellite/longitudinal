"""Single-purpose unit tests for profile generation, daily logs, and seed isolation."""

from __future__ import annotations

import csv
import pathlib

import pytest

from ml.synth.generator import generate_profile
from ml.synth.generator_daily_logs import WELLBEING_LEVELS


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


def test_empty_meals_flag_writes_header_only_nutrition_csv(tmp_path: pathlib.Path) -> None:
    generate_profile(tmp_path / "p", split="eval", seed=1000, empty_meals=True, include_oura=False)
    with (tmp_path / "p" / "nutrition.csv").open(encoding="utf-8", newline="") as f:
        rows = list(csv.reader(f))
    assert len(rows) == 1 and rows[0][0] == "Date"


def test_populated_meals_writes_forty_two_nutrition_days(tmp_path: pathlib.Path) -> None:
    generate_profile(tmp_path / "p", split="eval", seed=1001, empty_meals=False, include_oura=False)
    with (tmp_path / "p" / "nutrition.csv").open(encoding="utf-8", newline="") as f:
        rows = list(csv.DictReader(f))
    assert len(rows) == 42


def test_populated_meals_emits_variable_dinner_times(tmp_path: pathlib.Path) -> None:
    generate_profile(tmp_path / "p", split="eval", seed=1001, empty_meals=False, include_oura=False)
    with (tmp_path / "p" / "nutrition.csv").open(encoding="utf-8", newline="") as f:
        dinner_times = {r["Dinner Time"] for r in csv.DictReader(f)}
    assert len(dinner_times) > 10


def test_daily_logs_emit_valid_wellbeing_enum_values(tmp_path: pathlib.Path) -> None:
    generate_profile(tmp_path / "p", split="eval", seed=1000, include_oura=False)
    with (tmp_path / "p" / "mental_wellbeing.csv").open(encoding="utf-8", newline="") as f:
        rows = list(csv.DictReader(f))
    assert len(rows) == 30 and all(r["Focus"] in WELLBEING_LEVELS for r in rows)


def test_supplements_csv_emits_mg_and_mcg_dosage_strings(tmp_path: pathlib.Path) -> None:
    generate_profile(tmp_path / "p", split="eval", seed=1000, include_oura=False)
    with (tmp_path / "p" / "supplements.csv").open(encoding="utf-8", newline="") as f:
        rows = list(csv.DictReader(f))
    assert any((r["Inhaler Steroid"] or "").endswith("mcg") for r in rows)
