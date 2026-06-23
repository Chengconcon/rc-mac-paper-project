#!/usr/bin/env python3
"""
bellhop_env_builder.py  —  Bellhop 环境文件批量生成器

根据场景参数自动生成 Bellhop 所需的完整输入文件套件：
  - .env  : 主环境文件（声速剖面、海底类型、几何配置）
  - .bty  : 海底地形文件（距离-深度剖面）
  - .ati  : 海面起伏文件（默认平坦）
  - .ssp  : 距离相关声速剖面文件（可选，range-dependent SSP）

用法：
  python bellhop_env_builder.py \\
    --output-prefix data/bellhop/my_scenario \\
    --title "My Scenario" \\
    --freq 12000 \\
        --source-depths 30,150,600 \
    --receiver-depths 10,30,50,70,90 \\
    --range-max 10000 \\
    --depth-max 200 \\
    --ssp-file data/ssp/measured_ssp.csv \\
    --bathymetry-file data/bathymetry/ridge_demo.json

SSP 文件格式 (.csv):
  depth_m,sound_speed_mps
  0,1540
  50,1520
  100,1505
  200,1500

如果不提供 --ssp-file，将使用 Munk profile 作为默认声速剖面。
"""

import argparse
import csv
import json
import math
import sys
from pathlib import Path
from typing import List, Optional, Tuple


def munk_ssp(depth_m: float, z_axis: float = 1300.0,
             c0: float = 1500.0, epsilon: float = 7.37e-3) -> float:
    """Munk canonical sound speed profile (深海典型剖面)"""
    z_tilde = 2.0 * (depth_m - z_axis) / z_axis
    return c0 * (1.0 + epsilon * (z_tilde - 1.0 + math.exp(-z_tilde)))


def isovelocity_ssp(depth_max: float, c0: float = 1500.0,
                     step: float = 10.0) -> List[Tuple[float, float]]:
    """等声速剖面"""
    ssp = []
    d = 0.0
    while d <= depth_max + 0.01:
        ssp.append((round(d, 1), c0))
        d += step
    return ssp


def generate_munk_ssp(depth_max: float, step: float = 10.0) -> List[Tuple[float, float]]:
    """生成 Munk 声速剖面"""
    ssp = []
    d = 0.0
    while d <= depth_max + 0.01:
        ssp.append((round(d, 1), round(munk_ssp(d), 2)))
        d += step
    return ssp


def load_ssp_csv(filepath: str) -> List[Tuple[float, float]]:
    """从 CSV 文件加载声速剖面 (depth_m, sound_speed_mps)"""
    ssp = []
    with open(filepath, 'r', encoding='utf-8') as f:
        reader = csv.DictReader(f)
        for row in reader:
            depth = float(row['depth_m'])
            speed = float(row['sound_speed_mps'])
            ssp.append((depth, speed))
    if not ssp:
        raise ValueError(f"Empty SSP file: {filepath}")
    ssp.sort(key=lambda x: x[0])
    return ssp


def clip_ssp_to_depth_max(ssp: List[Tuple[float, float]], depth_max: float) -> List[Tuple[float, float]]:
    """裁剪 SSP 到当前 Bellhop 水深，并在截断点补一个插值点。"""
    if not ssp:
        return ssp
    if ssp[-1][0] <= depth_max:
        return ssp
    if depth_max <= ssp[0][0]:
        return [(round(depth_max, 1), round(ssp[0][1], 2))]

    clipped: List[Tuple[float, float]] = []
    previous_depth, previous_speed = ssp[0]
    for depth, speed in ssp:
        if depth < depth_max:
            clipped.append((depth, speed))
            previous_depth, previous_speed = depth, speed
            continue
        if depth == depth_max:
            clipped.append((depth, speed))
            return clipped
        if previous_depth == depth:
            clipped.append((round(depth_max, 1), round(speed, 2)))
            return clipped
        ratio = (depth_max - previous_depth) / (depth - previous_depth)
        interpolated_speed = previous_speed + ratio * (speed - previous_speed)
        clipped.append((round(depth_max, 1), round(interpolated_speed, 2)))
        return clipped

    return clipped or ssp


