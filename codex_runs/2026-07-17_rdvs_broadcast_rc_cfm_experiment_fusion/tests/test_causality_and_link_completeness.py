from __future__ import annotations

import inspect
import json
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
ARRIVALS = (
    ROOT.parent
    / "2026-07-17_rdvs_broadcast_mechanism_aligned_performance_search"
    / "source_inputs"
    / "bellhop"
    / "woa23_april_18n150e_native_arrivals.json"
)
sys.path.insert(0, str(ROOT / "scripts"))

from broadcast_transition_model import (  # noqa: E402
    BellhopArrivalDatabase,
    formation_geometry,
    generate_named_residuals,
    materialize_directed_links,
)
from broadcast_schedule_builder import build_schedule  # noqa: E402
from broadcast_schedule_builder import masked_observation  # noqa: E402


def _config():
    return json.loads((ROOT / "configs" / "broadcast_experiment.json").read_text(encoding="utf-8"))


def test_all_directed_links_present():
    database = BellhopArrivalDatabase(ARRIVALS)
    node_count = 9
    links, nominal, _, _ = materialize_directed_links(database, formation_geometry(node_count))
    assert len(links) == node_count * (node_count - 1)
    assert np.sum(np.isfinite(nominal)) == node_count * (node_count - 1)


def test_scheduler_uses_history_only():
    parameters = inspect.signature(build_schedule).parameters
    assert "history" in parameters
    assert "true_residual" not in parameters
    assert "current_residual" not in parameters


def test_current_residual_no_leakage():
    config = _config()
    database = BellhopArrivalDatabase(ARRIVALS)
    _, nominal, windows, _ = materialize_directed_links(database, formation_geometry(5))
    history = generate_named_residuals("Late-Multipath", config["history_frames"], nominal, windows, 31)
    first = build_schedule("RDVS-MAC", history, nominal, windows, 0.02, config)
    # Two incompatible current-cycle realizations are deliberately generated
    # but cannot enter the scheduler call.
    _future_a = generate_named_residuals("Baseline", 1, nominal, windows, 71)
    _future_b = generate_named_residuals("Persistent-NLOS", 1, nominal, windows, 91)
    second = build_schedule("RDVS-MAC", history, nominal, windows, 0.02, config)
    assert first.order == second.order
    assert np.array_equal(first.starts_s, second.starts_s)


def test_unobserved_true_residual_is_written_as_missing():
    residual = np.asarray(
        [[np.nan, 0.1, 0.2], [0.3, np.nan, 0.4], [0.5, 0.6, np.nan]]
    )
    events = [
        {"source_node": 0, "rx_id": 1, "residual_observed": True},
        {"source_node": 0, "rx_id": 2, "residual_observed": False},
    ]
    observed = masked_observation(residual, events, 3)
    assert observed[0, 1] == residual[0, 1]
    assert np.isnan(observed[0, 2])
