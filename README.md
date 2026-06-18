# RC-MAC Paper Project

This repository contains the working manuscript, experiment scripts, summary
results, and paper-ready figures for the RC-MAC underwater acoustic MAC study.

## Key Files

- `inferpaper/论文完善版_RC_FTM_PDM_experiment_figures_refined.md`
  - current manuscript draft with Section VI figure references.
- `inferpaper/当前实验图审查报告.md`
  - review of the previous IEEE single figures.
- `inferpaper/实验参数优化与公平性审查.md`
  - parameter and fairness review.
- `inferpaper/最终图表设计方案_TMC风格.md`
  - final figure plan.
- `inferpaper/SectionVI图文嵌入说明.md`
  - where each final figure is embedded in Section VI.
- `experiments/rc_mac_closed_loop/make_final_tmc_figures.py`
  - script that regenerates the final TMC-style figures.
- `experiments/rc_mac_closed_loop/results/paper_figures_final_tmc/`
  - final SVG/PDF/PNG figures, source CSVs, and manifest.

## Reproduce Final Figures

```powershell
python experiments\rc_mac_closed_loop\make_final_tmc_figures.py
```

The final figure manifest is:

```text
experiments/rc_mac_closed_loop/results/paper_figures_final_tmc/final_figure_manifest.md
```

## Evidence Boundary

The tracked results support timing-collision and delay analysis under
controlled residuals and imported NS3Factory timing replay. The repository does
not claim packet-delivery improvement, a matched AS-MAC/AB-MAC baseline result,
or a complete WOA robustness matrix.

## Notes For Web Access

After this repository is pushed to a public Git hosting service, web tools can
access files through normal browser URLs, for example:

```text
https://github.com/<owner>/<repo>/blob/main/inferpaper/论文完善版_RC_FTM_PDM_experiment_figures_refined.md
https://raw.githubusercontent.com/<owner>/<repo>/main/inferpaper/论文完善版_RC_FTM_PDM_experiment_figures_refined.md
```