def extend_ssp_to_depth_max(ssp: List[Tuple[float, float]], depth_max: float) -> List[Tuple[float, float]]:
    """当 SSP 未覆盖到 Bellhop 水深时，沿用最后一个声速值补到 depth_max。"""
    if not ssp:
        return ssp

    last_depth, last_speed = ssp[-1]
    if last_depth >= depth_max:
        return ssp

    extended = list(ssp)
    extended.append((round(depth_max, 1), round(last_speed, 2)))
    return extended


def load_bathymetry_json(filepath: str) -> List[Tuple[float, float]]:
    """从平台 JSON 格式加载海底地形 (range_m, depth_m)"""
    with open(filepath, 'r', encoding='utf-8') as f:
        data = json.load(f)
    ranges = data['range_m']
    depths = data['depth_m']
    if len(ranges) != len(depths):
        raise ValueError("Bathymetry: range_m and depth_m length mismatch")
    return list(zip(ranges, depths))


def write_env_file(
    path: str,
    title: str,
    freq_hz: float,
    ssp: List[Tuple[float, float]],
    source_depths_m: List[float],
    receiver_depths_m: List[float],
    range_max_m: float,
    depth_max_m: float,
    bottom_type: str = "A",
    bottom_roughness: float = 0.0,
    bottom_soundspeed: float = 1600.0,
    bottom_density: float = 1.8,
    bottom_attenuation: float = 0.8,
    num_range_points: int = 1001,
    run_type: str = "A",
):
    """
    写入 Bellhop .env 文件。

    run_type:
      'TL' — 传播损失（SHD 输出）
      'A'  — 到达结构（ARR 输出）
      'C'  — 相干传播损失
      'I'  — 非相干传播损失
      'S'  — 半相干传播损失
      'R'  — Ray tracing (RAY 输出)
    """
    nsd = len(source_depths_m)
    nrd = len(receiver_depths_m)
    nrr = num_range_points

    with open(path, 'w', encoding='ascii') as f:
        # Line 1: Title
        f.write(f"'{title}'\n")

        # Line 2: Frequency
        f.write(f"{freq_hz:.1f}\n")

        # Line 3: NMEDIA (number of media layers)
        f.write("1\n")

        # Line 4: Top option ('CVW' = vacuum above, 'SVW' = etc.)
        # 'QVW' = Analytic quarter-space with vacuum
        # 通常 'CVF' = curvilinear interpolation, vacuum above, file below
        f.write("'SVW'\n")

        # Line 5: Number of SSP points, 0.0 (dummy depth increment)
        f.write(f"  {len(ssp)}  0.0  {depth_max_m:.1f}\n")

        # SSP points: depth  sound_speed  /  (two-column per line)
        for depth, speed in ssp:
            f.write(f"  {depth:.1f}  {speed:.2f}  /\n")

        # Bottom boundary option
        # 'A' = acousto-elastic half-space
        f.write(f"'{bottom_type}'  {bottom_roughness:.1f}\n")

        # Bottom properties: depth  sound_speed  density  attenuation
        f.write(f"  {depth_max_m:.1f}  {bottom_soundspeed:.1f}  {bottom_density:.2f}  {bottom_attenuation:.2f}  /\n")

        # Source depths
        f.write(f"  {nsd}\n")
        sd_str = "  ".join(f"{d:.1f}" for d in source_depths_m)
        f.write(f"  {sd_str}  /\n")

        # Receiver depths
        f.write(f"  {nrd}\n")
        rd_str = "  ".join(f"{d:.1f}" for d in receiver_depths_m)
        f.write(f"  {rd_str}  /\n")

        # Receiver ranges (km for Bellhop)
        f.write(f"  {nrr}\n")
        f.write(f"  0.0  {range_max_m / 1000.0:.4f}  /\n")

        # Run type + beam option
        # 'A' for arrivals, 'G' for Gaussian beams
        f.write(f"'{run_type}'\n")

        # Number of beams (0 = automatic)
        f.write("  0\n")

        # Beam angles (min/max)
        f.write("  -80.0  80.0  /\n")

        # Calculation steps (auto)
        f.write(f"  0.0  {depth_max_m:.1f}  {range_max_m / 1000.0:.4f}\n")

    print(f"[bellhop_env_builder] Wrote .env: {path}")


