# Experiment-Theory Name Mapping

| Experiment name | Theory role | Manuscript name |
|---|---|---|
| Full residual-calibrated max-tail | Risk-calibrated RAFO variant using max-tail ordered differential residual guard | Full directed residual-risk RAFO / Full DRR-RAFO |
| Fixed guard | Conservative non-adaptive guard baseline | Fixed guard baseline |
| Nominal variable-slot | Nominal schedule without residual-risk protection | Nominal scheduler |
| Link-level guard | Marginal residual baseline | Link-level residual guard |
| Covariance-only | Second-moment uncertainty baseline | Covariance-only risk proxy |
| Tail-only guard | Tail-based residual-risk baseline | Tail-only risk-calibrated guard |
| Serial-RCGuard-Full | Serial implementation of Lemma 1 pairwise differential residual guard | Serial risk-calibrated differential guard |
| RAFO-UndirectedResidualRisk | Collapses pair direction into an undirected risk proxy | Undirected residual-risk proxy |
| Full-RAFO-Polarization | Legacy experiment label for the full directed residual-risk route/order/guard solver | Full DRR-RAFO |
| Oracle-Polarization-UpperBound | Uses current realized residuals as reference | Non-implementable oracle reference |

## Manuscript Naming Rule

The v2 manuscript uses `Full directed residual-risk RAFO (Full DRR-RAFO)` as the formal name. Legacy experiment labels are not used as main manuscript terms.
