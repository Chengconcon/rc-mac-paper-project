#!/usr/bin/env python3
"""Generate IEEE-style native NS3Factory packet result figures."""

from __future__ import annotations

import native_ns3_eval_tools as tools


def main() -> None:
    args = tools.plot_parser().parse_args()
    tools.plot_figures(args)
    tools.build_docs(args.output.resolve())


if __name__ == "__main__":
    main()
