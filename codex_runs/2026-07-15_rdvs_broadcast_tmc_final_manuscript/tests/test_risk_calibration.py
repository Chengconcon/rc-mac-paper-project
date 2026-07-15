from __future__ import annotations

import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))

from run_broadcast_experiment_matrix import (  # noqa: E402
    max_statistic_block_ucb95,
    seed_block_ucb95,
)


def test_seed_block_ucb_is_deterministic_and_one_sided():
    values = [0.0, 0.05, 0.10, 0.15, 0.20]
    first = seed_block_ucb95(values, seed=19, resamples=10000)
    second = seed_block_ucb95(values, seed=19, resamples=10000)
    assert first == second
    assert first >= np.mean(values)
    assert first <= max(values)


def test_max_statistic_bootstrap_is_deterministic_and_one_sided():
    values = np.asarray(
        [
            [0.02, 0.07, 0.04],
            [0.03, 0.10, 0.05],
            [0.01, 0.08, 0.06],
            [0.04, 0.09, 0.03],
        ]
    )
    first = max_statistic_block_ucb95(values, seed=29, resamples=10000)
    second = max_statistic_block_ucb95(values, seed=29, resamples=10000)
    assert first == second
    assert first >= np.max(values.mean(axis=0))


def test_max_statistic_is_invariant_to_edge_order():
    rng = np.random.default_rng(71)
    values = rng.uniform(0.0, 0.2, size=(10, 18))
    original = max_statistic_block_ucb95(values, seed=31, resamples=10000)
    reordered = max_statistic_block_ucb95(
        values[:, rng.permutation(values.shape[1])],
        seed=31,
        resamples=10000,
    )
    assert original == reordered
