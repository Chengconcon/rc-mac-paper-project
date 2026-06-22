# Similar Scenario Literature Map

| paper/topic | source | category | why |
| --- | --- | --- | --- |
| AS-MAC: adaptive scheduling for AUV-assisted UANs | https://ieeexplore.ieee.org/document/10706716 | structural_reference_only | It motivates sequence-slot and packet-delay scheduling, but its native AUV-assisted setting differs from peer-mobile relay update. |
| AB-MAC: adaptive scheduling/broadcast for AUV formation | https://ieeexplore.ieee.org/document/9992167 | structural_reference_only | It motivates variable-slot and collision-aware presentation style, but assumes formation/broadcast semantics rather than peer relay-update scheduling. |
| WOSS / Bellhop integration with ns-3 UAN | https://woss.dei.unipd.it/woss/doxygen_MD/ | adjacent_scenario_reference | Useful for platform credibility and channel modeling; it is not a same-scenario MAC baseline. |
| Aqua-Psim: NS-3 based underwater simulation platform with Bellhop context | https://dl.acm.org/doi/fullHtml/10.1145/3491315.3491337 | adjacent_scenario_reference | Supports the choice of Bellhop/ns-3 style simulation infrastructure, but not the DRR-RAFO scheduler baseline. |
| Heuristic collision-avoidance MAC for mobile underwater acoustic networks | https://dl.acm.org/doi/10.1145/3784941.3784960 | adjacent_scenario_reference | Mobile UAN and collision avoidance are related, but the scenario and objective are not verified as the same peer-mobile relay-update matrix. |

No verified same-scenario protocol baseline was found in the current scan. The paper therefore uses same-scenario internal baselines and treats AB-MAC / AS-MAC as structural references.
