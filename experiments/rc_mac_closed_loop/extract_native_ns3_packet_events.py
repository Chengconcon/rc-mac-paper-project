#!/usr/bin/env python3
"""Normalize NS3Factory native packet event JSON into a CSV event log."""

from __future__ import annotations

import native_ns3_eval_tools as tools


def main() -> None:
    args = tools.docs_parser().parse_args()
    tools.extract_events(args)


if __name__ == "__main__":
    main()
