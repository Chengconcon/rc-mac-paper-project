#!/usr/bin/env python3
"""Plot supplementary implementation and sensitivity evidence."""

from __future__ import annotations

import sys
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

RUN = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RUN / "scripts"))
from plot_abmac_style_figures import METHOD_STYLE, SUPPLEMENT, ci, panel, save  # noqa: E402


def runtime_control() -> None:
    runtime = pd.read_csv(RUN / "data" / "summary" / "supp1_solver_runtime_summary.csv").sort_values("node_count")
    control = pd.read_csv(RUN / "data" / "summary" / "supp2_control_period_summary.csv").sort_values("control_period")
    fig, axes = plt.subplots(1, 3, figsize=(7.12, 2.55))
    axes[0].errorbar(runtime.node_count, runtime.mean_runtime_ms / 1000, yerr=ci(runtime, "runtime_ms") / 1000, color="#D95319", marker="o", capsize=2)
    axes[0].set(xlabel="Node number", ylabel="Scheduler runtime (s)")
    axes[1].plot(control.control_period, control.mean_control_overhead_s, color="#7E2F8E", marker="s")
    axes[1].set(xlabel="Control update period", ylabel="Control time (s/cycle)")
    axes[2].errorbar(control.control_period, 100 * control.mean_packet_delivery_ratio, yerr=100 * ci(control, "packet_delivery_ratio"), color="#D95319", marker="o", capsize=2)
    axes[2].set(xlabel="Control update period", ylabel="Packet delivery ratio (%)")
    for ax, label in zip(axes, "abc"):
        panel(ax, label)
    fig.subplots_adjust(wspace=0.42, bottom=0.24)
    save(fig, "figS1_runtime_control", supplementary=True)


def phy() -> None:
    data = pd.read_csv(RUN / "data" / "summary" / "supp3_phy_sensitivity_summary.csv")
    fig, axes = plt.subplots(1, 2, figsize=(7.12, 2.65))
    for method in ("AB-MAC scheduling core", "RDVS-MAC"):
        for width, marker in zip((1.0, 1.35, 1.7), ("s", "o", "^")):
            subset = data[(data.method == method) & np.isclose(data.per_width_db, width)].sort_values("snr_offset_db")
            base = METHOD_STYLE[method].copy()
            base["marker"] = marker
            axes[0].plot(subset.snr_offset_db, 100 * subset.mean_packet_delivery_ratio, label=f"{method.split()[0]}, w={width:g}", **base)
            axes[1].plot(subset.snr_offset_db, subset.mean_average_update_interval_s, **base)
    axes[0].set(xlabel="SNR offset (dB)", ylabel="Packet delivery ratio (%)")
    axes[1].set(xlabel="SNR offset (dB)", ylabel="Average update interval (s)")
    axes[0].legend(loc="best", ncol=2, columnspacing=0.6, handletextpad=0.25)
    for ax, label in zip(axes, "ab"):
        panel(ax, label)
    fig.subplots_adjust(wspace=0.29, bottom=0.23)
    save(fig, "figS2_phy_sensitivity", supplementary=True)


def one_factor() -> None:
    data = pd.read_csv(RUN / "data" / "summary" / "supp5_late_activation_summary.csv")
    fig, axes = plt.subplots(1, 2, figsize=(7.12, 2.55))
    for method in ("AB-MAC scheduling core", "RDVS-MAC"):
        subset = data[data.method == method].sort_values("late_activation")
        label = "AB-MAC core" if method.startswith("AB") else method
        axes[0].errorbar(subset.late_activation, 100 * subset.mean_collision_rate, yerr=100 * ci(subset, "collision_rate"), capsize=2, label=label, **METHOD_STYLE[method])
        axes[1].errorbar(subset.late_activation, subset.mean_average_update_interval_s, yerr=ci(subset, "average_update_interval_s"), capsize=2, label=label, **METHOD_STYLE[method])
    axes[0].set(xlabel="Late-path activation probability", ylabel="Collision rate (%)")
    axes[1].set(xlabel="Late-path activation probability", ylabel="Average update interval (s)")
    axes[0].legend(loc="best")
    axes[1].legend(loc="best")
    for ax, label in zip(axes, "ab"):
        panel(ax, label)
    fig.subplots_adjust(wspace=0.29, bottom=0.24)
    save(fig, "figS3_late_activation", supplementary=True)


def all_destination() -> None:
    scale = pd.read_csv(RUN / "data" / "summary" / "supplement_all_destination_scale.csv")
    severity = pd.read_csv(RUN / "data" / "summary" / "supplement_all_destination_severity.csv")
    fig, axes = plt.subplots(1, 2, figsize=(7.12, 2.55))
    for method in METHOD_STYLE:
        left = scale[scale.method == method].sort_values("node_count")
        right = severity[severity.method == method].sort_values("severity_eta")
        axes[0].plot(left.node_count, 100 * left.mean_all_destination_success, label=method.replace(" scheduling core", " core"), **METHOD_STYLE[method])
        axes[1].plot(right.severity_eta, 100 * right.mean_all_destination_success, **METHOD_STYLE[method])
    axes[0].set(xlabel="Node number", ylabel="All-destination success (%)")
    axes[1].set(xlabel=r"Residual severity $\eta$", ylabel="All-destination success (%)")
    axes[0].legend(loc="best", ncol=2, columnspacing=0.6, handletextpad=0.25)
    for ax, label in zip(axes, "ab"):
        panel(ax, label)
    fig.subplots_adjust(wspace=0.29, bottom=0.24)
    save(fig, "figS4_all_destination_success", supplementary=True)


def main() -> None:
    SUPPLEMENT.mkdir(parents=True, exist_ok=True)
    runtime_control()
    phy()
    one_factor()
    all_destination()


if __name__ == "__main__":
    main()
