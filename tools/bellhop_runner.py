#!/usr/bin/env python3
"""
bellhop_runner.py  —  Bellhop 批量运行与结果转换工具

功能：
  1. 调用 bellhop.exe 执行声线追踪
  2. 解析 Bellhop ASCII .arr 输出文件
  3. 转换为平台 JSON 到达数据库格式 (arrivals_database_v1)
  4. 可选：同时生成兼容现有 C++ 的 TL/delay 网格 JSON

用法：
  python bellhop_runner.py \\
    --env-prefix data/bellhop/my_scenario \\
    --bellhop-exe "C:/acoustics/bellhop.exe" \\
    --source-level 190 \\
    --output-json data/bellhop/my_scenario_arrivals.json \\
    --output-grid data/bellhop/my_scenario_grid.json

如果不指定 --bellhop-exe，则只解析已存在的 .arr 文件（跳过运行）。
"""

import argparse
import json
import math
import os
import subprocess
import sys
from pathlib import Path
from typing import Dict, List, Optional, Tuple


def run_bellhop(env_prefix: str, bellhop_exe: str, timeout: int = 300) -> str:
    """
    运行 bellhop.exe 并返回 .arr 文件路径。

    Bellhop 约定：给定 prefix.env，输出 prefix.arr（到达模式）
    """
    env_prefix_path = Path(env_prefix).resolve()
    bellhop_exe_path = Path(bellhop_exe).resolve()

    env_file = str(env_prefix_path) + ".env"
    if not os.path.isfile(env_file):
        raise FileNotFoundError(f"Bellhop .env file not found: {env_file}")

    if not os.path.isfile(bellhop_exe_path):
        raise FileNotFoundError(f"Bellhop executable not found: {bellhop_exe_path}")

    working_directory = str(env_prefix_path.parent)
    bellhop_prefix = env_prefix_path.name

    print(f"[bellhop_runner] Running: {bellhop_exe_path} {env_prefix_path}")
    print(f"[bellhop_runner] Working directory: {working_directory}")

    try:
        result = subprocess.run(
            [str(bellhop_exe_path), bellhop_prefix],
            capture_output=True,
            text=True,
            timeout=timeout,
            cwd=working_directory,
        )
        if result.returncode != 0:
            if result.stdout:
                print(f"[bellhop_runner] STDOUT: {result.stdout}", file=sys.stderr)
            print(f"[bellhop_runner] STDERR: {result.stderr}", file=sys.stderr)
            raise RuntimeError(
                f"Bellhop exited with code {result.returncode}")
        print(f"[bellhop_runner] Bellhop completed successfully")
    except subprocess.TimeoutExpired:
        raise RuntimeError(
            f"Bellhop timed out after {timeout}s")

    arr_file = str(env_prefix_path) + ".arr"
    if not os.path.isfile(arr_file):
        raise FileNotFoundError(
            f"Bellhop did not produce .arr file: {arr_file}")

    return arr_file


