from __future__ import annotations

import json
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]


def test_calibration_evaluation_and_dynamic_seeds_are_disjoint():
    config = json.loads(
        (ROOT / "configs" / "broadcast_experiment.json").read_text(
            encoding="utf-8"
        )
    )
    calibration = set(config["calibration_seeds"])
    evaluation = set(config["evaluation_seeds"])
    dynamic = set(config["dynamic_seeds"])
    assert len(calibration) == len(evaluation) == len(dynamic) == 10
    assert not calibration & evaluation
    assert not calibration & dynamic
    assert not evaluation & dynamic
