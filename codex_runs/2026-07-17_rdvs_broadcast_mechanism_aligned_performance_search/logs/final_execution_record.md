# Final Execution Record

- Branch: `codex/round-rdvs-broadcast-mechanism-aligned-performance-search-20260717`
- Calibration, freeze, and independent evaluation completed with disjoint 10-seed partitions.
- AST-TDMA scheduling-core rows were added through the same packet evaluator after the first full rerun reached the command time limit; no existing method rows or frozen parameters were altered.
- Main figures regenerated: Fig. 1--Fig. 5.
- Supplementary figures regenerated: continuous severity, causal dynamic adaptation, and scheduler runtime.
- Manuscript compiled with `pdflatex -> bibtex -> pdflatex -> pdflatex` because local `latexmk` lacks Perl.
- Final PDF: 8 pages, 38 cited references, 0 undefined references, 0 overfull boxes, all fonts embedded, 0 Type 3 fonts.
- Visual QA: all pages rendered with Poppler; clipped Fig. 1 annotation corrected and rechecked.
- Unit tests: `31 passed in 0.98s`.
- Overleaf ZIP extracted and independently compiled: 8 pages, 0 undefined references, 0 overfull boxes.

## Adverse Findings Retained

- RDVS-MAC does not dominate NSPP-style throughput or AoI across scale and condition.
- Common-mode cancellation changes equal-reliability frame length by about 0.004% in the tested formation.
- Empirical versus Gaussian equal-reliability frame reduction peaks at 1.00%, below the planned 3--5% target.
- Residual-aware order reduces the frame by only 0.20% at the highest tested asymmetry, below the planned 10% target.