def parse_arr_file(arr_path: str, source_level_db: float = 190.0) -> dict:
    """
    解析 Bellhop ASCII .arr 文件，返回结构化数据。

    返回格式：
    {
        "frequency_hz": float,
        "source_depths_m": [float, ...],
        "receiver_depths_m": [float, ...],
        "ranges_m": [float, ...],
        "arrivals": [            # [sd_idx][rd_idx][rr_idx] = list of components
            [
                [
                    [{"amp_db", "delay_s", "launch_deg", "arrival_deg",
                      "sb", "bb", "path_m"}, ...],
                    ...
                ],
                ...
            ],
            ...
        ]
    }
    """
    with open(arr_path, 'r', encoding='ascii', errors='replace') as f:
        lines = f.readlines()

    idx = 0

    def next_line() -> str:
        nonlocal idx
        while idx < len(lines):
            line = lines[idx].strip()
            idx += 1
            if line:
                return line
        raise ValueError("Unexpected end of .arr file")

    def parse_tokens(line: str) -> list:
        """拆分并清洗一行中的所有 token"""
        return line.replace("'", "").split()

    def parse_int_token(token: str) -> int:
        return int(float(token))

    def read_values(count: int) -> List[float]:
        values = []
        while len(values) < count:
            tokens = parse_tokens(next_line())
            for t in tokens:
                try:
                    values.append(float(t))
                except ValueError:
                    continue
                if len(values) >= count:
                    break
        return values[:count]

    def read_counted_axis(first_line: Optional[str] = None) -> List[float]:
        line = first_line if first_line is not None else next_line()
        tokens = parse_tokens(line)
        if not tokens:
            raise ValueError("Malformed .arr file: missing axis definition")

        count = parse_int_token(tokens[0])
        values = []
        for token in tokens[1:]:
            values.append(float(token))
        while len(values) < count:
            tokens = parse_tokens(next_line())
            for token in tokens:
                values.append(float(token))
                if len(values) >= count:
                    break
        return values[:count]

    def build_legacy_component(tokens: List[str]) -> Optional[dict]:
        # legacy tokens: A_real A_imag Delay SrcAngle RcvAngle NumTop NumBot
        if len(tokens) < 7:
            return None

        a_real = float(tokens[0])
        a_imag = float(tokens[1])
        delay_s = float(tokens[2])
        src_angle = float(tokens[3])
        rcv_angle = float(tokens[4])
        top_bnc = parse_int_token(tokens[5])
        bot_bnc = parse_int_token(tokens[6])

        mag2 = a_real * a_real + a_imag * a_imag
        if mag2 > 0:
            amp_db = 20.0 * math.log10(math.sqrt(mag2)) + source_level_db
        else:
            amp_db = -999.0

        return {
            "amp_db": round(amp_db, 2),
            "delay_s": round(delay_s, 8),
            "launch_deg": round(src_angle, 2),
            "arrival_deg": round(rcv_angle, 2),
            "sb": top_bnc,
            "bb": bot_bnc,
            "path_m": round(delay_s * 1500.0, 2),
        }

    def build_modern_component(tokens: List[str]) -> Optional[dict]:
        # modern bellhopcxx / AT-2024 style tokens:
        # Amp PhaseDeg DelayReal DelayImag SrcAngle RcvAngle NumTop NumBot
        if len(tokens) < 8:
            return None

        amplitude = abs(float(tokens[0]))
        delay_s = float(tokens[2])
        src_angle = float(tokens[4])
        rcv_angle = float(tokens[5])
        top_bnc = parse_int_token(tokens[6])
        bot_bnc = parse_int_token(tokens[7])

        if amplitude > 0:
            amp_db = 20.0 * math.log10(amplitude) + source_level_db
        else:
            amp_db = -999.0

        return {
            "amp_db": round(amp_db, 2),
            "delay_s": round(delay_s, 8),
            "launch_deg": round(src_angle, 2),
            "arrival_deg": round(rcv_angle, 2),
            "sb": top_bnc,
            "bb": bot_bnc,
            "path_m": round(delay_s * 1500.0, 2),
        }

    def read_arrival_blocks(
        nsd: int,
        nrd: int,
        nrr: int,
        component_builder,
        has_source_maxline: bool = False,
    ) -> Tuple[List[List[List[List[dict]]]], int, List[int]]:
        all_arrivals = []
        total_arrivals = 0
        max_arrivals_per_source: List[int] = []
        for _ in range(nsd):
            if has_source_maxline:
                max_arrivals_per_source.append(parse_int_token(parse_tokens(next_line())[0]))

            sd_list = []
            for _ in range(nrd):
                rd_list = []
                for _ in range(nrr):
                    narr = parse_int_token(parse_tokens(next_line())[0])
                    components = []
                    for _ in range(narr):
                        component = component_builder(parse_tokens(next_line()))
                        if component is not None:
                            components.append(component)

                    components.sort(key=lambda c: c["delay_s"])
                    total_arrivals += len(components)
                    rd_list.append(components)
                sd_list.append(rd_list)
            all_arrivals.append(sd_list)

        return all_arrivals, total_arrivals, max_arrivals_per_source

    header_line = next_line()
    header_tokens = parse_tokens(header_line)
    header_tag = header_tokens[0].upper() if header_tokens else ""
    modern_counted_axes = header_tag in {"2D", "3D"}

    freq_hz = float(parse_tokens(next_line())[0])

    if modern_counted_axes:
        if header_tag != "2D":
            raise ValueError(
                f"Unsupported .arr dimensionality for current pipeline: {header_tag}")

        source_depths = read_counted_axis()
        receiver_depths = read_counted_axis()
        ranges_m = read_counted_axis()

        nsd = len(source_depths)
        nrd = len(receiver_depths)
        nrr = len(ranges_m)
        header_variant = "modern"

        all_arrivals, total_arrivals, max_arrivals_per_source = read_arrival_blocks(
            nsd, nrd, nrr, build_modern_component, has_source_maxline=True)
    else:
        dims = parse_tokens(next_line())
        if len(dims) < 3:
            raise ValueError("Malformed legacy .arr header: missing NSD/NRD/NRR")

        nsd, nrd, nrr = (
            parse_int_token(dims[0]),
            parse_int_token(dims[1]),
            parse_int_token(dims[2]),
        )
        source_depths = read_values(nsd)
        receiver_depths = read_values(nrd)
        ranges_km = read_values(nrr)
        ranges_m = [r * 1000.0 for r in ranges_km]
        header_variant = "legacy"

        all_arrivals, total_arrivals, max_arrivals_per_source = read_arrival_blocks(
            nsd, nrd, nrr, build_legacy_component)

    print(f"[bellhop_runner] Parsed {header_variant} header: freq={freq_hz} Hz, "
          f"NSD={nsd}, NRD={nrd}, NRR={nrr}")
    print(f"[bellhop_runner] Source depths: {source_depths}")
    print(f"[bellhop_runner] Receiver depths: {receiver_depths}")
    print(f"[bellhop_runner] Range: {ranges_m[0]:.0f} ~ {ranges_m[-1]:.0f} m")
    if max_arrivals_per_source:
        print(f"[bellhop_runner] Max arrivals per source: {max_arrivals_per_source}")

    print(f"[bellhop_runner] Total arrival components: {total_arrivals}")

    return {
        "format": "arrivals_database_v1",
        "frequency_hz": freq_hz,
        "source_level_db": source_level_db,
        "source_depths_m": source_depths,
        "receiver_depths_m": receiver_depths,
        "ranges_m": [round(r, 2) for r in ranges_m],
        "arrivals": all_arrivals,
    }