def write_bty_file(path: str, bathymetry: List[Tuple[float, float]]):
    """写入 Bellhop .bty 海底地形文件"""
    with open(path, 'w', encoding='ascii') as f:
        f.write("'L'\n")  # 'L' = linear interpolation, 'C' = curvilinear
        f.write(f"  {len(bathymetry)}\n")
        for range_km, depth_m in [(r / 1000.0, d) for r, d in bathymetry]:
            f.write(f"  {range_km:.6f}  {depth_m:.2f}\n")
    print(f"[bellhop_env_builder] Wrote .bty: {path}")


def write_ati_file(path: str, range_max_m: float):
    """写入 Bellhop .ati 海面文件（默认平坦）"""
    with open(path, 'w', encoding='ascii') as f:
        f.write("'L'\n")
        f.write("  2\n")
        f.write(f"  0.000000  0.00\n")
        f.write(f"  {range_max_m / 1000.0:.6f}  0.00\n")
    print(f"[bellhop_env_builder] Wrote .ati: {path}")


def write_ssp_file(path: str, ssp: List[Tuple[float, float]]):
    """
    写入可被其他工具读取的 SSP CSV 文件。
    也可作为独立的声速剖面数据保存。
    """
    with open(path, 'w', encoding='utf-8', newline='') as f:
        writer = csv.writer(f)
        writer.writerow(['depth_m', 'sound_speed_mps'])
        for depth, speed in ssp:
            writer.writerow([depth, speed])
    print(f"[bellhop_env_builder] Wrote .ssp CSV: {path}")


