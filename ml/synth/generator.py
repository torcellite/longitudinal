"""Deterministic synthetic longitudinal multi-CSV generator (RFC 001 + Oura v2).

Generates realistic multi-CSV personal health, training, biomarker, nutrition,
habit, and Oura Ring v2 bulk CSV exports with mathematically verifiable ground
truth at creation time, reproducing Stage 1 structural quirks and domain traps
(DT-1 through DT-6) with 100% synthetic data.

Seed isolation policy (RFC 001 Section 6):
  - split="train": seeds 0..999
  - split="eval" : seeds 1000..1999
"""

from __future__ import annotations

import argparse
import datetime as dt
import json
import math
import pathlib
import random
from dataclasses import asdict, dataclass

from .generator_biometrics import (
    BodyCompStats,
    HabitData,
    build_and_write_habits,
    write_body_composition_csv,
    write_body_measurements_csv,
    write_nutrition_csv,
    write_supplements_csv,
    write_wellbeing_and_lung_csvs,
)
from .generator_oura_daily import OuraSleepStats, write_oura_sleep_and_daily_csvs
from .generator_oura_workouts import write_oura_workouts_and_hr_csvs
from .generator_workouts import CardioSpecs, StrengthStats, write_cardio_csvs, write_strength_csvs
from .schema import EVAL_SEED_RANGE, TRAIN_SEED_RANGE

_EFFECT_CYCLE = ("negative", "null", "negative", "weak_negative", "negative")
_REGIME_CYCLE = (
    "dense_medium_n",
    "sparse_small_n",
    "dense_medium_n",
    "sparse_small_n",
    "dense_medium_n",
)


@dataclass
class ProfileGroundTruth:
    """Mathematically verifiable ground truth emitted alongside each synthetic profile."""

    profile_id: str
    split: str
    seed: int
    start_date: str
    end_date: str
    n_days: int
    sleep_weight_effect: str
    weighin_regime: str
    n_bia_weighins: int
    n_dexa_scans: int
    dexa_lean_offset_kg: float
    dexa_fat_offset_kg: float
    n_skipped_strength_sessions: int
    skipped_strength_volume_kg_trap: float
    completed_strength_volume_kg: float
    empty_meals: bool
    include_oura: bool
    planted_sleep_habit_weight_corr_14d: float | None
    planted_oura_sleep_weight_corr_14d: float | None
    habit_start_dates: dict[str, str]
    habit_end_dates: dict[str, str | None]
    binge_comment_dates: list[str]
    n_long_sleep_nights: int
    n_nap_periods: int
    multi_run_same_day_date: str
    n_oura_enriched_cardio: int
    n_tagged_travel_days: int
    rest_mode_dates: list[str]


def _validate_seed(split: str, seed: int) -> None:
    if split == "train" and seed not in TRAIN_SEED_RANGE:
        raise ValueError(f"train seed must be in 0..999, got {seed}")
    if split == "eval" and seed not in EVAL_SEED_RANGE:
        raise ValueError(f"eval seed must be in 1000..1999, got {seed}")
    if split not in ("train", "eval"):
        raise ValueError(f"split must be 'train' or 'eval', got {split!r}")


def _pearson(xs: list[float], ys: list[float]) -> float | None:
    if len(xs) < 3 or len(xs) != len(ys):
        return None
    mx = sum(xs) / len(xs)
    my = sum(ys) / len(ys)
    num = sum((x - mx) * (y - my) for x, y in zip(xs, ys, strict=True))
    dx = math.sqrt(sum((x - mx) ** 2 for x in xs))
    dy = math.sqrt(sum((y - my) ** 2 for y in ys))
    return round(num / (dx * dy), 4) if (dx > 0 and dy > 0) else None


def _build_sleep_regime(dates: list[dt.date], seed: int) -> dict[dt.date, float]:
    return {
        day: max(0.05, min(0.95, 0.55 + 0.35 * math.sin(2.0 * math.pi * i / 42.0 + (seed % 7))))
        for i, day in enumerate(dates)
    }


def _assemble_ground_truth(
    *,
    profile_id: str,
    split: str,
    seed: int,
    start_dt: dt.date,
    end_dt: dt.date,
    n_days: int,
    effect: str,
    regime: str,
    no_meals: bool,
    include_oura: bool,
    habits: HabitData,
    oura_stats: OuraSleepStats,
    bc_stats: BodyCompStats,
    cardio: CardioSpecs,
    n_oura_enriched: int,
    strength: StrengthStats,
) -> ProfileGroundTruth:
    return ProfileGroundTruth(
        profile_id=profile_id,
        split=split,
        seed=seed,
        start_date=start_dt.isoformat(),
        end_date=end_dt.isoformat(),
        n_days=n_days,
        sleep_weight_effect=effect,
        weighin_regime=regime,
        n_bia_weighins=bc_stats.n_bia_weighins,
        n_dexa_scans=bc_stats.n_dexa_scans,
        dexa_lean_offset_kg=bc_stats.dexa_lean_offset_kg,
        dexa_fat_offset_kg=bc_stats.dexa_fat_offset_kg,
        n_skipped_strength_sessions=strength.n_skipped_sessions,
        skipped_strength_volume_kg_trap=strength.skipped_volume_kg_trap,
        completed_strength_volume_kg=strength.completed_volume_kg,
        empty_meals=no_meals,
        include_oura=include_oura,
        planted_sleep_habit_weight_corr_14d=_pearson(bc_stats.planted_hx, bc_stats.planted_y),
        planted_oura_sleep_weight_corr_14d=(
            _pearson(bc_stats.planted_ox, bc_stats.planted_y) if include_oura else None
        ),
        habit_start_dates=habits.start_dates,
        habit_end_dates=habits.end_dates,
        binge_comment_dates=bc_stats.binge_comment_dates,
        n_long_sleep_nights=oura_stats.n_long_sleep,
        n_nap_periods=oura_stats.n_naps,
        multi_run_same_day_date=cardio.multi_run_date.isoformat(),
        n_oura_enriched_cardio=n_oura_enriched,
        n_tagged_travel_days=oura_stats.n_tagged_travel_days,
        rest_mode_dates=oura_stats.rest_mode_dates,
    )


