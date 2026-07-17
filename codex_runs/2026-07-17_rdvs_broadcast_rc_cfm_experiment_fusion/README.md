# RDVS Broadcast and RC-CFM Experiment Fusion

This run retains the one-hop all-member broadcast transaction and ports the complete RC-CFM evidence matrix into that transaction. It does not reuse many-to-one packet results.

## Reproduce

```powershell
python scripts/run_fusion_matrix.py --stage all --workers 12
python scripts/run_fusion_ablation_order.py --workers 12
python scripts/run_fusion_dynamic.py --workers 12
python scripts/plot_fusion_figures.py
pytest -q
```

The Bellhop arrival database is the tracked source artifact in the adjacent `2026-07-17_rdvs_broadcast_mechanism_aligned_performance_search` run. The present scripts reference it read-only.

Compile `overleaf/main.tex` with `pdflatex`, `bibtex`, and two final `pdflatex` passes. The checked manuscript is `manuscript/paper_RDVS_Broadcast_RC_CFM_Experiment_Fusion.pdf`.

## Evidence Structure

- Fig. 3: independently evaluated operating-point calibration.
- Fig. 4--7: E4 network-scale sweep, 5--30 nodes.
- Fig. 8--11: E1--E6 external comparison at 20 nodes.
- Fig. 12: physical and scheduling module ablation.
- Fig. 13: directed-order value, exact gap, and runtime.
- Fig. 14: causal E1--E6 condition changes.

The overwritten composite scale file is retained only under `data/raw/archive_composite_overwrite/` and is excluded from all formal figures.