def main():
    parser = argparse.ArgumentParser(
        description="Bellhop 环境文件批量生成器"
    )
    parser.add_argument("--output-prefix", "-o", type=str, required=True,
                        help="输出文件前缀 (e.g. data/bellhop/my_scenario)")
    parser.add_argument("--title", type=str, default="NS3_Factory Bellhop Run",
                        help="场景标题")
    parser.add_argument("--freq", type=float, default=12000.0,
                        help="频率 (Hz)")
    parser.add_argument("--source-depth", type=float, default=None,
                        help="单个声源深度 (m)，兼容旧参数")
    parser.add_argument("--source-depths", type=str, default=None,
                        help="声源深度列表，逗号分隔 (m)")
    parser.add_argument("--receiver-depths", type=str, default="10,30,50,70,90",
                        help="接收深度列表，逗号分隔 (m)")
    parser.add_argument("--range-max", type=float, default=10000.0,
                        help="最大水平距离 (m)")
    parser.add_argument("--depth-max", type=float, default=200.0,
                        help="最大水深 (m)")
    parser.add_argument("--ssp-file", type=str, default=None,
                        help="声速剖面 CSV 文件 (depth_m, sound_speed_mps)")
    parser.add_argument("--ssp-type", choices=["munk", "isovelocity"],
                        default="munk",
                        help="未指定 --ssp-file 时使用的默认 SSP 类型")
    parser.add_argument("--sound-speed", type=float, default=1500.0,
                        help="等声速值 (仅 --ssp-type isovelocity)")
    parser.add_argument("--bathymetry-file", type=str, default=None,
                        help="海底地形 JSON 文件 (平台格式: range_m, depth_m)")
    parser.add_argument("--run-type", choices=["A", "TL", "C", "I", "R"],
                        default="A",
                        help="Bellhop 运行类型: A=到达 TL=传播损失 R=射线追踪")
    parser.add_argument("--num-range-points", type=int, default=501,
                        help="距离轴采样点数")
    parser.add_argument("--bottom-type", type=str, default="A",
                        help="海底类型 (A=声弹性半空间)")
    parser.add_argument("--bottom-soundspeed", type=float, default=1600.0,
                        help="海底声速 (m/s)")
    parser.add_argument("--bottom-density", type=float, default=1.8,
                        help="海底密度 (g/cm³)")
    parser.add_argument("--bottom-attenuation", type=float, default=0.8,
                        help="海底衰减 (dB/λ)")

    args = parser.parse_args()

    prefix = Path(args.output_prefix)
    prefix.parent.mkdir(parents=True, exist_ok=True)

    if args.source_depths:
        source_depths = [float(x.strip()) for x in args.source_depths.split(',') if x.strip()]
    elif args.source_depth is not None:
        source_depths = [args.source_depth]
    else:
        source_depths = [30.0]

    receiver_depths = [float(x.strip()) for x in args.receiver_depths.split(',') if x.strip()]

    # SSP
    if args.ssp_file:
        ssp = load_ssp_csv(args.ssp_file)
        original_depth_max = ssp[-1][0]
        ssp = clip_ssp_to_depth_max(ssp, args.depth_max)
        ssp = extend_ssp_to_depth_max(ssp, args.depth_max)
        print(f"[bellhop_env_builder] Loaded SSP from {args.ssp_file}: "
              f"{len(ssp)} points, {ssp[0][0]}~{ssp[-1][0]} m")
        if original_depth_max > args.depth_max:
            print(f"[bellhop_env_builder] Clipped SSP from {original_depth_max} m to depth_max={args.depth_max} m")
        elif original_depth_max < args.depth_max:
            print(f"[bellhop_env_builder] Extended SSP from {original_depth_max} m to depth_max={args.depth_max} m")
    elif args.ssp_type == "munk":
        ssp = generate_munk_ssp(args.depth_max, step=5.0)
        print(f"[bellhop_env_builder] Generated Munk SSP: {len(ssp)} points")
    else:
        ssp = isovelocity_ssp(args.depth_max, args.sound_speed, step=10.0)
        print(f"[bellhop_env_builder] Generated isovelocity SSP: c0={args.sound_speed} m/s")

    # Bathymetry
    bathymetry = None
    if args.bathymetry_file:
        bathymetry = load_bathymetry_json(args.bathymetry_file)
        print(f"[bellhop_env_builder] Loaded bathymetry from {args.bathymetry_file}: "
              f"{len(bathymetry)} points")

    # 生成 .env 文件
    env_path = str(prefix) + ".env"
    write_env_file(
        path=env_path,
        title=args.title,
        freq_hz=args.freq,
        ssp=ssp,
        source_depths_m=source_depths,
        receiver_depths_m=receiver_depths,
        range_max_m=args.range_max,
        depth_max_m=args.depth_max,
        bottom_type=args.bottom_type,
        bottom_soundspeed=args.bottom_soundspeed,
        bottom_density=args.bottom_density,
        bottom_attenuation=args.bottom_attenuation,
        num_range_points=args.num_range_points,
        run_type=args.run_type,
    )

    # 生成 .bty 文件（如果有地形）
    if bathymetry:
        bty_path = str(prefix) + ".bty"
        write_bty_file(bty_path, bathymetry)

    # 生成 .ati 海面文件
    ati_path = str(prefix) + ".ati"
    write_ati_file(ati_path, args.range_max)

    # 保存 SSP CSV 副本
    ssp_csv_path = str(prefix) + "_ssp.csv"
    write_ssp_file(ssp_csv_path, ssp)

    print(f"\n[bellhop_env_builder] Done. Files generated with prefix: {prefix}")
    print(f"[bellhop_env_builder] Next step: run bellhop.exe {prefix}")


if __name__ == "__main__":
    main()