def arrivals_to_grid(arrivals_data: dict) -> dict:
    """
    从到达数据库生成兼容现有 C++ BellhopTransmission 的 TL/delay 网格 JSON。

    策略：
    - 对每个 (range, depth) 点取首达时延作为 delay
    - 取所有射线非相干叠加功率后转 TL
    """
    source_level = arrivals_data["source_level_db"]
    ranges_m = arrivals_data["ranges_m"]
    receiver_depths = arrivals_data["receiver_depths_m"]
    freq_hz = arrivals_data["frequency_hz"]

    # 使用第一个声源深度的数据
    sd_arrivals = arrivals_data["arrivals"][0]

    tl_grid = []
    delay_grid = []

    for rri, range_m in enumerate(ranges_m):
        tl_row = []
        delay_row = []
        for ri, rd in enumerate(receiver_depths):
            components = sd_arrivals[ri][rri]
            if components:
                # 首达时延
                first_delay = components[0]["delay_s"]
                # 非相干功率叠加 → 接收功率 → TL
                power_sum = sum(
                    10 ** (c["amp_db"] / 10.0) for c in components
                    if c["amp_db"] > -900
                )
                if power_sum > 0:
                    rx_power_db = 10.0 * math.log10(power_sum)
                    tl = source_level - rx_power_db
                else:
                    tl = 200.0  # 极大损耗

                tl_row.append(round(tl, 2))
                delay_row.append(round(first_delay, 8))
            else:
                # 无到达数据：用距离估算
                slant = math.sqrt(range_m ** 2 + rd ** 2)
                tl_row.append(round(20 * math.log10(max(slant, 1.0)), 2))
                delay_row.append(round(slant / 1500.0, 8))

        tl_grid.append(tl_row)
        delay_grid.append(delay_row)

    return {
        "description": f"Grid derived from Bellhop arrivals (freq={freq_hz} Hz)",
        "metadata": {
            "source": "bellhop",
            "frequency_hz": freq_hz,
        },
        "source_level_db": source_level,
        "range_m": ranges_m,
        "depth_m": receiver_depths,
        "transmission_loss_db": tl_grid,
        "delay_s": delay_grid,
    }


