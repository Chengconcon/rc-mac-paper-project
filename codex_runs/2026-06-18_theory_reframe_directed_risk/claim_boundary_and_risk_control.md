# Claim Boundary and Risk Control

This document records the limitations that must remain visible after the theory reframe. The revised paper should use these limitations as part of the scientific argument rather than hiding them.

## 1. Conditional Effectiveness

The method is expected to help only when candidate links exhibit heterogeneous or directed residual-risk structure. This is now a strength of the formulation: Proposition 5 predicts natural degeneration when residual-risk evidence is isotropic.

Allowed claim:

```text
Directed residual-risk anisotropy can provide scheduling gain beyond risk-calibrated guard sizing when candidate relay opportunities exhibit heterogeneous, directed, or asymmetric receiver-side residual risk.
```

Forbidden claim:

```text
The method is always beneficial.
```

## 2. Directed Risk Is Not Always Better Than Undirected Risk

The previous ablation recorded a directed-vs-undirected realized-collision worsening in `opposite_direction_asymmetric`: Full-RAFO collision was `0.00234`, while the undirected-risk variant was `0.00156`. This should be used to bound Proposition 3.

Interpretation:

- Directed residual risk creates an order-dependent planning lever.
- Realized-collision improvement depends on finite-sample estimation quality, objective weights, route/order interactions, and the scenario.
- The directed operator is theoretically necessary to represent ordering asymmetry, but it is not an unconditional dominance guarantee.

## 3. Blind Graph Reuse Can Be Harmful

The contribution decomposition showed that graph reuse alone is often negative. This supports the need for risk-calibrated reuse rather than blind reuse.

Suggested wording:

```text
Spatial reuse is beneficial only when the conflict graph and residual-risk margins jointly support compact receiver-side arrivals. Blind reuse can shorten the nominal frame while increasing realized timing risk.
```

## 4. Pair-Type Label Gain Is Limited

The current contribution decomposition reports zero independent label gain in the tested scenarios. Pair-type labels should be downgraded to explanatory descriptors or heuristic tie-breakers. The core contribution is the directed residual-risk structure, not the label taxonomy itself.

Allowed claim:

```text
Pair-type descriptors help interpret residual-delay compatibility and asymmetric residual risk.
```

Forbidden claim:

```text
The pair-type label classifier is independently proven to drive performance gains.
```

## 5. WOA-Derived Evidence Is Supplementary

The WOA-derived stress case supports pipeline plausibility and supplementary evidence. It should not be described as a real sea trial, a complete Bellhop/NS-3 robustness proof, or broad packet-level validation.

Allowed claim:

```text
The WOA-derived stress mini case is a supplementary pipeline sanity check under the same no-leakage planning discipline.
```

Forbidden claim:

```text
WOA-derived stress proves sea-trial robustness.
```

## 6. Oracle Reference Is Not Implementable

The oracle uses current realized residuals. It can be treated as a realized-collision lower-bound/reference. It is not a feasible planner and not necessarily an objective upper-bound.

## 7. Research-Positioning Boundary

The paper may compare research paradigms with AB-MAC-like and AS-MAC-like work: prior TDMA optimizations exploit structural properties of specific network forms, while this work exploits directed residual-risk structure in peer-mobile relay updates. It must not claim reproduction or direct performance superiority over original AB-MAC / AS-MAC.
