# Reference Audit and Gap Report

## Scope

This audit uses the current manuscript references, local reference update tables, local boundary reports, and web spot-checks performed on Jun. 22, 2026. The goal is to prevent the new manuscript from relying on unverified or over-strong references.

## High-Level Result

The existing underwater acoustic MAC and UUV communication reference chain is mostly usable. AB-MAC and AS-MAC are strong structural references, but they should not be framed as direct performance baselines for the present peer-mobile relay update scenario. WOA23 references need correction: the local table listed the salinity DOI as `10.25921/z356-n111`, while NOAA/NCEI currently lists WOA23 Volume 2 Salinity with DOI `10.25923/70qt-9574`. A 2026 WCL robust scheduled MAC citation remains `candidate_to_verify` because the project has a local PDF reference but the web spot-check did not produce a stable official page during this run.

## Audited Reference Status

| Topic | Current candidate references | Status | Action |
|---|---|---|---|
| UUV formation and swarm communication | Yang et al. IEEE COMST 2021; Connor et al. IEEE Sensors Journal 2021; Qiu et al. IEEE TII 2020 | verified | Keep in introduction and scenario motivation |
| Underwater acoustic channel constraints | Akyildiz et al. Ad Hoc Networks 2005; Heidemann et al. Phil. Trans. R. Soc. A 2012; Kilfoyle and Baggeroer IEEE JOE 2000; Stojanovic and Preisig IEEE Communications Magazine 2009; Domingo Physical Communication 2008 | verified | Keep as physical-channel background |
| Underwater MAC surveys and practical MAC | Jiang IEEE COMST 2018; Zhu et al. IEEE TMC 2015 | verified | Keep as MAC background |
| Random/handshake underwater MAC | Chirdchoo et al. INFOCOM 2007; Ng et al. GLOBECOM 2008; Molins and Stojanovic OCEANS 2006 | verified | Keep but compress in Related Work |
| Scheduled, delay-aware, and variable-slot MAC | DOTS, Super-TDMA, AST-TDMA, two-phase broadcast, multi-AUV broadcast, graph TDMA, space-time-coupled MAC, packet-level slot scheduling | verified | Keep as structural scheduled-MAC foundation |
| AB-MAC | Liu et al. IEEE IoTJ 2023, doi: 10.1109/JIOT.2022.3227265 | verified | Use as variable-slot AUV formation structural reference, not direct baseline |
| AS-MAC | Guo et al. IEEE TMC 2025, doi: 10.1109/TMC.2024.3475428 | verified | Use as sequence-slot and packet-delay structural reference, not direct baseline |
| Robust spatial reuse | Diamant et al. IEEE JOE 2014 | verified | Keep as uncertainty-aware spatial reuse foundation |
| NSPP / robust scheduled MAC against node position perturbation | Yu et al. IEEE WCL 2026, doi listed locally as 10.1109/LWC.2026.3697758 | candidate_to_verify | Do not rely on it as a main verified baseline until IEEE Xplore/Crossref page is confirmed |
| Synchronization, localization, ranging | Syed and Heidemann INFOCOM 2006; Liu et al. IEEE TMC 2016; Paull et al. IEEE JOE 2014; Tan et al. Ocean Engineering 2011; Cario et al. OCEANS 2016 | verified | Keep as delay-state provider context |
| Chance constraints | Charnes, Cooper, and Symonds, Management Science 1958 | verified | Add for chance-constraint framing, no DOI forced |
| Empirical quantile / DKW | Dvoretzky, Kiefer, and Wolfowitz 1956; Massart 1990 | verified | Add only for finite-sample discussion, not main contribution |
| WOA23 product page | NOAA/NCEI World Ocean Atlas 2023 | verified | Add for WOA replay data provenance |
| WOA23 Temperature | NOAA Atlas NESDIS 89, doi: 10.25921/54bh-1613 | verified | Add for temperature fields |
| WOA23 Salinity | NOAA Atlas NESDIS 90, doi: 10.25923/70qt-9574 | verified | Correct local older DOI before final submission |
| SUNSET, Aqua-Sim, Aqua-Psim, real-sea MAC comparison | Local older references | remove_or_deprioritize | Do not include in main references unless evaluation actually uses these platforms or field data |

## Reference Gap List

| gap_topic | why_needed | current_candidate_refs | missing_evidence_type | search_query_suggestions | priority |
|---|---|---|---|---|---|
| Official verification for 2026 WCL robust scheduled MAC | Useful as uncertainty-aware scheduled MAC reference, but should not be cited as verified without stable metadata | Local PDF and local update table | IEEE Xplore or Crossref metadata page | `"A Robust Underwater Scheduled MAC Protocol Against Node Position Perturbation" IEEE`; `"10.1109/LWC.2026.3697758"` | high |
| Matched packet-delivery protocol baselines | Needed before claiming packet-delivery improvement over named protocols | AB-MAC, AS-MAC, nominal, fixed guard, link-level guard | Reproducible same topology, traffic, control overhead, and packet-outcome matrix | `"AS-MAC" "packet delay" "AUV-assisted"`, `"AB-MAC" "AUV formation" "variable slot"` | high |
| Finite-sample quantile guard citation choice | Needed if DKW margin is formalized in appendix | DKW 1956, Massart 1990 | Exact theorem statement and assumptions for dependent residual windows | `"DKW inequality dependent data quantile confidence band residual"` | medium |
| Acoustic mismatch and Bellhop replay methodology | Needed to justify WOA/Bellhop/NS-3 replay chain in final evaluation | NOAA WOA23, local NS3Factory archive | Official Bellhop/manual citation and replay methodology source | `"Bellhop acoustic ray tracing model citation"`, `"underwater acoustic Bellhop NS-3 simulation"` | medium |
| Field validation evidence | Needed only if manuscript claims sea-trial validation | None in current evidence chain | Real sea trial data or credible published comparison | `"underwater MAC real sea experiments Computer Communications 2015"` | low unless claims expand |

## Inserted Reference Changes in New Manuscript

The new manuscript keeps the core underwater MAC references and adds three theory/data references:

- chance-constrained programming origin;
- DKW and Massart for optional finite-sample empirical quantile guard;
- NOAA/NCEI WOA23 product, temperature, and salinity references.

The manuscript does not include the unverified 2026 WCL citation in its main reference list. It can be restored after official verification.
