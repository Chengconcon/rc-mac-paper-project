# AS-MAC-style figure manifest

Generated on 2026-06-17.

> Superseded on 2026-06-18: these n-by-m layout drafts are retained only for traceability. Use `experiments/rc_mac_closed_loop/results/paper_figures_ieee_single/` for the current IEEE single-figure outputs.

## Source command

```powershell
python experiments\rc_mac_closed_loop\make_asmac_style_figures.py
```

## Figures

- `fig_asmac_style_scalability_grid.svg` / `fig_asmac_style_scalability_grid.pdf`
  - Closed-loop scalability: node number and candidate count sweeps.
- `fig_asmac_style_mechanism_comparison.svg` / `fig_asmac_style_mechanism_comparison.pdf`
  - Controlled residual mechanism comparison: collision rate, frame length, packet delay.
- `fig_asmac_style_ns3_factory_replay.svg` / `fig_asmac_style_ns3_factory_replay.pdf`
  - NS3Factory WOA/Bellhop/NS-3 replay summary: ToA residual tail, SNR, multipath delay spread.

## Data table

- `asmac_style_source_values.csv`
  - Long-form values used by the three figures.

## Validation

- SVG XML parse: passed for all three SVG files.
- Chrome DOM text-bound check: `outsideTexts = 0` for all three SVG files.
- PDF export: passed for all three figures.
