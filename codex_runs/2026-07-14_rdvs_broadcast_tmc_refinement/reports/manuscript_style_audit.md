# Manuscript Style Audit

## Historical Writing Practices Worth Retaining

The historical collection manuscript uses a coherent IEEE progression from an application transaction, through a receiver-side timing model, to a protocol and then evidence. Its strongest reusable features are the compact three-item contribution list, the distinction between contention, deterministic propagation-aware, and uncertainty-aware MAC, the use of equations only when they advance the scheduling argument, and result paragraphs that connect an observation to its physical cause. Its complete bibliographic entries, including volume, issue, pages, year, and DOI, should also be retained.

## Problems in the Current Broadcast Draft

The broadcast problem and RC-BFM equations are substantially aligned, but the prose still reads as an execution report in several places. Expressions such as “preregistered gate passed,” “supported claim,” and “implementation boundary” interrupt the scientific argument. The evaluation is organized around pipeline completion rather than research questions, and it repeats the risk-throughput boundary too often. The draft also compresses the work into a conference layout, uses shortened references, and does not explain the residual-observation interface or control-overhead model at an appropriate journal level.

The current packet evidence has four material inconsistencies:

1. Packets are settled independently inside each cycle even though the mathematical cycle includes the last-to-first wrap edge.
2. Half-duplex settlement covers the transmitter airtime but not the pre-transmission switching interval.
3. Dynamic histories are updated with every simulated true residual, including links whose packet arrival was not observable.
4. Gaussian and empirical tails are compared at the same nominal epsilon rather than at matched held-out transition risk.

## Theory to Preserve

The all-member direct broadcast transaction, directed residual history, receiver arrival intervals, common-receiver residual difference, next-transmitter half-duplex constraint, empirical transition sample \(Y_{ij,t}\), cyclic cost sum, ATSP formulation, Held-Karp solver, and bounded heuristic are the paper’s necessary theoretical spine. The distinction between geometric order value and residual-driven order value should be made explicit rather than replacing the order model.

## Content to Remove or Compress

Quality-gate language, repository status, branch history, implementation checklists, script names, hash details, and repeated warnings about non-universal optimality belong only in internal reports. Synchronization, organizer election, residual-report packet fields, security, energy, routing, and relaying should not become new protocol sections. The paper needs one concise synchronization assumption, one residual-observation paragraph, one control-overhead equation, and one disclosure that the packet receiver-event simulator is local rather than an unmodified native NS-3 execution.
