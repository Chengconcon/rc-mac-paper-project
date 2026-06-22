# Optimization Problem Formulation

## Candidate Opportunities and Conflict Graph

At frame \(k\), let \(\mathcal E_k\) denote the candidate transmission-opportunity set. Each opportunity is represented as

```latex
e=(u\rightarrow v, f, \hat{\tau}_{e,k}, d_e, p_e, c_e),
```

where \(u\) and \(v\) are the transmitting and receiving UUVs, \(f\) is the flow or update demand served by the opportunity, \(\hat{\tau}_{e,k}\) is the nominal propagation delay, \(d_e\) is the packet or aggregate transmission duration, \(p_e\) is the priority, and \(c_e\) is a nominal route or opportunity cost.

The opportunity conflict graph is

```latex
\mathcal G_k^c=(\mathcal E_k,\mathcal C_k).
```

An edge \((i,j)\in\mathcal C_k\) means that the two opportunities cannot be placed in the same reusable slot or cannot be tightly adjacent without temporal separation. Conflicts can arise from a common transmitter, common receiver, half-duplex operation, relay precedence, or an interference relation.

## Decision Variables

The online frame organizer chooses a frame plan \(\Pi_k\). A readable high-level formulation uses the following variables:

```latex
x_e\in\{0,1\}
```

indicates whether opportunity \(e\) is selected.

```latex
y_{e,\ell}\in\{0,1\}
```

indicates whether selected opportunity \(e\) is assigned to reusable slot \(\ell\).

```latex
z_{ij}\in\{0,1\}
```

indicates the ordered relation \(i\rightarrow j\) for conflicting opportunities placed in different slots.

```latex
s_{\ell,k}\ge 0
```

is the start time of slot \(\ell\).

```latex
g_{i\rightarrow j,k}\ge 0
```

is the risk-calibrated temporal separation used for the ordered pair \(i\rightarrow j\).

The frame also contains reusable-slot grouping decisions, relay-opportunity selection decisions, and precedence/order decisions. A full MILP is not necessary for the paper; RAFO is positioned as a practical heuristic solver for this chance-constrained combinatorial organization problem.

## Objective

For a candidate frame \(\Pi_k\), define

```latex
J(\Pi_k)
=
\alpha T_{\mathrm{frame}}(\Pi_k)
+
\beta \bar D(\Pi_k)
+
\gamma \Psi_{\mathrm{risk}}(\Pi_k)
+
\eta G_{\mathrm{guard}}(\Pi_k)
+
\lambda C_{\mathrm{route}}(\Pi_k).
```

Here \(T_{\mathrm{frame}}\) is the frame length, \(\bar D\) is mean or weighted update delay, \(G_{\mathrm{guard}}\) is total risk-calibrated temporal separation, and \(C_{\mathrm{route}}\) penalizes expensive or unstable route opportunities.

The directed residual-risk term is

```latex
\Psi_{\mathrm{risk}}(\Pi_k)
=
\sum_{(i,j)\in \mathcal B(\Pi_k)}
w_{ij}\phi_{i\rightarrow j,k},
```

where \(\mathcal B(\Pi_k)\) is the set of adjacent or near-adjacent conflicting opportunity pairs in the frame. The term \(\phi_{i\rightarrow j,k}\) is derived from the directed residual-risk margin, empirical tail probability, burst ratio, and optional pair-type descriptor computed from \(\mathcal F_k\).

## Constraints

**Traffic coverage.** Each required update demand must be served by one selected opportunity chain:

```latex
\sum_{e\in\mathcal E_k(f)} x_e \ge b_f,\quad \forall f\in\mathcal D_k.
```

Here \(b_f\) is the required service count or route-chain coverage requirement for flow \(f\).

**Relay precedence.** If opportunity \(j\) forwards packets received from opportunity \(i\), then \(i\) must precede \(j\):

```latex
s_{j,k}\ge s_{i,k}+d_i+\hat{\tau}_{i,k}+g_{i\rightarrow j,k}.
```

**Half-duplex and same-node constraints.** A node cannot transmit and receive incompatible opportunities in the same slot:

```latex
y_{i,\ell}+y_{j,\ell}\le 1,\quad \forall (i,j)\in\mathcal C_k^{\mathrm{hd}}.
```

**Conflict graph same-slot compatibility.** Conflicting opportunities cannot share a reusable slot:

```latex
y_{i,\ell}+y_{j,\ell}\le 1,\quad
\forall (i,j)\in\mathcal C_k,\ \forall \ell.
```

**Receiver-side chance constraint.** If \(i\) is scheduled before \(j\), receiver-side separation must satisfy

```latex
s_{j,k}-s_{i,k}
\ge
d_i+(\hat{\tau}_{i,k}-\hat{\tau}_{j,k})
+g_{i\rightarrow j,k}^{(\epsilon)}.
```

The margin \(g_{i\rightarrow j,k}^{(\epsilon)}\) is computed from the historical directed differential residual distribution conditioned on \(\mathcal F_k\).

**Frame length / update period.**

```latex
T_{\mathrm{frame}}(\Pi_k)\le T_{\max,k},
```

or, when hard feasibility is not required, violations are penalized in \(J(\Pi_k)\).

**Causal planning.**

```latex
\Pi_k=\pi(\mathcal F_k),
\qquad
r_{\cdot,k}\notin\mathcal F_k.
```

Current realized residuals, realized collisions, realized packet delays, and oracle information are excluded from the implementable planning decision.

## Interpretation

This problem formalizes RAFO as residual-risk-aware stochastic frame organization. The optimization target is not a generic underwater MAC optimum. It is the online selection of relay opportunities, slot order, reusable grouping, and risk-calibrated guards for a peer-mobile UUV update frame under causal receiver-side arrival uncertainty.
