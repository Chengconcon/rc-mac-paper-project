from __future__ import annotations

import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))

from run_broadcast_experiment_matrix import seed_block_ucb95  # noqa: E402


def test_seed_block_ucb_is_deterministic_and_one_sided():
    values = [0.0, 0.05, 0.10, 0.15, 0.20]
    first = seed_block_ucb95(values, seed=19, resamples=10000)
    second = seed_block_ucb95(values, seed=19, resamples=10000)
    assert first == second
    assert first >= np.mean(values)
    assert first <= max(values)
