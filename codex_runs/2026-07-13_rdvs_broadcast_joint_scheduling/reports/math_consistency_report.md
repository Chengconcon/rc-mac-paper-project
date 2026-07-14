# Mathematical Consistency Report

Result: PASS.

- Receiver intervals include packet airtime and Bellhop-derived late-arrival extension.
- Every ordered transition enforces common-receiver separation, next-transmitter half duplex, and minimum switching time.
- The fixed-order recursion and cyclic wrap yield the attainable lower bound \(F(\pi)=\sum c_{\pi_l,\pi_{l+1}}\).
- Held-Karp matches exhaustive enumeration on unit-test instances.
- A heuristic tour never numerically beats the exact optimum.
- Directional costs may differ, while common receiver-mode error cancels in residual differences.

Evidence: tests/test_broadcast_transition_model.py, tests/test_broadcast_scheduler.py, and logs/unit_tests.log.