def generate_profile(
    out_dir: pathlib.Path,
    *,
    split: str,
    seed: int,
    sleep_weight_effect: str | None = None,
    weighin_regime: str | None = None,
    empty_meals: bool | None = None,
    include_oura: bool = True,
) -> ProfileGroundTruth:
    """Generate a full multi-CSV synthetic Stage 1 profile (personal + optional Oura v2).

    Args:
        out_dir: Destination directory for generated CSVs and ``ground_truth.json``.
        split: Dataset split (``"train"`` uses seeds 0..999; ``"eval"`` uses 1000..1999).
        seed: Deterministic integer seed within the split's reserved namespace.
        sleep_weight_effect: Optional override (``"negative"``, ``"weak_negative"``, ``"null"``).
        weighin_regime: Optional override (``"dense_medium_n"`` or ``"sparse_small_n"``).
        empty_meals: Optional override emitting a header-only ``nutrition.csv`` when True.
        include_oura: Whether to also emit Oura Ring v2 bulk CSV exports.

    Returns:
        ``ProfileGroundTruth`` recording every planted signal and domain-trap invariant.
    """
    _validate_seed(split, seed)
    rng = random.Random(seed)
    out_dir.mkdir(parents=True, exist_ok=True)
    idx = seed - (1000 if split == "eval" else 0)
    effect = sleep_weight_effect or _EFFECT_CYCLE[idx % len(_EFFECT_CYCLE)]
    regime = weighin_regime or _REGIME_CYCLE[idx % len(_REGIME_CYCLE)]
    no_meals = (idx % 2 == 0) if empty_meals is None else empty_meals

    n_days = 180
    start_dt = dt.date(2026, 6, 1)
    dates = [start_dt + dt.timedelta(days=i) for i in range(n_days)]
    sleep_regime = _build_sleep_regime(dates, seed)

    habits = build_and_write_habits(out_dir, start_dt, dates, sleep_regime, rng)
    oura_stats = (
        write_oura_sleep_and_daily_csvs(out_dir, idx, start_dt, dates, sleep_regime, rng)
        if include_oura
        else OuraSleepStats({}, 0, 0, 0, [])
    )
    bc_stats = write_body_composition_csv(
        out_dir,
        start_dt,
        n_days,
        effect,
        regime,
        habits.values,
        oura_stats.long_sleep_sec,
        include_oura,
        rng,
    )
    write_body_measurements_csv(out_dir, start_dt, n_days, rng)
    write_wellbeing_and_lung_csvs(out_dir, start_dt, dates, habits.values, rng)
    write_supplements_csv(out_dir, dates, rng)
    write_nutrition_csv(out_dir, dates, habits.values, no_meals, rng)
    cardio = write_cardio_csvs(out_dir, start_dt, n_days, rng)
    n_enriched = (
        write_oura_workouts_and_hr_csvs(
            out_dir, idx, start_dt, cardio.run_specs, cardio.cyc_specs, cardio.multi_run_date, rng
        )
        if include_oura
        else 0
    )
    strength = write_strength_csvs(out_dir, dates[-1], rng)

    gt = _assemble_ground_truth(
        profile_id=f"{split}_{idx:03d}",
        split=split,
        seed=seed,
        start_dt=start_dt,
        end_dt=dates[-1],
        n_days=n_days,
        effect=effect,
        regime=regime,
        no_meals=no_meals,
        include_oura=include_oura,
        habits=habits,
        oura_stats=oura_stats,
        bc_stats=bc_stats,
        cardio=cardio,
        n_oura_enriched=n_enriched,
        strength=strength,
    )
    (out_dir / "ground_truth.json").write_text(
        json.dumps(asdict(gt), indent=2) + "\n", encoding="utf-8"
    )
    return gt


def main() -> int:
    """CLI entrypoint generating one or more synthetic Stage 1 profiles."""
    parser = argparse.ArgumentParser(
        description="Generate synthetic Stage 1 longitudinal CSV profiles (personal + Oura v2)"
    )
    parser.add_argument("--out-dir", type=pathlib.Path, required=True)
    parser.add_argument("--split", choices=["train", "eval"], required=True)
    parser.add_argument("--count", type=int, default=5)
    parser.add_argument("--start-seed", type=int, default=None)
    parser.add_argument("--no-oura", action="store_true", help="Omit Oura CSV exports")
    args = parser.parse_args()

    start_seed = (
        args.start_seed if args.start_seed is not None else (0 if args.split == "train" else 1000)
    )
    for i in range(args.count):
        seed = start_seed + i
        gt = generate_profile(
            args.out_dir / f"{args.split}_{i:03d}",
            split=args.split,
            seed=seed,
            include_oura=not args.no_oura,
        )
        print(
            f"Generated {gt.profile_id} (seed={gt.seed}, effect={gt.sleep_weight_effect}, "
            f"regime={gt.weighin_regime}, habit_r={gt.planted_sleep_habit_weight_corr_14d}, "
            f"oura_r={gt.planted_oura_sleep_weight_corr_14d}, enriched={gt.n_oura_enriched_cardio})"
        )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
