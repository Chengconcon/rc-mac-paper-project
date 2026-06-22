# WOA Polarization Report

This mini case uses the same opportunity set, residual histories, nominal delay inputs, conflict graph inputs, and no-leakage planning rules across schemes. It separates WOA-native/Bellhop-adapter benign context, WOA-derived mismatch, and WOA-derived stress with polarization tail.

This is WOA-derived supplementary evidence, not broad WOA/Bellhop/NS-3 packet-level robustness.

| case | Previous collision | Full collision | Full gain | stable route | Full frame length |
| --- | --- | --- | --- | --- | --- |
| woa_native_benign | 0.00035 | 0.00078 | -0.00043 | 2.8% | 0.2591 |
| woa_derived_mismatch | 0.00312 | 0.00104 | 0.00208 | 99.6% | 0.1869 |
| woa_derived_stress | 0.00226 | 0.00052 | 0.00174 | 100.0% | 0.1869 |

| case | boundary | same-direction pairs | opposite/asymmetric pairs | heavy-tail pairs |
| --- | --- | --- | --- | --- |
| woa_native_benign | WOA-native/Bellhop-adapter benign context | 0.003 | 0.433 | 1.789 |
| woa_derived_mismatch | WOA-derived profile mismatch | 0.003 | 0.433 | 1.789 |
| woa_derived_stress | WOA-derived stress with polarization tail | 0.003 | 0.433 | 1.789 |
