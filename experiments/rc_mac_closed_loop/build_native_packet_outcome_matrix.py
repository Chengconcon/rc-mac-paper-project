#!/usr/bin/env python3
"""Build packet-outcome matrices from native NS3Factory event logs."""

from __future__ import annotations

import native_ns3_eval_tools as tools


def main() -> None:
    args = tools.matrix_parser().parse_args()
    tools.build_matrix(args)
    tools.build_docs(args.output.resolve())


if __name__ == "__main__":
    main()
