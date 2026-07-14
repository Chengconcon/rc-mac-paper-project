# RDVS Broadcast Joint-Scheduling Study

Status: completed evidence run, manuscript rewrite, and quality-gate pass on 2026-07-14.

## Scope

The active study is one mobile UUV formation with \(N\) members. Every member broadcasts one equal-length state packet once per cycle to the other \(N-1\) members. A temporary organizer publishes a direct one-hop cyclic schedule. The model does not introduce relays, routing, traffic priorities, clustering, or spatial reuse.

## Main Result

The preregistered order-value gate passed. Held-out calibration selected \(\epsilon=0.02\). RDVS-MAC controlled transition violations and receiver overlap in non-Gaussian E4/E6 residual regimes, but the protection lengthened the cycle and did not maximize reliable throughput there. This risk-cycle boundary is retained in the paper.

## Reproduction

From the repository root:

~~~powershell
python -m pytest codex_runs/2026-07-13_rdvs_broadcast_joint_scheduling/tests -q
python codex_runs/2026-07-13_rdvs_broadcast_joint_scheduling/scripts/run_broadcast_feasibility_gate.py
python codex_runs/2026-07-13_rdvs_broadcast_joint_scheduling/scripts/run_broadcast_experiment_matrix.py
python codex_runs/2026-07-13_rdvs_broadcast_joint_scheduling/scripts/analyze_broadcast_results.py
python codex_runs/2026-07-13_rdvs_broadcast_joint_scheduling/scripts/plot_broadcast_paper_figures.py
~~~

Compile the independent Overleaf package from overleaf/:

~~~powershell
pdflatex --interaction=nonstopmode --halt-on-error main.tex
pdflatex --interaction=nonstopmode --halt-on-error main.tex
~~~

## Entry Points

- Manuscript: manuscript/paper_RDVS_Broadcast.md
- Compiled IEEE draft: overleaf/main.pdf
- Figures: figures/
- Source CSV: data/
- LaTeX tables: tables/
- Reports: reports/
- Frozen old collection evidence: legacy_collection_case/

The packet evaluator implements NS-3-style receive events locally. The complete matrix is not represented as execution by an unmodified native NS-3 binary.
