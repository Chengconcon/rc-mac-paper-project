#!/usr/bin/env python3
"""
bellhop_preprocess.py  —  Bellhop 网格数据预处理工具

用途：
  1. 解析模式（--mode analytical）：基于 Thorp 吸收 + 球面扩展的解析传播损失
     模型生成网格数据，无需安装 Bellhop，可用于开发测试和基线对比。
  2. Bellhop 模式（--mode bellhop，TODO）：调用 Bellhop 程序生成 .shd/.arr
     文件，再解析为统一网格 JSON。

输出格式：
  {
    "metadata": { "source": "analytical"|"bellhop", ... },
    "source_level_db": 190.0,
    "range_m":  [r0, r1, ...],
    "depth_m":  [d0, d1, ...],
    "transmission_loss_db": [[TL(r0,d0), TL(r0,d1), ...], ...],
    "delay_s": [[delay(r0,d0), delay(r0,d1), ...], ...]
  }
"""

import argparse
import json
import math
import os
import sys
from pathlib import Path


def thorp_absorption(freq_khz: float) -> float:
    """Thorp 吸收系数 (dB/km)，适用于 0.1–100 kHz"""
    f2 = freq_khz ** 2
    alpha = (0.11 * f2 / (1 + f2)
             + 44.0 * f2 / (4100 + f2)
             + 2.75e-4 * f2
             + 0.003)
    return alpha


def analytical_tl(range_m: float, depth_rx: float, depth_tx: float,
                  freq_khz: float, spreading: float = 20.0,
                  c0: float = 1500.0) -> tuple:
    """
    解析传播损失 (TL, dB) 和单程延迟 (s)。
    TL = spreading * log10(slant_range) + absorption * km
    delay = slant_range / c0
    """
    dz = abs(depth_rx - depth_tx)
    slant_range = math.sqrt(range_m ** 2 + dz ** 2)
    if slant_range < 1.0:
        slant_range = 1.0  # 避免 log10(0)

    absorption = thorp_absorption(freq_khz)
    tl = spreading * math.log10(slant_range) + absorption * (slant_range / 1000.0)
    delay = slant_range / c0
    return tl, delay


def generate_analytical_grid(
    range_max: float = 5000.0,
    range_step: float = 50.0,
    depth_max: float = 200.0,
    depth_step: float = 5.0,
    source_depth: float = 40.0,
    freq_khz: float = 12.0,
    source_level_db: float = 190.0,
    spreading: float = 20.0,
    c0: float = 1500.0,
) -> dict:
    """生成解析模式下的网格数据"""

    ranges = []
    r = range_step  # 从 range_step 开始，避免 r=0
    while r <= range_max + 0.01:
        ranges.append(round(r, 2))
        r += range_step

    depths = []
    d = 0.0
    while d <= depth_max + 0.01:
        depths.append(round(d, 2))
        d += depth_step

    tl_grid = []
    delay_grid = []
    for ri in ranges:
        tl_row = []
        delay_row = []
        for di in depths:
            tl, delay = analytical_tl(ri, di, source_depth, freq_khz, spreading, c0)
            tl_row.append(round(tl, 4))
            delay_row.append(round(delay, 6))
        tl_grid.append(tl_row)
        delay_grid.append(delay_row)

    return {
        "metadata": {
            "source": "analytical",
            "description": "Thorp absorption + spherical spreading analytical model",
            "frequency_khz": freq_khz,
            "source_depth_m": source_depth,
            "sound_speed_mps": c0,
            "spreading_factor": spreading,
        },
        "source_level_db": source_level_db,
        "range_m": ranges,
        "depth_m": depths,
        "transmission_loss_db": tl_grid,
        "delay_s": delay_grid,
    }


