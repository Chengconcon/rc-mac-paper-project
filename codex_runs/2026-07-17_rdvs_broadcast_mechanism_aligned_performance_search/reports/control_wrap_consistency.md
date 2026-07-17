# Control and Wrap Consistency

The run uses control-as-cross-cycle protection. For last start s_last, first start s_first=0, wrap requirement c_wrap, data frame F, and control duration T_ctrl, the implemented constraint is

`F + T_ctrl + s_first - s_last >= c_wrap`.

For a fixed order, non-wrap starts are accumulated directly and

`F = sum(non-wrap costs) + max(0, c_wrap - T_ctrl)`.

The actual cycle is therefore `sum(non-wrap costs) + max(c_wrap, T_ctrl)`. Exact and heuristic solvers optimize this same control-aware objective. Unit tests verify the recursion, wrap inequality, and Held-Karp/enumeration agreement. In the tested regime c_wrap exceeds T_ctrl, so changing K alters reported control duration but not the total protected cycle; the supplementary control sweep confirms identical packet metrics across K.