def main():
    parser = argparse.ArgumentParser(
        description="Bellhop 批量运行与结果转换工具"
    )
    parser.add_argument("--env-prefix", type=str, required=True,
                        help="Bellhop 环境文件前缀 (不含 .env 后缀)")
    parser.add_argument("--bellhop-exe", type=str, default=None,
                        help="bellhop.exe 路径 (省略则跳过运行，直接解析)")
    parser.add_argument("--source-level", type=float, default=190.0,
                        help="发射声源级 (dB)")
    parser.add_argument("--timeout", type=int, default=300,
                        help="Bellhop 运行超时 (秒)")
    parser.add_argument("--output-json", "-o", type=str, required=True,
                        help="输出 JSON 到达数据库文件路径")
    parser.add_argument("--output-grid", type=str, default=None,
                        help="可选：输出兼容旧格式的 TL/delay 网格 JSON")

    args = parser.parse_args()

    # Step 1: 运行 Bellhop（可选）
    arr_file = args.env_prefix + ".arr"
    if args.bellhop_exe:
        arr_file = run_bellhop(
            args.env_prefix, args.bellhop_exe, args.timeout)
    else:
        if not os.path.isfile(arr_file):
            print(f"ERROR: .arr file not found and --bellhop-exe not specified: {arr_file}",
                  file=sys.stderr)
            sys.exit(1)
        print(f"[bellhop_runner] Using existing .arr file: {arr_file}")

    # Step 2: 解析 .arr 文件
    arrivals_data = parse_arr_file(arr_file, args.source_level)

    # Step 3: 写出 JSON 到达数据库
    output_path = Path(args.output_json)
    output_path.parent.mkdir(parents=True, exist_ok=True)
    with open(output_path, 'w', encoding='utf-8') as f:
        json.dump(arrivals_data, f, indent=2, ensure_ascii=False)
    print(f"[bellhop_runner] Wrote arrivals database: {output_path}")

    # Step 4: 可选生成 TL/delay 网格
    if args.output_grid:
        grid_data = arrivals_to_grid(arrivals_data)
        grid_path = Path(args.output_grid)
        grid_path.parent.mkdir(parents=True, exist_ok=True)
        with open(grid_path, 'w', encoding='utf-8') as f:
            json.dump(grid_data, f, indent=2, ensure_ascii=False)
        print(f"[bellhop_runner] Wrote TL/delay grid: {grid_path}")

    print("\n[bellhop_runner] Pipeline complete.")
    print(f"  Arrivals DB : {args.output_json}")
    if args.output_grid:
        print(f"  TL/delay grid: {args.output_grid}")
    print(f"\n[bellhop_runner] To use in scenario JSON:")
    print(f'  "arr_json_file": "{args.output_json}"')


if __name__ == "__main__":
    main()
