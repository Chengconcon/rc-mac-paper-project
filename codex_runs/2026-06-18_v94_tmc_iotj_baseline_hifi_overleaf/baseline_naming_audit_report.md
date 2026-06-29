# Baseline Naming Audit Report

asmac_source_verified = yes
abmac_source_verified = partial
asmac_abmac_naming_audit_status = partial

AS-MAC was checked against the retained reference DOI https://doi.org/10.1109/TMC.2024.3475428 and local WOA baseline scripts that use AS-MAC-like sequence-slot timing only as a timing baseline, not as a full protocol reproduction. AB-MAC could not be fully verified as a separate canonical protocol source from the current accessible materials; v9.4 therefore does not import unverified AB-MAC naming into the manuscript.

Naming rule used in v9.4: proposed method is DRR-RAFO / RAFO-DiffGuard; end-to-end guard ablations are RAFO-LinkGuard, RAFO-GaussGuard, RAFO-FixedGuard, and RAFO-PropOnly; mechanism decomposition uses LQ-Prop, LQ-DiffGuard, DRR-Prop, and DRR-RAFO; NSPP-related naming is NSPP-inspired PerturbationGuard only.