def main():
    parser = argparse.ArgumentParser(
        description="Bellhop 网格数据预处理工具"
    )
    parser.add_argument(
        "--mode", choices=["analytical", "bellhop"], default="analytical",
        help="数据生成模式 (default: analytical)"
    )
    parser.add_argument(
        "--output", "-o", type=str, required=True,
        help="输出 JSON 网格文件路径"
    )
    parser.add_argument("--range-max", type=float, default=5000.0,
                        help="最大水平距离 (m)")
    parser.add_argument("--range-step", type=float, default=50.0,
                        help="距离步长 (m)")
    parser.add_argument("--depth-max", type=float, default=200.0,
                        help="最大深度 (m)")
    parser.add_argument("--depth-step", type=float, default=5.0,
                        help="深度步长 (m)")
    parser.add_argument("--source-depth", type=float, default=40.0,
                        help="声源深度 (m)")
    parser.add_argument("--freq", type=float, default=12.0,
                        help="频率 (kHz)")
    parser.add_argument("--source-level", type=float, default=190.0,
                        help="发射声源级 (dB)")
    parser.add_argument("--spreading", type=float, default=20.0,
                        help="扩展损耗系数")
    parser.add_argument("--c0", type=float, default=1500.0,
                        help="参考声速 (m/s)")

    args = parser.parse_args()

    if args.mode == "bellhop":
        # Bellhop 模式：生成环境文件 → 运行 bellhop.exe → 解析 .arr → 转换为网格
        # 需要安装 bellhop.exe 并通过 --bellhop-exe 参数指定路径
        try:
            from bellhop_env_builder import (
                generate_munk_ssp, isovelocity_ssp, write_env_file,
                write_ati_file,
            )
            from bellhop_runner import run_bellhop, parse_arr_file, arrivals_to_grid
        except ImportError:
            # 如果作为模块导入失败，尝试从同目录导入
            import importlib.util
            tools_dir = Path(__file__).parent
            spec_b = importlib.util.spec_from_file_location(
                "bellhop_env_builder", tools_dir / "bellhop_env_builder.py")
            mod_b = importlib.util.module_from_spec(spec_b)
            spec_b.loader.exec_module(mod_b)
            spec_r = importlib.util.spec_from_file_location(
                "bellhop_runner", tools_dir / "bellhop_runner.py")
            mod_r = importlib.util.module_from_spec(spec_r)
            spec_r.loader.exec_module(mod_r)
            generate_munk_ssp = mod_b.generate_munk_ssp
            isovelocity_ssp = mod_b.isovelocity_ssp
            write_env_file = mod_b.write_env_file
            write_ati_file = mod_b.write_ati_file
            run_bellhop = mod_r.run_bellhop
            parse_arr_file = mod_r.parse_arr_file
            arrivals_to_grid = mod_r.arrivals_to_grid

        output_path = Path(args.output)
        prefix = str(output_path.with_suffix(""))

        # 生成 SSP
        ssp = generate_munk_ssp(args.depth_max, step=5.0)

        # 生成 .env 文件
        receiver_depths = []
        d = args.depth_step
        while d <= args.depth_max:
            receiver_depths.append(d)
            d += args.depth_step

        write_env_file(
            path=prefix + ".env",
            title=f"bellhop_preprocess: {output_path.stem}",
            freq_hz=args.freq * 1000.0,  # freq 参数为 kHz
            ssp=ssp,
            source_depth_m=args.source_depth,
            receiver_depths_m=receiver_depths,
            range_max_m=args.range_max,
            depth_max_m=args.depth_max,
            run_type="A",
        )
        write_ati_file(prefix + ".ati", args.range_max)

        # 运行 Bellhop
        bellhop_exe = getattr(args, 'bellhop_exe', None)
        if not bellhop_exe:
            # 尝试从环境变量获取
            bellhop_exe = os.environ.get("BELLHOP_EXE", "bellhop.exe")

        arr_file = run_bellhop(prefix, bellhop_exe)

        # 解析 .arr 并转换为网格
        arrivals_data = parse_arr_file(arr_file, args.source_level)
        grid = arrivals_to_grid(arrivals_data)

        output_path.parent.mkdir(parents=True, exist_ok=True)
        with open(output_path, "w", encoding="utf-8") as f:
            json.dump(grid, f, indent=2, ensure_ascii=False)

        # 同时保存到达数据库
        arr_json_path = output_path.with_name(output_path.stem + "_arrivals.json")
        with open(arr_json_path, "w", encoding="utf-8") as f:
            json.dump(arrivals_data, f, indent=2, ensure_ascii=False)

        nr = len(grid["range_m"])
        nd = len(grid["depth_m"])
        print(f"[bellhop_preprocess] mode=bellhop")
        print(f"[bellhop_preprocess] grid: {nr} ranges × {nd} depths")
        print(f"[bellhop_preprocess] output grid:     {output_path}")
        print(f"[bellhop_preprocess] output arrivals: {arr_json_path}")
        sys.exit(0)

    grid = generate_analytical_grid(
        range_max=args.range_max,
        range_step=args.range_step,
        depth_max=args.depth_max,
        depth_step=args.depth_step,
        source_depth=args.source_depth,
        freq_khz=args.freq,
        source_level_db=args.source_level,
        spreading=args.spreading,
        c0=args.c0,
    )

    output_path = Path(args.output)
    output_path.parent.mkdir(parents=True, exist_ok=True)
    with open(output_path, "w", encoding="utf-8") as f:
        json.dump(grid, f, indent=2, ensure_ascii=False)

    nr = len(grid["range_m"])
    nd = len(grid["depth_m"])
    print(f"[bellhop_preprocess] mode={args.mode}")
    print(f"[bellhop_preprocess] grid: {nr} ranges × {nd} depths = {nr * nd} points")
    print(f"[bellhop_preprocess] range: [{grid['range_m'][0]}, {grid['range_m'][-1]}] m")
    print(f"[bellhop_preprocess] depth: [{grid['depth_m'][0]}, {grid['depth_m'][-1]}] m")
    print(f"[bellhop_preprocess] output: {output_path}")


if __name__ == "__main__":
    main()
