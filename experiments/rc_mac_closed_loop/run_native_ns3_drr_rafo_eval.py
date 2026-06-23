#!/usr/bin/env python3
"""Execute the native NS3Factory packet-level subset for the DRR-RAFO paper."""

from __future__ import annotations

import native_ns3_eval_tools as tools


def main() -> None:
    args = tools.run_parser().parse_args()
    tools.run_native_eval(args)


if __name__ == "__main__":
    main()
