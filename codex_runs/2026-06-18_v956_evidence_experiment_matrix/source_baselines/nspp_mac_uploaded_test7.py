# # # # #!/usr/bin/env python3
# # # # # -*- coding: utf-8 -*-

# # # # """
# # # # 最终完整版仿真代码 (全点显示版 + CSV数据保存)
# # # # ---------------------------
# # # # 特点：
# # # # 1. 显示每一个数据点 (无 markevery 跳过)。
# # # # 2. 保持统一的配色和样式。
# # # # 3. 包含精细调节的插图。
# # # # 4. [新增] 自动将仿真数据保存为 CSV 文件。
# # # # """

# # # # import os
# # # # import numpy as np
# # # # import pandas as pd
# # # # import matplotlib
# # # # import matplotlib.ticker as ticker # 别忘了在文件最上面导入这个
# # # # import matplotlib.pyplot as plt
# # # # import matplotlib.font_manager as fm
# # # # from scipy.stats import norm
# # # # from mpl_toolkits.axes_grid1.inset_locator import inset_axes, mark_inset

# # # # # -----------------------------
# # # # # 1. 全局设置
# # # # # -----------------------------
# # # # save_dir = "results_final_full_points"
# # # # os.makedirs(save_dir, exist_ok=True)

# # # # # === 字体与绘图风格设置 ===
# # # # plt.rcParams.update({
# # # #     'font.family': 'serif',
# # # #     'font.serif': ['Songti SC', 'Times New Roman', 'serif'],
# # # #     'axes.unicode_minus': False,
# # # #     'font.size': 12,
# # # #     'axes.linewidth': 1.2,
# # # #     'axes.grid': True,
# # # #     'grid.alpha': 0.3,
# # # #     'grid.linestyle': '--',
# # # #     'xtick.direction': 'in',
# # # #     'ytick.direction': 'in',
# # # #     'legend.frameon': True,
# # # #     'legend.framealpha': 0.9,
# # # #     'legend.edgecolor': 'gray',
# # # #     'savefig.dpi': 300,
# # # #     'savefig.bbox': 'tight'
# # # # })

# # # # # 仿真参数
# # # # np.random.seed(42)
# # # # v = 1500
# # # # Tf_default = 0.5
# # # # Tf_compare = 2.0
# # # # error_ratio = 0.05
# # # # MC_N = 200
# # # # b = 100
# # # # sending_rate_kbps = 4.0

# # # # # 变量范围
# # # # a_values = range(2, 20)
# # # # N_labels = [str(x**2) for x in a_values]
# # # # eta_values = [0.91, 0.92, 0.93, 0.99]

# # # # # 统一配色字典
# # # # STYLES = {
# # # #     0.91:  {'c': '#5DADE2', 'm': 'v', 'ls': '-'},
# # # #     0.92:  {'c': '#2874A6', 'm': 's', 'ls': '--'},
# # # #     0.93:  {'c': '#154360', 'm': 'p', 'ls': '-.'},
# # # #     0.99:  {'c': '#2ca02c', 'm': '^', 'ls': ':'},
# # # #     'Opt': {'c': '#d62728', 'm': 'd', 'ls': '-'},
# # # #     'Poll':{'c': '#7f7f7f', 'm': 'h', 'ls': '--'}
# # # # }

# # # # # -----------------------------
# # # # # 2. 调度算法 (保持不变)
# # # # # -----------------------------
# # # # def generate_nodes(a, d):
# # # #     coords = []
# # # #     for i in range(a):
# # # #         for j in range(a):
# # # #             x = i * d + np.random.rand() * d
# # # #             y = j * d + np.random.rand() * d
# # # #             coords.append([x, y])
# # # #     coords = np.array(coords)
# # # #     receiver = coords[0]
# # # #     dist = np.linalg.norm(coords - receiver, axis=1)
# # # #     return coords, dist

# # # # def apply_error(dist):
# # # #     delta = dist * np.random.uniform(-error_ratio, error_ratio, size=len(dist))
# # # #     return dist + delta

# # # # def heuristic_schedule(dist, Tf, v, eta):
# # # #     order = np.argsort(dist)
# # # #     t = np.zeros(len(dist))
# # # #     Phi_inv = norm.ppf(eta)
# # # #     sigma_d = error_ratio * dist
# # # #     guards = []
# # # #     for k in range(1, len(dist)):
# # # #         i, j = order[k-1], order[k]
# # # #         guard = Phi_inv * np.sqrt(sigma_d[i]**2 + sigma_d[j]**2) / v
# # # #         guards.append(guard)
# # # #         t[j] = t[i] + dist[i]/v + Tf + guard - dist[j]/v
# # # #     avg_guard = np.mean(guards) if guards else 0.0
# # # #     return t, avg_guard

# # # # def fixed_guard_schedule(dist, Tf, v):
# # # #     dist = np.asarray(dist, dtype=float)
# # # #     if len(dist) <= 1: return np.array([0.0]*len(dist)), 0.0
# # # #     max_delay = np.max(dist) / v
# # # #     slot_duration = Tf + (0.1) * max_delay
# # # #     order = np.argsort(dist)
# # # #     t = np.full(len(dist), np.inf)
# # # #     slot_ends = []
# # # #     for idx in order:
# # # #         send_time_cand = 0.0
# # # #         while True:
# # # #             arrival_start = send_time_cand + dist[idx] / v
# # # #             arrival_end = arrival_start + slot_duration
# # # #             conflict = False
# # # #             for prev_slot_end in slot_ends:
# # # #                 if arrival_start < prev_slot_end:
# # # #                     conflict = True; break
# # # #             if not conflict:
# # # #                 t[idx] = send_time_cand
# # # #                 slot_ends.append(arrival_end)
# # # #                 break
# # # #             else:
# # # #                 send_time_cand += slot_duration
# # # #     actual_arrivals = t + dist / v
# # # #     sorted_arrivals = np.sort(actual_arrivals)
# # # #     if len(sorted_arrivals) > 1:
# # # #         real_gaps = sorted_arrivals[1:] - (sorted_arrivals[:-1] + Tf)
# # # #         avg_real_guard = np.mean(real_gaps)
# # # #     else:
# # # #         avg_real_guard = 0.0
# # # #     return t, avg_real_guard

# # # # def polling_schedule(dist, Tf, v):
# # # #     order = np.argsort(dist)
# # # #     t = np.zeros(len(dist))
# # # #     gaps = []
# # # #     for k in range(1, len(dist)):
# # # #         i, j = order[k-1], order[k]
# # # #         t[j] = t[i] + Tf + (dist[i] + dist[j]) / v
# # # #         arr_i = t[i] + dist[i]/v
# # # #         arr_j = t[j] + dist[j]/v
# # # #         gaps.append(arr_j - arr_i - Tf)
# # # #     avg_guard = np.mean(gaps) if gaps else 0.0
# # # #     return t, avg_guard

# # # # def collision_probability(dist, t, Tf, v, MC=200):
# # # #     order = np.argsort(dist)
# # # #     total_packets = len(dist) * MC
# # # #     collided_packets = 0
# # # #     for _ in range(MC):
# # # #         d_e = apply_error(dist)
# # # #         arrival = t + d_e / v
# # # #         arrival_sorted = arrival[order]
# # # #         diffs = np.diff(arrival_sorted)
# # # #         collision_indices = np.where(diffs < Tf)[0]
# # # #         collided_packets += len(collision_indices)
# # # #     return collided_packets / total_packets

# # # # # -----------------------------
# # # # # 3. 仿真计算
# # # # # -----------------------------
# # # # print("开始仿真计算 (此步骤需要一些时间)...")
# # # # results = {
# # # #     "guard": {eta: [] for eta in eta_values},
# # # #     "coll_def": {eta: [] for eta in eta_values},
# # # #     "coll_comp": {eta: [] for eta in eta_values},
# # # #     "delay": {eta: [] for eta in eta_values},
# # # #     "thru_kbps": {eta: [] for eta in eta_values},
# # # # }
# # # # for key in results:
# # # #     results[key]["Opt"] = []
# # # #     results[key]["Poll"] = []

# # # # # Loop 1: Scale a
# # # # pkt_size_kb_def = Tf_default * sending_rate_kbps
# # # # for a in a_values:
# # # #     coords, dist = generate_nodes(a, b)
# # # #     N = len(dist)

# # # #     # Heuristic
# # # #     for eta in eta_values:
# # # #         t, g = heuristic_schedule(dist, Tf_default, v, eta)
# # # #         p = collision_probability(dist, t, Tf_default, v, MC=MC_N)
# # # #         arr = t + dist/v
# # # #         mx = np.max(arr) if np.max(arr) > 1e-9 else 1e-9
# # # #         results["guard"][eta].append(g * 1000)
# # # #         results["coll_def"][eta].append(p)
# # # #         results["delay"][eta].append(np.mean(arr))
# # # #         s_val = (N * (1 - p) * pkt_size_kb_def) / mx
# # # #         results["thru_kbps"][eta].append(s_val)

# # # #     # TDMA
# # # #     t_opt, g_opt = fixed_guard_schedule(dist, Tf_default, v)
# # # #     p_opt = collision_probability(dist, t_opt, Tf_default, v, MC=MC_N)
# # # #     arr_opt = t_opt + dist/v
# # # #     mx_opt = np.max(arr_opt) if np.max(arr_opt) > 1e-9 else 1e-9
# # # #     results["guard"]["Opt"].append(g_opt * 1000)
# # # #     results["coll_def"]["Opt"].append(p_opt)
# # # #     results["delay"]["Opt"].append(np.mean(arr_opt))
# # # #     results["thru_kbps"]["Opt"].append((N * (1 - p_opt) * pkt_size_kb_def) / mx_opt)

# # # #     # Polling
# # # #     t_poll, g_poll = polling_schedule(dist, Tf_default, v)
# # # #     p_poll = collision_probability(dist, t_poll, Tf_default, v, MC=MC_N)
# # # #     arr_poll = t_poll + dist/v
# # # #     mx_poll = np.max(arr_poll) if np.max(arr_poll) > 1e-9 else 1e-9
# # # #     results["guard"]["Poll"].append(g_poll * 1000)
# # # #     results["coll_def"]["Poll"].append(p_poll)
# # # #     results["delay"]["Poll"].append(np.mean(arr_poll))
# # # #     results["thru_kbps"]["Poll"].append((N * (1 - p_poll) * pkt_size_kb_def) / mx_poll)

# # # #     # Tf comparison
# # # #     for eta in eta_values:
# # # #         t, _ = heuristic_schedule(dist, Tf_compare, v, eta)
# # # #         p = collision_probability(dist, t, Tf_compare, v, MC=MC_N)
# # # #         results["coll_comp"][eta].append(p)
# # # #     t, _ = fixed_guard_schedule(dist, Tf_compare, v)
# # # #     p = collision_probability(dist, t, Tf_compare, v, MC=MC_N)
# # # #     results["coll_comp"]["Opt"].append(p)
# # # #     t, _ = polling_schedule(dist, Tf_compare, v)
# # # #     p = collision_probability(dist, t, Tf_compare, v, MC=MC_N)
# # # #     results["coll_comp"]["Poll"].append(p)

# # # # # Loop 2: Tf variable
# # # # a_fixed = 18
# # # # Tf_range = np.arange(0.1, 2.51, 0.2)
# # # # results_tf = {eta: [] for eta in eta_values}
# # # # results_tf["Opt"] = []
# # # # results_tf["Poll"] = []
# # # # coords_fix, dist_fix = generate_nodes(a_fixed, b)
# # # # N_fix = len(dist_fix)

# # # # for Tf_curr in Tf_range:
# # # #     pkt_size_kb = Tf_curr * sending_rate_kbps
# # # #     for eta in eta_values:
# # # #         t, _ = heuristic_schedule(dist_fix, Tf_curr, v, eta)
# # # #         p = collision_probability(dist_fix, t, Tf_curr, v, MC=MC_N)
# # # #         mx = np.max(t + dist_fix/v)
# # # #         mx = mx if mx > 1e-9 else 1e-9
# # # #         results_tf[eta].append((N_fix * (1 - p) * pkt_size_kb) / mx)

# # # #     t, _ = fixed_guard_schedule(dist_fix, Tf_curr, v)
# # # #     p = collision_probability(dist_fix, t, Tf_curr, v, MC=MC_N)
# # # #     results_tf["Opt"].append((N_fix * (1 - p) * pkt_size_kb) / np.max(t + dist_fix/v))
# # # #     t, _ = polling_schedule(dist_fix, Tf_curr, v)
# # # #     p = collision_probability(dist_fix, t, Tf_curr, v, MC=MC_N)
# # # #     results_tf["Poll"].append((N_fix * (1 - p) * pkt_size_kb) / np.max(t + dist_fix/v))

# # # # # -----------------------------
# # # # # 4. 数据保存模块 (新增)
# # # # # -----------------------------
# # # # print("正在将仿真数据保存为 CSV 文件...")

# # # # # 辅助函数：保存随 Scale 变化的数据 (Figs 1-4)
# # # # def save_scale_data(filename, data_dict):
# # # #     df = pd.DataFrame()
# # # #     df['a'] = list(a_values)
# # # #     df['N'] = [x**2 for x in a_values]

# # # #     # 添加 Heuristic 数据
# # # #     for eta in eta_values:
# # # #         df[f'Heu_{eta}'] = data_dict[eta]

# # # #     # 添加 TDMA 和 Polling
# # # #     df['TDMA'] = data_dict['Opt']
# # # #     df['Polling'] = data_dict['Poll']

# # # #     filepath = os.path.join(save_dir, filename)
# # # #     df.to_csv(filepath, index=False)
# # # #     print(f"  -> 已保存: {filename}")

# # # # # 保存 Fig 1: Guard Interval
# # # # save_scale_data("Fig1_Guard_Data.csv", results["guard"])

# # # # # 保存 Fig 2: Collision (0.5s)
# # # # save_scale_data("Fig2_Collision_0.5s_Data.csv", results["coll_def"])

# # # # # 保存 Fig 2: Collision (2.0s)
# # # # save_scale_data("Fig2_Collision_2.0s_Data.csv", results["coll_comp"])

# # # # # 保存 Fig 3: Delay
# # # # save_scale_data("Fig3_Delay_Data.csv", results["delay"])

# # # # # 保存 Fig 4: Throughput
# # # # save_scale_data("Fig4_Throughput_Data.csv", results["thru_kbps"])

# # # # # 保存 Fig 5: Throughput vs Tf (特殊处理，因为X轴不同)
# # # # df_tf = pd.DataFrame()
# # # # df_tf['Tf'] = Tf_range
# # # # for eta in eta_values:
# # # #     df_tf[f'Heu_{eta}'] = results_tf[eta]
# # # # df_tf['TDMA'] = results_tf['Opt']
# # # # df_tf['Polling'] = results_tf['Poll']
# # # # df_tf.to_csv(os.path.join(save_dir, "Fig5_Throughput_vs_Tf_Data.csv"), index=False)
# # # # print(f"  -> 已保存: Fig5_Throughput_vs_Tf_Data.csv")

# # # # print("所有数据保存完毕。\n")

# # # # # -----------------------------
# # # # # 5. 绘图通用函数
# # # # # -----------------------------
# # # # def set_equidistant_xaxis(ax):
# # # #     """统一设置X轴格式"""
# # # #     ax.set_xticks(a_values)
# # # #     ax.set_xticklabels(N_labels, rotation=45, fontsize=10)
# # # #     ax.set_xlabel("节点总数 $N$", fontsize=12)

# # # # # 统一参数 (移除了 markevery 和偏移量逻辑)
# # # # normal_ms = 8       # 主图 Marker 大小
# # # # normal_lw = 2.0     # 主图线宽
# # # # fine_ms = 4.5       # 插图 Marker 大小
# # # # fine_lw = 1.5       # 插图线宽
# # # # fine_mew = 0.8      # 插图 Marker 边缘宽

# # # # # -----------------------------
# # # # # 6. 开始绘图 (全点显示版)
# # # # # -----------------------------
# # # # print("开始绘制图表 (所有点可见)...")

# # # # # ==========================================
# # # # # Fig 1: Guard Interval (保护间隔)
# # # # # ==========================================
# # # # plt.figure(figsize=(10, 6))

# # # # # 绘制 Heuristic
# # # # for eta in eta_values:
# # # #     s = STYLES[eta]
# # # #     plt.plot(a_values, results["guard"][eta], marker=s['m'], ls=s['ls'], c=s['c'],
# # # #              lw=normal_lw, markersize=normal_ms,
# # # #              label=f"Heu $\eta={eta}$")

# # # # # 绘制 Opt 和 Poll
# # # # plt.plot(a_values, results["guard"]["Opt"], marker=STYLES['Opt']['m'], ls='-', c=STYLES['Opt']['c'],
# # # #          lw=2.5, markersize=normal_ms, label="TDMA", zorder=3)
# # # # plt.plot(a_values, results["guard"]["Poll"], marker=STYLES['Poll']['m'], ls=STYLES['Poll']['ls'], c=STYLES['Poll']['c'],
# # # #          lw=normal_lw, markersize=normal_ms, label="Polling")

# # # # plt.yscale('linear')
# # # # set_equidistant_xaxis(plt.gca())
# # # # plt.ylabel("平均接收间隔 (ms)", fontsize=12)
# # # # plt.title("图1: 数据包平均接收间隔分析", fontsize=14, fontweight='bold', pad=12)
# # # # plt.legend(loc='best')
# # # # # === 插图 (Inset) ===
# # # # ax_ins = inset_axes(plt.gca(), width="30%", height="27%", loc='lower left',
# # # #                     bbox_to_anchor=(0.6, 0.25, 1, 1), bbox_transform=plt.gca().transAxes)

# # # # zoom_x1, zoom_x2 = 10, 14
# # # # zoom_y1, zoom_y2 = 40, 135
# # # # target_etas = [0.91, 0.92, 0.93, 0.99]

# # # # for eta in eta_values:
# # # #     if eta in target_etas:
# # # #         s = STYLES[eta]
# # # #         ax_ins.plot(a_values, results["guard"][eta], marker=s['m'], ls=s['ls'], c=s['c'],
# # # #                     lw=fine_lw, markersize=fine_ms, markeredgewidth=fine_mew)

# # # # ax_ins.plot(a_values, results["guard"]["Opt"], marker=STYLES['Opt']['m'], ls='-', c=STYLES['Opt']['c'],
# # # #             lw=fine_lw, markersize=fine_ms, markeredgewidth=fine_mew)

# # # # # --- 关键修改点 1: 处理 X 轴 ---
# # # # set_equidistant_xaxis(ax_ins) # 先调用函数，生成刻度和数值
# # # # ax_ins.set_xlabel("")         # <--- 紧接着这一句！强制去掉“节点总数 N”这几个字

# # # # # --- 关键修改点 2: 处理 Y 轴密度 ---
# # # # # 你的范围是 40~135。
# # # # # 设为 20，刻度为: 40, 60, 80, 100, 120 (比较适中)
# # # # # 设为 10，刻度为: 40, 50, 60... (非常密集)
# # # # ax_ins.yaxis.set_major_locator(ticker.MultipleLocator(20))

# # # # # 设置范围和样式
# # # # ax_ins.set_xlim(zoom_x1, zoom_x2)
# # # # ax_ins.set_ylim(zoom_y1, zoom_y2)
# # # # ax_ins.set_facecolor('white')
# # # # ax_ins.grid(True, alpha=0.4, linestyle=':')

# # # # # 连接线
# # # # mark_inset(plt.gca(), ax_ins, loc1=2, loc2=4, fc="none", ec="0.4", linestyle="--")

# # # # plt.savefig(f"{save_dir}/Fig1_Guard.png")
# # # # plt.close()

# # # # # ==========================================
# # # # # Fig 2: Collision Probability (碰撞概率)
# # # # # ==========================================
# # # # plt.figure(figsize=(10, 6))

# # # # # --- 1. 主图绘制 ---

# # # # # A. 绘制 Heuristic (Tf=0.5s) -> 实线
# # # # for i, eta in enumerate(eta_values):
# # # #     s = STYLES[eta]
# # # #     plt.plot(a_values, results["coll_def"][eta], marker=s['m'], ls='-', c=s['c'],
# # # #              lw=normal_lw, markersize=normal_ms,
# # # #              label=f"Heu $\eta={eta}$ (0.5s)") # <--- 已有标签

# # # # # B. 绘制 Heuristic (Tf=2.0s) -> 虚线/点线 (关键修改：添加 label)
# # # # for i, eta in enumerate(eta_values):
# # # #     s = STYLES[eta]
# # # #     plt.plot(a_values, results["coll_comp"][eta], marker=s['m'], ls=':', c=s['c'], alpha=0.7,
# # # #              lw=normal_lw, markersize=normal_ms,
# # # #              markerfacecolor='none', # 空心点
# # # #              label=f"Heu $\eta={eta}$ (2.0s)") # <--- 【补上这里！】

# # # # # C. 绘制 Opt & Poll (0.5s)
# # # # plt.plot(a_values, results["coll_def"]["Opt"], marker=STYLES['Opt']['m'], ls='-', c=STYLES['Opt']['c'],
# # # #          lw=2.5, markersize=normal_ms, label="TDMA (0.5s)")
# # # # plt.plot(a_values, results["coll_def"]["Poll"], marker=STYLES['Poll']['m'], ls='-', c=STYLES['Poll']['c'],
# # # #          lw=normal_lw, markersize=normal_ms, label="Polling (0.5s)")

# # # # # D. 绘制 Opt & Poll (2.0s) (关键修改：添加 label)
# # # # plt.plot(a_values, results["coll_comp"]["Opt"], marker=STYLES['Opt']['m'], ls=':', c='darkred',
# # # #          lw=normal_lw, markersize=normal_ms, markerfacecolor='none',
# # # #          label="TDMA (2.0s)") # <--- 【补上这里！】

# # # # plt.plot(a_values, results["coll_comp"]["Poll"], marker=STYLES['Poll']['m'], ls=':', c='darkgreen',
# # # #          lw=normal_lw, markersize=normal_ms, markerfacecolor='none',
# # # #          label="Polling (2.0s)") # <--- 【补上这里！】

# # # # # --- 2. 主图设置 ---
# # # # set_equidistant_xaxis(plt.gca())
# # # # plt.ylabel("碰撞概率 $P_c$", fontsize=12)
# # # # plt.title("图2: 数据包碰撞概率对比 (Tf=0.5s vs 2.0s)", fontsize=14, fontweight='bold', pad=12)

# # # # # 【关键修改】图例设置
# # # # # ncol=3: 分3列显示，因为项太多了
# # # # # fontsize=9: 稍微调小字体防止挤出画面
# # # # plt.legend(loc='upper right', ncol=3, fontsize=9, framealpha=0.95)


# # # # # === Inset (插图) ===
# # # # ax_ins = inset_axes(plt.gca(), width="35%", height="20%", loc='lower left',
# # # #                     bbox_to_anchor=(0.55, 0.12, 1, 1), bbox_transform=plt.gca().transAxes)

# # # # # 1. 你的新范围
# # # # zoom_x1, zoom_x2 = 10, 16
# # # # zoom_y1, zoom_y2 = -0.00001, 0.00012

# # # # # 2. 绘制曲线 (代码逻辑不变)
# # # # target_etas = [0.92, 0.93, 0.99]
# # # # for eta in target_etas:
# # # #     s = STYLES[eta]
# # # #     # 0.5s
# # # #     ax_ins.plot(a_values, results["coll_def"][eta], marker=s['m'], ls='-', c=s['c'],
# # # #                 lw=fine_lw, markersize=fine_ms, markeredgewidth=fine_mew)
# # # #     # 2.0s
# # # #     ax_ins.plot(a_values, results["coll_comp"][eta], marker=s['m'], ls=':', c=s['c'],
# # # #                 lw=fine_lw, markersize=fine_ms, markeredgewidth=fine_mew, markerfacecolor='none')

# # # # # Opt 0.5s & 2.0s
# # # # ax_ins.plot(a_values, results["coll_def"]["Opt"], marker=STYLES['Opt']['m'], ls='-', c=STYLES['Opt']['c'],
# # # #             lw=fine_lw, markersize=fine_ms, markeredgewidth=fine_mew)
# # # # ax_ins.plot(a_values, results["coll_comp"]["Opt"], marker=STYLES['Opt']['m'], ls=':', c='darkred',
# # # #             lw=fine_lw, markersize=fine_ms, markeredgewidth=fine_mew, markerfacecolor='none')

# # # # # 3. 设置 X 轴
# # # # set_equidistant_xaxis(ax_ins)
# # # # ax_ins.set_xlabel("")

# # # # # --- 关键修改：调整 Y 轴刻度密度 ---
# # # # # 范围是 0.00012，所以我们将步长设为 0.00002 (2e-5)
# # # # # 这样会显示：0, 2e-5, 4e-5, 6e-5, 8e-5, 1e-4, 1.2e-4
# # # # ax_ins.yaxis.set_major_locator(ticker.MultipleLocator(0.00002))

# # # # # 4. 应用范围
# # # # ax_ins.set_xlim(zoom_x1, zoom_x2)
# # # # ax_ins.set_ylim(zoom_y1, zoom_y2)

# # # # ax_ins.set_facecolor('white')
# # # # ax_ins.grid(True, alpha=0.4, linestyle=':')


# # # # # 5. 强制科学计数法 (非常重要，否则刻度数字会太长)
# # # # ax_ins.ticklabel_format(style='sci', axis='y', scilimits=(0,0))

# # # # mark_inset(plt.gca(), ax_ins, loc1=1, loc2=3, fc="none", ec="0.4", linestyle="--")

# # # # plt.savefig(f"{save_dir}/Fig2_Collision.png")
# # # # plt.close()

# # # # # ==========================================
# # # # # Fig 3: Average Delay (平均时延)
# # # # # ==========================================
# # # # plt.figure(figsize=(10, 6))

# # # # # --- 主图绘制 ---
# # # # for eta in eta_values:
# # # #     s = STYLES[eta]
# # # #     plt.plot(a_values, results["delay"][eta], marker=s['m'], ls=s['ls'], c=s['c'],
# # # #              lw=normal_lw, markersize=normal_ms,
# # # #              label=f"Heu $\eta={eta}$")

# # # # plt.plot(a_values, results["delay"]["Opt"], marker=STYLES['Opt']['m'], ls=STYLES['Opt']['ls'], c=STYLES['Opt']['c'],
# # # #          lw=2.5, markersize=normal_ms, label="TDMA")
# # # # plt.plot(a_values, results["delay"]["Poll"], marker=STYLES['Poll']['m'], ls=STYLES['Poll']['ls'], c=STYLES['Poll']['c'],
# # # #          lw=normal_lw, markersize=normal_ms, label="Polling")

# # # # set_equidistant_xaxis(plt.gca())
# # # # plt.ylabel("平均时延 (s)", fontsize=12)
# # # # plt.title("图3: 数据包的平均时延", fontsize=14, fontweight='bold', pad=12)
# # # # plt.legend(loc='upper left')

# # # # # --- Inset (插图) ---
# # # # ax_ins = inset_axes(plt.gca(), width="30%", height="25%", loc='lower left',
# # # #                     bbox_to_anchor=(0.13, 0.25, 1, 1), bbox_transform=plt.gca().transAxes)

# # # # # 1. 动态计算范围 (保持你原有的逻辑)
# # # # zoom_x1, zoom_x2 = 8, 14
# # # # y_slice = []
# # # # # 提取 x=8 到 x=14 之间的数据用于计算 Y 轴范围
# # # # # 注意：a_values 是 2~19，索引对应需要换算。这里假设你之前的逻辑是正确的
# # # # # 为了更稳健，可以直接取 data list 对应的切片
# # # # idx_start = a_values.index(8)
# # # # idx_end = a_values.index(14) + 1 # +1 包含末尾

# # # # for k in eta_values:
# # # #     y_slice.extend(results["delay"][k][idx_start:idx_end])
# # # # # 加入 Opt 的数据防止范围算错
# # # # y_slice.extend(results["delay"]["Opt"][idx_start:idx_end])

# # # # zoom_y1, zoom_y2 = min(y_slice)*0.95, max(y_slice)*1.05 # 稍微缩紧一点留白

# # # # # 2. 绘制曲线
# # # # for eta in eta_values:
# # # #     s = STYLES[eta]
# # # #     ax_ins.plot(a_values, results["delay"][eta], marker=s['m'], ls=s['ls'], c=s['c'],
# # # #                 lw=fine_lw, markersize=fine_ms, markeredgewidth=fine_mew)

# # # # ax_ins.plot(a_values, results["delay"]["Opt"], marker=STYLES['Opt']['m'], ls='-', c=STYLES['Opt']['c'],
# # # #             lw=fine_lw, markersize=fine_ms, markeredgewidth=fine_mew)

# # # # # 3. 设置 X 轴 (去文字)
# # # # set_equidistant_xaxis(ax_ins)
# # # # ax_ins.set_xlabel("") # <--- 去掉文字

# # # # # 4. 设置 Y 轴 (增加刻度密度)
# # # # # 平均时延通常是几秒到几十秒。
# # # # # 假设范围是 5s ~ 15s，步长设为 2.0 比较合适；如果是 0.5s ~ 2s，步长设为 0.2。
# # # # # 这里我给一个比较通用的 0.5 或 1.0，你可以根据生成的图调整这个值
# # # # ax_ins.yaxis.set_major_locator(ticker.MultipleLocator(5))

# # # # ax_ins.set_xlim(zoom_x1, zoom_x2)
# # # # ax_ins.set_ylim(zoom_y1, zoom_y2)
# # # # ax_ins.set_facecolor('white')
# # # # ax_ins.grid(True, alpha=0.4, linestyle=':')

# # # # mark_inset(plt.gca(), ax_ins, loc1=2, loc2=4, fc="none", ec="0.4", linestyle="--")

# # # # plt.savefig(f"{save_dir}/Fig3_Delay.png")
# # # # plt.close()


# # # # # ==========================================
# # # # # Fig 4: Throughput vs Scale (吞吐率 vs 规模)
# # # # # ==========================================
# # # # plt.figure(figsize=(10, 6))

# # # # # --- 主图绘制 ---
# # # # for eta in eta_values:
# # # #     s = STYLES[eta]
# # # #     plt.plot(a_values, results["thru_kbps"][eta], marker=s['m'], ls=s['ls'], c=s['c'],
# # # #              lw=normal_lw, markersize=normal_ms,
# # # #              label=f"Heu $\eta={eta}$")

# # # # plt.plot(a_values, results["thru_kbps"]["Opt"], marker=STYLES['Opt']['m'], ls=STYLES['Opt']['ls'], c=STYLES['Opt']['c'],
# # # #          lw=2.5, markersize=normal_ms, label="TDMA")
# # # # plt.plot(a_values, results["thru_kbps"]["Poll"], marker=STYLES['Poll']['m'], ls=STYLES['Poll']['ls'], c=STYLES['Poll']['c'],
# # # #          lw=normal_lw, markersize=normal_ms, label="Polling")

# # # # set_equidistant_xaxis(plt.gca())
# # # # plt.ylabel("网络总吞吐率 (kbps)", fontsize=12)
# # # # plt.title(f"图4: 吞吐率 vs 节点规模 (Rate={sending_rate_kbps} kbps)", fontsize=14, fontweight='bold', pad=12)
# # # # plt.legend(loc='best')

# # # # # --- Inset (插图) ---
# # # # ax_ins = inset_axes(plt.gca(), width="35%", height="20%", loc='lower left',
# # # #                     bbox_to_anchor=(0.4, 0.23, 1, 1), bbox_transform=plt.gca().transAxes)

# # # # # 1. 范围设置
# # # # zoom_x1, zoom_x2 = 10, 16
# # # # zoom_y1, zoom_y2 = 3.0, 3.8

# # # # # 2. 绘制特定曲线 (只画高效的和 TDMA)
# # # # target_etas_thru = [0.91,0.92,0.93,0.99]
# # # # for eta in target_etas_thru:
# # # #     s = STYLES[eta]
# # # #     ax_ins.plot(a_values, results["thru_kbps"][eta], marker=s['m'], ls=s['ls'], c=s['c'],
# # # #                 lw=fine_lw, markersize=fine_ms, markeredgewidth=fine_mew)

# # # # ax_ins.plot(a_values, results["thru_kbps"]["Opt"], marker=STYLES['Opt']['m'], ls='-', c=STYLES['Opt']['c'],
# # # #             lw=fine_lw, markersize=fine_ms, markeredgewidth=fine_mew)

# # # # # 3. 设置 X 轴 (去文字)
# # # # set_equidistant_xaxis(ax_ins)
# # # # ax_ins.set_xlabel("") # <--- 去除文字

# # # # # 4. 设置 Y 轴 (增加刻度密度)
# # # # # 范围是 2.0 到 4.2。
# # # # # 设为 0.2，刻度为: 2.0, 2.2, 2.4 ... 4.0, 4.2 (比较密集)
# # # # # 设为 0.5，刻度为: 2.0, 2.5, 3.0 ... (比较稀疏)
# # # # ax_ins.yaxis.set_major_locator(ticker.MultipleLocator(0.2))

# # # # ax_ins.set_xlim(zoom_x1, zoom_x2)
# # # # ax_ins.set_ylim(zoom_y1, zoom_y2)
# # # # ax_ins.set_facecolor('white')
# # # # ax_ins.grid(True, alpha=0.4, linestyle=':')


# # # # mark_inset(plt.gca(), ax_ins, loc1=2, loc2=4, fc="none", ec="0.4", linestyle="--")

# # # # plt.savefig(f"{save_dir}/Fig4_Thru_Scale.png")
# # # # plt.close()


# # # # # ==========================================
# # # # # Fig 5: Throughput vs Tf (吞吐率 vs 包长)
# # # # # ==========================================
# # # # plt.figure(figsize=(10, 6))

# # # # # --- 主图绘制 ---
# # # # for eta in eta_values:
# # # #     s = STYLES[eta]
# # # #     plt.plot(Tf_range, results_tf[eta], marker=s['m'], ls=s['ls'], c=s['c'],
# # # #              lw=normal_lw, markersize=normal_ms,
# # # #              label=f"Heu $\eta={eta}$")

# # # # plt.plot(Tf_range, results_tf["Opt"], marker=STYLES['Opt']['m'], ls=STYLES['Opt']['ls'], c=STYLES['Opt']['c'],
# # # #          lw=2.5, markersize=normal_ms, label="TDMA")
# # # # plt.plot(Tf_range, results_tf["Poll"], marker=STYLES['Poll']['m'], ls=STYLES['Poll']['ls'], c=STYLES['Poll']['c'],
# # # #          lw=normal_lw, markersize=normal_ms, label="Polling")

# # # # # 理论最大值参考线
# # # # plt.axhline(y=sending_rate_kbps, color='gray', ls='--', alpha=0.5, lw=1.5, label="Max Theory Rate")

# # # # plt.xlabel("数据包长度 $T_f$ (s)", fontsize=12)
# # # # plt.ylabel("网络总吞吐率 (kbps)", fontsize=12)
# # # # plt.title(f"图5: 吞吐率 vs 包长参数", fontsize=14, fontweight='bold', pad=12)
# # # # plt.legend(loc='lower right')

# # # # # --- Inset (插图) ---
# # # # ax_ins = inset_axes(plt.gca(), width="30%", height="25%", loc='lower left',
# # # #                     bbox_to_anchor=(0.25, 0.5, 1, 1), bbox_transform=plt.gca().transAxes)

# # # # # 1. 范围设置
# # # # zoom_x1, zoom_x2 = 0.5, 1.2
# # # # zoom_y1, zoom_y2 = 3.0, 3.9

# # # # # 2. 绘制特定曲线 (只画高效区)
# # # # for eta in [0.91,0.92,0.93,0.99]:
# # # #     s = STYLES[eta]
# # # #     ax_ins.plot(Tf_range, results_tf[eta], marker=s['m'], ls=s['ls'], c=s['c'],
# # # #                 lw=fine_lw, markersize=fine_ms, markeredgewidth=fine_mew)

# # # # ax_ins.plot(Tf_range, results_tf["Opt"], marker=STYLES['Opt']['m'], ls='-', c=STYLES['Opt']['c'],
# # # #             lw=fine_lw, markersize=fine_ms, markeredgewidth=fine_mew)

# # # # # 3. 设置 X 轴 (去除文字)
# # # # # 注意：图5的横坐标是连续的时间 Tf，不需要调用 set_equidistant_xaxis
# # # # ax_ins.set_xlabel("")

# # # # # 4. 设置 Y 轴 (增加刻度密度)
# # # # # 范围是 3.0 到 4.1 (跨度 1.1)
# # # # # 设为 0.1，刻度为: 3.0, 3.1, 3.2 ... 4.0, 4.1 (非常详细，能看清峰值)
# # # # ax_ins.yaxis.set_major_locator(ticker.MultipleLocator(0.2))

# # # # ax_ins.set_xlim(zoom_x1, zoom_x2)
# # # # ax_ins.set_ylim(zoom_y1, zoom_y2)
# # # # ax_ins.set_facecolor('white')
# # # # ax_ins.grid(True, alpha=0.4, linestyle=':')

# # # # mark_inset(plt.gca(), ax_ins, loc1=2, loc2=4, fc="none", ec="0.4", linestyle="--")

# # # # plt.savefig(f"{save_dir}/Fig5_Thru_Tf.png")
# # # # plt.close()

# # # # print(f"\n全部图表已优化并保存至: {save_dir}")
# # # #!/usr/bin/env python3
# # # # -*- coding: utf-8 -*-

# # # """
# # # 最终完整版仿真代码 (全点显示版 + CSV数据保存 + 全英文无标题大字体版)
# # # ---------------------------
# # # 特点：
# # # 1. 显示每一个数据点 (无 markevery 跳过)。
# # # 2. 保持统一的配色和样式。
# # # 3. 包含精细调节的插图。
# # # 4. 自动将仿真数据保存为 CSV 文件。
# # # 5. 全英文标签，去除标题，放大整体字体，图例更新为 NSPP。
# # # """

# # # import os
# # # import numpy as np
# # # import pandas as pd
# # # import matplotlib
# # # import matplotlib.ticker as ticker
# # # import matplotlib.pyplot as plt
# # # import matplotlib.font_manager as fm
# # # from scipy.stats import norm
# # # from mpl_toolkits.axes_grid1.inset_locator import inset_axes, mark_inset

# # # # -----------------------------
# # # # 1. 全局设置
# # # # -----------------------------
# # # save_dir = "results_final_full_points"
# # # os.makedirs(save_dir, exist_ok=True)

# # # # === 字体与绘图风格设置 ===
# # # plt.rcParams.update({
# # #     'font.family': 'serif',
# # #     'font.serif': ['Times New Roman', 'serif'], # 改为纯英文配置
# # #     'axes.unicode_minus': False,
# # #     'font.size': 14,             # 基础字体调大
# # #     'axes.labelsize': 16,        # 坐标轴标签进一步调大
# # #     'xtick.labelsize': 14,
# # #     'ytick.labelsize': 14,
# # #     'legend.fontsize': 12,       # 图例字体
# # #     'axes.linewidth': 1.2,
# # #     'axes.grid': True,
# # #     'grid.alpha': 0.3,
# # #     'grid.linestyle': '--',
# # #     'xtick.direction': 'in',
# # #     'ytick.direction': 'in',
# # #     'legend.frameon': True,
# # #     'legend.framealpha': 0.9,
# # #     'legend.edgecolor': 'gray',
# # #     'savefig.dpi': 300,
# # #     'savefig.bbox': 'tight'
# # # })

# # # # 仿真参数
# # # np.random.seed(42)
# # # v = 1500
# # # Tf_default = 0.5
# # # Tf_compare = 2.0
# # # error_ratio = 0.05
# # # MC_N = 200
# # # b = 100
# # # sending_rate_kbps = 4.0

# # # # 变量范围
# # # a_values = range(2, 20)
# # # N_labels = [str(x**2) for x in a_values]
# # # eta_values = [0.91, 0.92, 0.93, 0.99]

# # # # 统一配色字典
# # # STYLES = {
# # #     0.91:  {'c': '#5DADE2', 'm': 'v', 'ls': '-'},
# # #     0.92:  {'c': '#2874A6', 'm': 's', 'ls': '--'},
# # #     0.93:  {'c': '#154360', 'm': 'p', 'ls': '-.'},
# # #     0.99:  {'c': '#2ca02c', 'm': '^', 'ls': ':'},
# # #     'Opt': {'c': '#d62728', 'm': 'd', 'ls': '-'},
# # #     'Poll':{'c': '#7f7f7f', 'm': 'h', 'ls': '--'}
# # # }

# # # # -----------------------------
# # # # 2. 调度算法 (保持不变)
# # # # -----------------------------
# # # def generate_nodes(a, d):
# # #     coords = []
# # #     for i in range(a):
# # #         for j in range(a):
# # #             x = i * d + np.random.rand() * d
# # #             y = j * d + np.random.rand() * d
# # #             coords.append([x, y])
# # #     coords = np.array(coords)
# # #     receiver = coords[0]
# # #     dist = np.linalg.norm(coords - receiver, axis=1)
# # #     return coords, dist

# # # def apply_error(dist):
# # #     delta = dist * np.random.uniform(-error_ratio, error_ratio, size=len(dist))
# # #     return dist + delta

# # # def heuristic_schedule(dist, Tf, v, eta):
# # #     order = np.argsort(dist)
# # #     t = np.zeros(len(dist))
# # #     Phi_inv = norm.ppf(eta)
# # #     sigma_d = error_ratio * dist
# # #     guards = []
# # #     for k in range(1, len(dist)):
# # #         i, j = order[k-1], order[k]
# # #         guard = Phi_inv * np.sqrt(sigma_d[i]**2 + sigma_d[j]**2) / v
# # #         guards.append(guard)
# # #         t[j] = t[i] + dist[i]/v + Tf + guard - dist[j]/v
# # #     avg_guard = np.mean(guards) if guards else 0.0
# # #     return t, avg_guard

# # # def fixed_guard_schedule(dist, Tf, v):
# # #     dist = np.asarray(dist, dtype=float)
# # #     if len(dist) <= 1: return np.array([0.0]*len(dist)), 0.0
# # #     max_delay = np.max(dist) / v
# # #     slot_duration = Tf + (0.1) * max_delay
# # #     order = np.argsort(dist)
# # #     t = np.full(len(dist), np.inf)
# # #     slot_ends = []
# # #     for idx in order:
# # #         send_time_cand = 0.0
# # #         while True:
# # #             arrival_start = send_time_cand + dist[idx] / v
# # #             arrival_end = arrival_start + slot_duration
# # #             conflict = False
# # #             for prev_slot_end in slot_ends:
# # #                 if arrival_start < prev_slot_end:
# # #                     conflict = True; break
# # #             if not conflict:
# # #                 t[idx] = send_time_cand
# # #                 slot_ends.append(arrival_end)
# # #                 break
# # #             else:
# # #                 send_time_cand += slot_duration
# # #     actual_arrivals = t + dist / v
# # #     sorted_arrivals = np.sort(actual_arrivals)
# # #     if len(sorted_arrivals) > 1:
# # #         real_gaps = sorted_arrivals[1:] - (sorted_arrivals[:-1] + Tf)
# # #         avg_real_guard = np.mean(real_gaps)
# # #     else:
# # #         avg_real_guard = 0.0
# # #     return t, avg_real_guard

# # # def polling_schedule(dist, Tf, v):
# # #     order = np.argsort(dist)
# # #     t = np.zeros(len(dist))
# # #     gaps = []
# # #     for k in range(1, len(dist)):
# # #         i, j = order[k-1], order[k]
# # #         t[j] = t[i] + Tf + (dist[i] + dist[j]) / v
# # #         arr_i = t[i] + dist[i]/v
# # #         arr_j = t[j] + dist[j]/v
# # #         gaps.append(arr_j - arr_i - Tf)
# # #     avg_guard = np.mean(gaps) if gaps else 0.0
# # #     return t, avg_guard

# # # def collision_probability(dist, t, Tf, v, MC=200):
# # #     order = np.argsort(dist)
# # #     total_packets = len(dist) * MC
# # #     collided_packets = 0
# # #     for _ in range(MC):
# # #         d_e = apply_error(dist)
# # #         arrival = t + d_e / v
# # #         arrival_sorted = arrival[order]
# # #         diffs = np.diff(arrival_sorted)
# # #         collision_indices = np.where(diffs < Tf)[0]
# # #         collided_packets += len(collision_indices)
# # #     return collided_packets / total_packets

# # # # -----------------------------
# # # # 3. 仿真计算
# # # # -----------------------------
# # # print("Starting simulation (this may take a while)...")
# # # results = {
# # #     "guard": {eta: [] for eta in eta_values},
# # #     "coll_def": {eta: [] for eta in eta_values},
# # #     "coll_comp": {eta: [] for eta in eta_values},
# # #     "delay": {eta: [] for eta in eta_values},
# # #     "thru_kbps": {eta: [] for eta in eta_values},
# # # }
# # # for key in results:
# # #     results[key]["Opt"] = []
# # #     results[key]["Poll"] = []

# # # # Loop 1: Scale a
# # # pkt_size_kb_def = Tf_default * sending_rate_kbps
# # # for a in a_values:
# # #     coords, dist = generate_nodes(a, b)
# # #     N = len(dist)

# # #     # NSPP
# # #     for eta in eta_values:
# # #         t, g = heuristic_schedule(dist, Tf_default, v, eta)
# # #         p = collision_probability(dist, t, Tf_default, v, MC=MC_N)
# # #         arr = t + dist/v
# # #         mx = np.max(arr) if np.max(arr) > 1e-9 else 1e-9
# # #         results["guard"][eta].append(g * 1000)
# # #         results["coll_def"][eta].append(p)
# # #         results["delay"][eta].append(np.mean(arr))
# # #         s_val = (N * (1 - p) * pkt_size_kb_def) / mx
# # #         results["thru_kbps"][eta].append(s_val)

# # #     # TDMA
# # #     t_opt, g_opt = fixed_guard_schedule(dist, Tf_default, v)
# # #     p_opt = collision_probability(dist, t_opt, Tf_default, v, MC=MC_N)
# # #     arr_opt = t_opt + dist/v
# # #     mx_opt = np.max(arr_opt) if np.max(arr_opt) > 1e-9 else 1e-9
# # #     results["guard"]["Opt"].append(g_opt * 1000)
# # #     results["coll_def"]["Opt"].append(p_opt)
# # #     results["delay"]["Opt"].append(np.mean(arr_opt))
# # #     results["thru_kbps"]["Opt"].append((N * (1 - p_opt) * pkt_size_kb_def) / mx_opt)

# # #     # Polling
# # #     t_poll, g_poll = polling_schedule(dist, Tf_default, v)
# # #     p_poll = collision_probability(dist, t_poll, Tf_default, v, MC=MC_N)
# # #     arr_poll = t_poll + dist/v
# # #     mx_poll = np.max(arr_poll) if np.max(arr_poll) > 1e-9 else 1e-9
# # #     results["guard"]["Poll"].append(g_poll * 1000)
# # #     results["coll_def"]["Poll"].append(p_poll)
# # #     results["delay"]["Poll"].append(np.mean(arr_poll))
# # #     results["thru_kbps"]["Poll"].append((N * (1 - p_poll) * pkt_size_kb_def) / mx_poll)

# # #     # Tf comparison
# # #     for eta in eta_values:
# # #         t, _ = heuristic_schedule(dist, Tf_compare, v, eta)
# # #         p = collision_probability(dist, t, Tf_compare, v, MC=MC_N)
# # #         results["coll_comp"][eta].append(p)
# # #     t, _ = fixed_guard_schedule(dist, Tf_compare, v)
# # #     p = collision_probability(dist, t, Tf_compare, v, MC=MC_N)
# # #     results["coll_comp"]["Opt"].append(p)
# # #     t, _ = polling_schedule(dist, Tf_compare, v)
# # #     p = collision_probability(dist, t, Tf_compare, v, MC=MC_N)
# # #     results["coll_comp"]["Poll"].append(p)

# # # # Loop 2: Tf variable
# # # a_fixed = 18
# # # Tf_range = np.arange(0.1, 2.51, 0.2)
# # # results_tf = {eta: [] for eta in eta_values}
# # # results_tf["Opt"] = []
# # # results_tf["Poll"] = []
# # # coords_fix, dist_fix = generate_nodes(a_fixed, b)
# # # N_fix = len(dist_fix)

# # # for Tf_curr in Tf_range:
# # #     pkt_size_kb = Tf_curr * sending_rate_kbps
# # #     for eta in eta_values:
# # #         t, _ = heuristic_schedule(dist_fix, Tf_curr, v, eta)
# # #         p = collision_probability(dist_fix, t, Tf_curr, v, MC=MC_N)
# # #         mx = np.max(t + dist_fix/v)
# # #         mx = mx if mx > 1e-9 else 1e-9
# # #         results_tf[eta].append((N_fix * (1 - p) * pkt_size_kb) / mx)

# # #     t, _ = fixed_guard_schedule(dist_fix, Tf_curr, v)
# # #     p = collision_probability(dist_fix, t, Tf_curr, v, MC=MC_N)
# # #     results_tf["Opt"].append((N_fix * (1 - p) * pkt_size_kb) / np.max(t + dist_fix/v))
# # #     t, _ = polling_schedule(dist_fix, Tf_curr, v)
# # #     p = collision_probability(dist_fix, t, Tf_curr, v, MC=MC_N)
# # #     results_tf["Poll"].append((N_fix * (1 - p) * pkt_size_kb) / np.max(t + dist_fix/v))

# # # # -----------------------------
# # # # 4. 数据保存模块
# # # # -----------------------------
# # # print("Saving simulation data to CSV...")

# # # def save_scale_data(filename, data_dict):
# # #     df = pd.DataFrame()
# # #     df['a'] = list(a_values)
# # #     df['N'] = [x**2 for x in a_values]

# # #     # 添加 NSPP 数据 (更新了列名)
# # #     for eta in eta_values:
# # #         df[f'NSPP_{eta}'] = data_dict[eta]

# # #     df['TDMA'] = data_dict['Opt']
# # #     df['Polling'] = data_dict['Poll']

# # #     filepath = os.path.join(save_dir, filename)
# # #     df.to_csv(filepath, index=False)
# # #     print(f"  -> Saved: {filename}")

# # # save_scale_data("Fig1_Guard_Data.csv", results["guard"])
# # # save_scale_data("Fig2_Collision_0.5s_Data.csv", results["coll_def"])
# # # save_scale_data("Fig2_Collision_2.0s_Data.csv", results["coll_comp"])
# # # save_scale_data("Fig3_Delay_Data.csv", results["delay"])
# # # save_scale_data("Fig4_Throughput_Data.csv", results["thru_kbps"])

# # # # 保存 Fig 5 (更新列名)
# # # df_tf = pd.DataFrame()
# # # df_tf['Tf'] = Tf_range
# # # for eta in eta_values:
# # #     df_tf[f'NSPP_{eta}'] = results_tf[eta]
# # # df_tf['TDMA'] = results_tf['Opt']
# # # df_tf['Polling'] = results_tf['Poll']
# # # df_tf.to_csv(os.path.join(save_dir, "Fig5_Throughput_vs_Tf_Data.csv"), index=False)
# # # print(f"  -> Saved: Fig5_Throughput_vs_Tf_Data.csv")

# # # print("All data saved.\n")

# # # # -----------------------------
# # # # 5. 绘图通用函数
# # # # -----------------------------
# # # def set_equidistant_xaxis(ax):
# # #     """统一设置X轴格式"""
# # #     ax.set_xticks(a_values)
# # #     ax.set_xticklabels(N_labels, rotation=45, fontsize=12) # X轴刻度字体
# # #     ax.set_xlabel("Total Number of Nodes $N$", fontsize=16)

# # # # 统一参数
# # # normal_ms = 8
# # # normal_lw = 2.0
# # # fine_ms = 4.5
# # # fine_lw = 1.5
# # # fine_mew = 0.8

# # # # -----------------------------
# # # # 6. 开始绘图
# # # # -----------------------------
# # # print("Generating plots...")

# # # # ==========================================
# # # # Fig 1: Guard Interval
# # # # ==========================================
# # # plt.figure(figsize=(10, 6))

# # # for eta in eta_values:
# # #     s = STYLES[eta]
# # #     plt.plot(a_values, results["guard"][eta], marker=s['m'], ls=s['ls'], c=s['c'],
# # #              lw=normal_lw, markersize=normal_ms,
# # #              label=f"NSPP $\eta={eta}$") # 更新图例

# # # plt.plot(a_values, results["guard"]["Opt"], marker=STYLES['Opt']['m'], ls='-', c=STYLES['Opt']['c'],
# # #          lw=2.5, markersize=normal_ms, label="TDMA", zorder=3)
# # # plt.plot(a_values, results["guard"]["Poll"], marker=STYLES['Poll']['m'], ls=STYLES['Poll']['ls'], c=STYLES['Poll']['c'],
# # #          lw=normal_lw, markersize=normal_ms, label="Polling")

# # # plt.yscale('linear')
# # # set_equidistant_xaxis(plt.gca())
# # # plt.ylabel("Average Receive Interval (ms)", fontsize=16) # 更新标签
# # # plt.legend(loc='best')

# # # # === 插图 ===
# # # ax_ins = inset_axes(plt.gca(), width="30%", height="27%", loc='lower left',
# # #                     bbox_to_anchor=(0.6, 0.25, 1, 1), bbox_transform=plt.gca().transAxes)

# # # zoom_x1, zoom_x2 = 10, 14
# # # zoom_y1, zoom_y2 = 40, 135
# # # target_etas = [0.91, 0.92, 0.93, 0.99]

# # # for eta in eta_values:
# # #     if eta in target_etas:
# # #         s = STYLES[eta]
# # #         ax_ins.plot(a_values, results["guard"][eta], marker=s['m'], ls=s['ls'], c=s['c'],
# # #                     lw=fine_lw, markersize=fine_ms, markeredgewidth=fine_mew)

# # # ax_ins.plot(a_values, results["guard"]["Opt"], marker=STYLES['Opt']['m'], ls='-', c=STYLES['Opt']['c'],
# # #             lw=fine_lw, markersize=fine_ms, markeredgewidth=fine_mew)

# # # set_equidistant_xaxis(ax_ins)
# # # ax_ins.set_xlabel("")
# # # ax_ins.yaxis.set_major_locator(ticker.MultipleLocator(20))
# # # ax_ins.set_xlim(zoom_x1, zoom_x2)
# # # ax_ins.set_ylim(zoom_y1, zoom_y2)
# # # ax_ins.set_facecolor('white')
# # # ax_ins.grid(True, alpha=0.4, linestyle=':')
# # # mark_inset(plt.gca(), ax_ins, loc1=2, loc2=4, fc="none", ec="0.4", linestyle="--")

# # # plt.savefig(f"{save_dir}/Fig1_Guard.png")
# # # plt.close()

# # # # ==========================================
# # # # Fig 2: Collision Probability
# # # # ==========================================
# # # plt.figure(figsize=(10, 6))

# # # for i, eta in enumerate(eta_values):
# # #     s = STYLES[eta]
# # #     plt.plot(a_values, results["coll_def"][eta], marker=s['m'], ls='-', c=s['c'],
# # #              lw=normal_lw, markersize=normal_ms,
# # #              label=f"NSPP $\eta={eta}$ (0.5s)")

# # # for i, eta in enumerate(eta_values):
# # #     s = STYLES[eta]
# # #     plt.plot(a_values, results["coll_comp"][eta], marker=s['m'], ls=':', c=s['c'], alpha=0.7,
# # #              lw=normal_lw, markersize=normal_ms,
# # #              markerfacecolor='none',
# # #              label=f"NSPP $\eta={eta}$ (2.0s)")

# # # plt.plot(a_values, results["coll_def"]["Opt"], marker=STYLES['Opt']['m'], ls='-', c=STYLES['Opt']['c'],
# # #          lw=2.5, markersize=normal_ms, label="TDMA (0.5s)")
# # # plt.plot(a_values, results["coll_def"]["Poll"], marker=STYLES['Poll']['m'], ls='-', c=STYLES['Poll']['c'],
# # #          lw=normal_lw, markersize=normal_ms, label="Polling (0.5s)")

# # # plt.plot(a_values, results["coll_comp"]["Opt"], marker=STYLES['Opt']['m'], ls=':', c='darkred',
# # #          lw=normal_lw, markersize=normal_ms, markerfacecolor='none',
# # #          label="TDMA (2.0s)")

# # # plt.plot(a_values, results["coll_comp"]["Poll"], marker=STYLES['Poll']['m'], ls=':', c='darkgreen',
# # #          lw=normal_lw, markersize=normal_ms, markerfacecolor='none',
# # #          label="Polling (2.0s)")

# # # set_equidistant_xaxis(plt.gca())
# # # plt.ylabel("Collision Probability $P_c$", fontsize=16)
# # # # 为了容纳较长的英文图例，稍微调整字体并分3列展示
# # # plt.legend(loc='upper right', ncol=3, fontsize=11, framealpha=0.95)

# # # # === 插图 ===
# # # ax_ins = inset_axes(plt.gca(), width="35%", height="20%", loc='lower left',
# # #                     bbox_to_anchor=(0.55, 0.12, 1, 1), bbox_transform=plt.gca().transAxes)

# # # zoom_x1, zoom_x2 = 10, 16
# # # zoom_y1, zoom_y2 = -0.00001, 0.00012

# # # target_etas = [0.92, 0.93, 0.99]
# # # for eta in target_etas:
# # #     s = STYLES[eta]
# # #     ax_ins.plot(a_values, results["coll_def"][eta], marker=s['m'], ls='-', c=s['c'],
# # #                 lw=fine_lw, markersize=fine_ms, markeredgewidth=fine_mew)
# # #     ax_ins.plot(a_values, results["coll_comp"][eta], marker=s['m'], ls=':', c=s['c'],
# # #                 lw=fine_lw, markersize=fine_ms, markeredgewidth=fine_mew, markerfacecolor='none')

# # # ax_ins.plot(a_values, results["coll_def"]["Opt"], marker=STYLES['Opt']['m'], ls='-', c=STYLES['Opt']['c'],
# # #             lw=fine_lw, markersize=fine_ms, markeredgewidth=fine_mew)
# # # ax_ins.plot(a_values, results["coll_comp"]["Opt"], marker=STYLES['Opt']['m'], ls=':', c='darkred',
# # #             lw=fine_lw, markersize=fine_ms, markeredgewidth=fine_mew, markerfacecolor='none')

# # # set_equidistant_xaxis(ax_ins)
# # # ax_ins.set_xlabel("")
# # # ax_ins.yaxis.set_major_locator(ticker.MultipleLocator(0.00002))
# # # ax_ins.set_xlim(zoom_x1, zoom_x2)
# # # ax_ins.set_ylim(zoom_y1, zoom_y2)
# # # ax_ins.set_facecolor('white')
# # # ax_ins.grid(True, alpha=0.4, linestyle=':')
# # # ax_ins.ticklabel_format(style='sci', axis='y', scilimits=(0,0))
# # # mark_inset(plt.gca(), ax_ins, loc1=1, loc2=3, fc="none", ec="0.4", linestyle="--")

# # # plt.savefig(f"{save_dir}/Fig2_Collision.png")
# # # plt.close()

# # # # ==========================================
# # # # Fig 3: Average Delay
# # # # ==========================================
# # # plt.figure(figsize=(10, 6))

# # # for eta in eta_values:
# # #     s = STYLES[eta]
# # #     plt.plot(a_values, results["delay"][eta], marker=s['m'], ls=s['ls'], c=s['c'],
# # #              lw=normal_lw, markersize=normal_ms,
# # #              label=f"NSPP $\eta={eta}$")

# # # plt.plot(a_values, results["delay"]["Opt"], marker=STYLES['Opt']['m'], ls=STYLES['Opt']['ls'], c=STYLES['Opt']['c'],
# # #          lw=2.5, markersize=normal_ms, label="TDMA")
# # # plt.plot(a_values, results["delay"]["Poll"], marker=STYLES['Poll']['m'], ls=STYLES['Poll']['ls'], c=STYLES['Poll']['c'],
# # #          lw=normal_lw, markersize=normal_ms, label="Polling")

# # # set_equidistant_xaxis(plt.gca())
# # # plt.ylabel("Average Delay (s)", fontsize=16)
# # # plt.legend(loc='upper left')

# # # # --- 插图 ---
# # # ax_ins = inset_axes(plt.gca(), width="30%", height="25%", loc='lower left',
# # #                     bbox_to_anchor=(0.13, 0.25, 1, 1), bbox_transform=plt.gca().transAxes)

# # # zoom_x1, zoom_x2 = 8, 14
# # # y_slice = []
# # # idx_start = a_values.index(8)
# # # idx_end = a_values.index(14) + 1

# # # for k in eta_values:
# # #     y_slice.extend(results["delay"][k][idx_start:idx_end])
# # # y_slice.extend(results["delay"]["Opt"][idx_start:idx_end])
# # # zoom_y1, zoom_y2 = min(y_slice)*0.95, max(y_slice)*1.05

# # # for eta in eta_values:
# # #     s = STYLES[eta]
# # #     ax_ins.plot(a_values, results["delay"][eta], marker=s['m'], ls=s['ls'], c=s['c'],
# # #                 lw=fine_lw, markersize=fine_ms, markeredgewidth=fine_mew)

# # # ax_ins.plot(a_values, results["delay"]["Opt"], marker=STYLES['Opt']['m'], ls='-', c=STYLES['Opt']['c'],
# # #             lw=fine_lw, markersize=fine_ms, markeredgewidth=fine_mew)

# # # set_equidistant_xaxis(ax_ins)
# # # ax_ins.set_xlabel("")
# # # ax_ins.yaxis.set_major_locator(ticker.MultipleLocator(5))
# # # ax_ins.set_xlim(zoom_x1, zoom_x2)
# # # ax_ins.set_ylim(zoom_y1, zoom_y2)
# # # ax_ins.set_facecolor('white')
# # # ax_ins.grid(True, alpha=0.4, linestyle=':')
# # # mark_inset(plt.gca(), ax_ins, loc1=2, loc2=4, fc="none", ec="0.4", linestyle="--")

# # # plt.savefig(f"{save_dir}/Fig3_Delay.png")
# # # plt.close()


# # # # ==========================================
# # # # Fig 4: Throughput vs Scale
# # # # ==========================================
# # # plt.figure(figsize=(10, 6))

# # # for eta in eta_values:
# # #     s = STYLES[eta]
# # #     plt.plot(a_values, results["thru_kbps"][eta], marker=s['m'], ls=s['ls'], c=s['c'],
# # #              lw=normal_lw, markersize=normal_ms,
# # #              label=f"NSPP $\eta={eta}$")

# # # plt.plot(a_values, results["thru_kbps"]["Opt"], marker=STYLES['Opt']['m'], ls=STYLES['Opt']['ls'], c=STYLES['Opt']['c'],
# # #          lw=2.5, markersize=normal_ms, label="TDMA")
# # # plt.plot(a_values, results["thru_kbps"]["Poll"], marker=STYLES['Poll']['m'], ls=STYLES['Poll']['ls'], c=STYLES['Poll']['c'],
# # #          lw=normal_lw, markersize=normal_ms, label="Polling")

# # # set_equidistant_xaxis(plt.gca())
# # # plt.ylabel("Network Throughput (kbps)", fontsize=16)
# # # plt.legend(loc='best')

# # # # --- 插图 ---
# # # ax_ins = inset_axes(plt.gca(), width="35%", height="20%", loc='lower left',
# # #                     bbox_to_anchor=(0.4, 0.23, 1, 1), bbox_transform=plt.gca().transAxes)

# # # zoom_x1, zoom_x2 = 10, 16
# # # zoom_y1, zoom_y2 = 3.0, 3.8

# # # target_etas_thru = [0.91,0.92,0.93,0.99]
# # # for eta in target_etas_thru:
# # #     s = STYLES[eta]
# # #     ax_ins.plot(a_values, results["thru_kbps"][eta], marker=s['m'], ls=s['ls'], c=s['c'],
# # #                 lw=fine_lw, markersize=fine_ms, markeredgewidth=fine_mew)

# # # ax_ins.plot(a_values, results["thru_kbps"]["Opt"], marker=STYLES['Opt']['m'], ls='-', c=STYLES['Opt']['c'],
# # #             lw=fine_lw, markersize=fine_ms, markeredgewidth=fine_mew)

# # # set_equidistant_xaxis(ax_ins)
# # # ax_ins.set_xlabel("")
# # # ax_ins.yaxis.set_major_locator(ticker.MultipleLocator(0.2))
# # # ax_ins.set_xlim(zoom_x1, zoom_x2)
# # # ax_ins.set_ylim(zoom_y1, zoom_y2)
# # # ax_ins.set_facecolor('white')
# # # ax_ins.grid(True, alpha=0.4, linestyle=':')
# # # mark_inset(plt.gca(), ax_ins, loc1=2, loc2=4, fc="none", ec="0.4", linestyle="--")

# # # plt.savefig(f"{save_dir}/Fig4_Thru_Scale.png")
# # # plt.close()


# # # # ==========================================
# # # # Fig 5: Throughput vs Tf
# # # # ==========================================
# # # plt.figure(figsize=(10, 6))

# # # for eta in eta_values:
# # #     s = STYLES[eta]
# # #     plt.plot(Tf_range, results_tf[eta], marker=s['m'], ls=s['ls'], c=s['c'],
# # #              lw=normal_lw, markersize=normal_ms,
# # #              label=f"NSPP $\eta={eta}$")

# # # plt.plot(Tf_range, results_tf["Opt"], marker=STYLES['Opt']['m'], ls=STYLES['Opt']['ls'], c=STYLES['Opt']['c'],
# # #          lw=2.5, markersize=normal_ms, label="TDMA")
# # # plt.plot(Tf_range, results_tf["Poll"], marker=STYLES['Poll']['m'], ls=STYLES['Poll']['ls'], c=STYLES['Poll']['c'],
# # #          lw=normal_lw, markersize=normal_ms, label="Polling")

# # # plt.axhline(y=sending_rate_kbps, color='gray', ls='--', alpha=0.5, lw=1.5, label="Max Theory Rate")

# # # plt.xlabel("Packet Duration $T_f$ (s)", fontsize=16)
# # # plt.ylabel("Network Throughput (kbps)", fontsize=16)
# # # plt.legend(loc='lower right')

# # # # --- 插图 ---
# # # ax_ins = inset_axes(plt.gca(), width="30%", height="25%", loc='lower left',
# # #                     bbox_to_anchor=(0.25, 0.5, 1, 1), bbox_transform=plt.gca().transAxes)

# # # zoom_x1, zoom_x2 = 0.5, 1.2
# # # zoom_y1, zoom_y2 = 3.0, 3.9

# # # for eta in [0.91,0.92,0.93,0.99]:
# # #     s = STYLES[eta]
# # #     ax_ins.plot(Tf_range, results_tf[eta], marker=s['m'], ls=s['ls'], c=s['c'],
# # #                 lw=fine_lw, markersize=fine_ms, markeredgewidth=fine_mew)

# # # ax_ins.plot(Tf_range, results_tf["Opt"], marker=STYLES['Opt']['m'], ls='-', c=STYLES['Opt']['c'],
# # #             lw=fine_lw, markersize=fine_ms, markeredgewidth=fine_mew)

# # # ax_ins.set_xlabel("")
# # # ax_ins.yaxis.set_major_locator(ticker.MultipleLocator(0.2))
# # # ax_ins.set_xlim(zoom_x1, zoom_x2)
# # # ax_ins.set_ylim(zoom_y1, zoom_y2)
# # # ax_ins.set_facecolor('white')
# # # ax_ins.grid(True, alpha=0.4, linestyle=':')
# # # mark_inset(plt.gca(), ax_ins, loc1=2, loc2=4, fc="none", ec="0.4", linestyle="--")

# # # plt.savefig(f"{save_dir}/Fig5_Thru_Tf.png")
# # # plt.close()

# # # print(f"\nOptimization complete! Saved to: {save_dir}")
# # #!/usr/bin/env python3
# # # -*- coding: utf-8 -*-

# # """
# # 最终完整版仿真代码 (全点显示 + CSV导出 + LaTeX无损矢量图优化版)
# # ---------------------------
# # 特点：
# # 1. 显示每一个数据点 (无 markevery 跳过)。
# # 2. 保持统一的配色和样式。
# # 3. 包含精细调节的局部放大插图 (Inset)。
# # 4. 自动将仿真数据保存为 CSV 文件。
# # 5. 全英文标签，无标题，放大整体字体，图例更新为 NSPP。
# # 6. [关键] 导出为嵌入了 TrueType 字体的 PDF，完美兼容 LaTeX 编译。
# # """

# # import os
# # import numpy as np
# # import pandas as pd
# # import matplotlib
# # import matplotlib.ticker as ticker
# # import matplotlib.pyplot as plt
# # from scipy.stats import norm
# # from mpl_toolkits.axes_grid1.inset_locator import inset_axes, mark_inset

# # # -----------------------------
# # # 1. 全局设置
# # # -----------------------------
# # save_dir = "results_final_full_points"
# # os.makedirs(save_dir, exist_ok=True)

# # # === 字体与绘图风格设置 (LaTeX PDF 优化) ===
# # plt.rcParams.update({
# #     'font.family': 'serif',
# #     'font.serif': ['Times New Roman', 'serif'],
# #     'axes.unicode_minus': False,
# #     'font.size': 14,
# #     'axes.labelsize': 16,
# #     'xtick.labelsize': 14,
# #     'ytick.labelsize': 14,
# #     'legend.fontsize': 12,
# #     'axes.linewidth': 1.2,
# #     'axes.grid': True,
# #     'grid.alpha': 0.3,
# #     'grid.linestyle': '--',
# #     'xtick.direction': 'in',
# #     'ytick.direction': 'in',
# #     'legend.frameon': True,
# #     'legend.framealpha': 0.9,
# #     'legend.edgecolor': 'gray',
# #     'savefig.dpi': 300,
# #     'savefig.bbox': 'tight',

# #     # === 关键：为 LaTeX 和学术出版优化的矢量图设置 ===
# #     'pdf.fonttype': 42,  # 确保字体以 TrueType 格式嵌入，避免 LaTeX 报错
# #     'ps.fonttype': 42
# # })

# # # 仿真参数
# # np.random.seed(42)
# # v = 1500
# # Tf_default = 0.5
# # Tf_compare = 2.0
# # error_ratio = 0.05
# # MC_N = 200
# # b = 100
# # sending_rate_kbps = 4.0

# # # 变量范围
# # a_values = range(2, 20)
# # N_labels = [str(x**2) for x in a_values]
# # eta_values = [0.91, 0.92, 0.93, 0.99]

# # # 统一配色字典
# # STYLES = {
# #     0.91:  {'c': '#5DADE2', 'm': 'v', 'ls': '-'},
# #     0.92:  {'c': '#2874A6', 'm': 's', 'ls': '--'},
# #     0.93:  {'c': '#154360', 'm': 'p', 'ls': '-.'},
# #     0.99:  {'c': '#2ca02c', 'm': '^', 'ls': ':'},
# #     'Opt': {'c': '#d62728', 'm': 'd', 'ls': '-'},
# #     'Poll':{'c': '#7f7f7f', 'm': 'h', 'ls': '--'}
# # }

# # # -----------------------------
# # # 2. 调度算法
# # # -----------------------------
# # def generate_nodes(a, d):
# #     coords = []
# #     for i in range(a):
# #         for j in range(a):
# #             x = i * d + np.random.rand() * d
# #             y = j * d + np.random.rand() * d
# #             coords.append([x, y])
# #     coords = np.array(coords)
# #     receiver = coords[0]
# #     dist = np.linalg.norm(coords - receiver, axis=1)
# #     return coords, dist

# # def apply_error(dist):
# #     delta = dist * np.random.uniform(-error_ratio, error_ratio, size=len(dist))
# #     return dist + delta

# # def heuristic_schedule(dist, Tf, v, eta):
# #     order = np.argsort(dist)
# #     t = np.zeros(len(dist))
# #     Phi_inv = norm.ppf(eta)
# #     sigma_d = error_ratio * dist
# #     guards = []
# #     for k in range(1, len(dist)):
# #         i, j = order[k-1], order[k]
# #         guard = Phi_inv * np.sqrt(sigma_d[i]**2 + sigma_d[j]**2) / v
# #         guards.append(guard)
# #         t[j] = t[i] + dist[i]/v + Tf + guard - dist[j]/v
# #     avg_guard = np.mean(guards) if guards else 0.0
# #     return t, avg_guard

# # def fixed_guard_schedule(dist, Tf, v):
# #     dist = np.asarray(dist, dtype=float)
# #     if len(dist) <= 1: return np.array([0.0]*len(dist)), 0.0
# #     max_delay = np.max(dist) / v
# #     slot_duration = Tf + (0.1) * max_delay
# #     order = np.argsort(dist)
# #     t = np.full(len(dist), np.inf)
# #     slot_ends = []
# #     for idx in order:
# #         send_time_cand = 0.0
# #         while True:
# #             arrival_start = send_time_cand + dist[idx] / v
# #             arrival_end = arrival_start + slot_duration
# #             conflict = False
# #             for prev_slot_end in slot_ends:
# #                 if arrival_start < prev_slot_end:
# #                     conflict = True; break
# #             if not conflict:
# #                 t[idx] = send_time_cand
# #                 slot_ends.append(arrival_end)
# #                 break
# #             else:
# #                 send_time_cand += slot_duration
# #     actual_arrivals = t + dist / v
# #     sorted_arrivals = np.sort(actual_arrivals)
# #     if len(sorted_arrivals) > 1:
# #         real_gaps = sorted_arrivals[1:] - (sorted_arrivals[:-1] + Tf)
# #         avg_real_guard = np.mean(real_gaps)
# #     else:
# #         avg_real_guard = 0.0
# #     return t, avg_real_guard

# # def polling_schedule(dist, Tf, v):
# #     order = np.argsort(dist)
# #     t = np.zeros(len(dist))
# #     gaps = []
# #     for k in range(1, len(dist)):
# #         i, j = order[k-1], order[k]
# #         t[j] = t[i] + Tf + (dist[i] + dist[j]) / v
# #         arr_i = t[i] + dist[i]/v
# #         arr_j = t[j] + dist[j]/v
# #         gaps.append(arr_j - arr_i - Tf)
# #     avg_guard = np.mean(gaps) if gaps else 0.0
# #     return t, avg_guard

# # def collision_probability(dist, t, Tf, v, MC=200):
# #     order = np.argsort(dist)
# #     total_packets = len(dist) * MC
# #     collided_packets = 0
# #     for _ in range(MC):
# #         d_e = apply_error(dist)
# #         arrival = t + d_e / v
# #         arrival_sorted = arrival[order]
# #         diffs = np.diff(arrival_sorted)
# #         collision_indices = np.where(diffs < Tf)[0]
# #         collided_packets += len(collision_indices)
# #     return collided_packets / total_packets

# # # -----------------------------
# # # 3. 仿真计算
# # # -----------------------------
# # print("Starting simulation (this may take a while)...")
# # results = {
# #     "guard": {eta: [] for eta in eta_values},
# #     "coll_def": {eta: [] for eta in eta_values},
# #     "coll_comp": {eta: [] for eta in eta_values},
# #     "delay": {eta: [] for eta in eta_values},
# #     "thru_kbps": {eta: [] for eta in eta_values},
# # }
# # for key in results:
# #     results[key]["Opt"] = []
# #     results[key]["Poll"] = []

# # # Loop 1: Scale a
# # pkt_size_kb_def = Tf_default * sending_rate_kbps
# # for a in a_values:
# #     coords, dist = generate_nodes(a, b)
# #     N = len(dist)

# #     # NSPP
# #     for eta in eta_values:
# #         t, g = heuristic_schedule(dist, Tf_default, v, eta)
# #         p = collision_probability(dist, t, Tf_default, v, MC=MC_N)
# #         arr = t + dist/v
# #         mx = np.max(arr) if np.max(arr) > 1e-9 else 1e-9
# #         results["guard"][eta].append(g * 1000)
# #         results["coll_def"][eta].append(p)
# #         results["delay"][eta].append(np.mean(arr))
# #         s_val = (N * (1 - p) * pkt_size_kb_def) / mx
# #         results["thru_kbps"][eta].append(s_val)

# #     # TDMA
# #     t_opt, g_opt = fixed_guard_schedule(dist, Tf_default, v)
# #     p_opt = collision_probability(dist, t_opt, Tf_default, v, MC=MC_N)
# #     arr_opt = t_opt + dist/v
# #     mx_opt = np.max(arr_opt) if np.max(arr_opt) > 1e-9 else 1e-9
# #     results["guard"]["Opt"].append(g_opt * 1000)
# #     results["coll_def"]["Opt"].append(p_opt)
# #     results["delay"]["Opt"].append(np.mean(arr_opt))
# #     results["thru_kbps"]["Opt"].append((N * (1 - p_opt) * pkt_size_kb_def) / mx_opt)

# #     # Polling
# #     t_poll, g_poll = polling_schedule(dist, Tf_default, v)
# #     p_poll = collision_probability(dist, t_poll, Tf_default, v, MC=MC_N)
# #     arr_poll = t_poll + dist/v
# #     mx_poll = np.max(arr_poll) if np.max(arr_poll) > 1e-9 else 1e-9
# #     results["guard"]["Poll"].append(g_poll * 1000)
# #     results["coll_def"]["Poll"].append(p_poll)
# #     results["delay"]["Poll"].append(np.mean(arr_poll))
# #     results["thru_kbps"]["Poll"].append((N * (1 - p_poll) * pkt_size_kb_def) / mx_poll)

# #     # Tf comparison
# #     for eta in eta_values:
# #         t, _ = heuristic_schedule(dist, Tf_compare, v, eta)
# #         p = collision_probability(dist, t, Tf_compare, v, MC=MC_N)
# #         results["coll_comp"][eta].append(p)
# #     t, _ = fixed_guard_schedule(dist, Tf_compare, v)
# #     p = collision_probability(dist, t, Tf_compare, v, MC=MC_N)
# #     results["coll_comp"]["Opt"].append(p)
# #     t, _ = polling_schedule(dist, Tf_compare, v)
# #     p = collision_probability(dist, t, Tf_compare, v, MC=MC_N)
# #     results["coll_comp"]["Poll"].append(p)

# # # Loop 2: Tf variable
# # a_fixed = 18
# # Tf_range = np.arange(0.1, 2.51, 0.2)
# # results_tf = {eta: [] for eta in eta_values}
# # results_tf["Opt"] = []
# # results_tf["Poll"] = []
# # coords_fix, dist_fix = generate_nodes(a_fixed, b)
# # N_fix = len(dist_fix)

# # for Tf_curr in Tf_range:
# #     pkt_size_kb = Tf_curr * sending_rate_kbps
# #     for eta in eta_values:
# #         t, _ = heuristic_schedule(dist_fix, Tf_curr, v, eta)
# #         p = collision_probability(dist_fix, t, Tf_curr, v, MC=MC_N)
# #         mx = np.max(t + dist_fix/v)
# #         mx = mx if mx > 1e-9 else 1e-9
# #         results_tf[eta].append((N_fix * (1 - p) * pkt_size_kb) / mx)

# #     t, _ = fixed_guard_schedule(dist_fix, Tf_curr, v)
# #     p = collision_probability(dist_fix, t, Tf_curr, v, MC=MC_N)
# #     results_tf["Opt"].append((N_fix * (1 - p) * pkt_size_kb) / np.max(t + dist_fix/v))
# #     t, _ = polling_schedule(dist_fix, Tf_curr, v)
# #     p = collision_probability(dist_fix, t, Tf_curr, v, MC=MC_N)
# #     results_tf["Poll"].append((N_fix * (1 - p) * pkt_size_kb) / np.max(t + dist_fix/v))

# # # -----------------------------
# # # 4. 数据保存模块
# # # -----------------------------
# # print("Saving simulation data to CSV...")

# # def save_scale_data(filename, data_dict):
# #     df = pd.DataFrame()
# #     df['a'] = list(a_values)
# #     df['N'] = [x**2 for x in a_values]

# #     for eta in eta_values:
# #         df[f'NSPP_{eta}'] = data_dict[eta]

# #     df['TDMA'] = data_dict['Opt']
# #     df['Polling'] = data_dict['Poll']

# #     filepath = os.path.join(save_dir, filename)
# #     df.to_csv(filepath, index=False)
# #     print(f"  -> Saved: {filename}")

# # save_scale_data("Fig1_Guard_Data.csv", results["guard"])
# # save_scale_data("Fig2_Collision_0.5s_Data.csv", results["coll_def"])
# # save_scale_data("Fig2_Collision_2.0s_Data.csv", results["coll_comp"])
# # save_scale_data("Fig3_Delay_Data.csv", results["delay"])
# # save_scale_data("Fig4_Throughput_Data.csv", results["thru_kbps"])

# # df_tf = pd.DataFrame()
# # df_tf['Tf'] = Tf_range
# # for eta in eta_values:
# #     df_tf[f'NSPP_{eta}'] = results_tf[eta]
# # df_tf['TDMA'] = results_tf['Opt']
# # df_tf['Polling'] = results_tf['Poll']
# # df_tf.to_csv(os.path.join(save_dir, "Fig5_Throughput_vs_Tf_Data.csv"), index=False)
# # print(f"  -> Saved: Fig5_Throughput_vs_Tf_Data.csv")

# # print("All data saved.\n")

# # # -----------------------------
# # # 5. 绘图通用函数
# # # -----------------------------
# # def set_equidistant_xaxis(ax):
# #     """统一设置X轴格式"""
# #     ax.set_xticks(a_values)
# #     ax.set_xticklabels(N_labels, rotation=45, fontsize=12)
# #     ax.set_xlabel("Total Number of Nodes $N$", fontsize=23)

# # # 统一参数
# # normal_ms = 8
# # normal_lw = 2.0
# # fine_ms = 4.5
# # fine_lw = 1.5
# # fine_mew = 0.8

# # # -----------------------------
# # # 6. 开始绘图 (输出为 PDF)
# # # -----------------------------
# # print("Generating PDF plots for LaTeX...")

# # # ==========================================
# # # Fig 1: Guard Interval
# # # ==========================================
# # plt.figure(figsize=(10, 6))

# # for eta in eta_values:
# #     s = STYLES[eta]
# #     plt.plot(a_values, results["guard"][eta], marker=s['m'], ls=s['ls'], c=s['c'],
# #              lw=normal_lw, markersize=normal_ms,
# #              label=f"NSPP $\eta={eta}$")

# # plt.plot(a_values, results["guard"]["Opt"], marker=STYLES['Opt']['m'], ls='-', c=STYLES['Opt']['c'],
# #          lw=2.5, markersize=normal_ms, label="TDMA", zorder=3)
# # plt.plot(a_values, results["guard"]["Poll"], marker=STYLES['Poll']['m'], ls=STYLES['Poll']['ls'], c=STYLES['Poll']['c'],
# #          lw=normal_lw, markersize=normal_ms, label="Polling")

# # plt.yscale('linear')
# # set_equidistant_xaxis(plt.gca())
# # plt.ylabel("Average Receive Interval (ms)", fontsize=23)
# # plt.legend(loc='best')

# # # === 插图 ===
# # ax_ins = inset_axes(plt.gca(), width="30%", height="27%", loc='lower left',
# #                     bbox_to_anchor=(0.6, 0.25, 1, 1), bbox_transform=plt.gca().transAxes)

# # zoom_x1, zoom_x2 = 10, 14
# # zoom_y1, zoom_y2 = 40, 135
# # target_etas = [0.91, 0.92, 0.93, 0.99]

# # for eta in eta_values:
# #     if eta in target_etas:
# #         s = STYLES[eta]
# #         ax_ins.plot(a_values, results["guard"][eta], marker=s['m'], ls=s['ls'], c=s['c'],
# #                     lw=fine_lw, markersize=fine_ms, markeredgewidth=fine_mew)

# # ax_ins.plot(a_values, results["guard"]["Opt"], marker=STYLES['Opt']['m'], ls='-', c=STYLES['Opt']['c'],
# #             lw=fine_lw, markersize=fine_ms, markeredgewidth=fine_mew)

# # set_equidistant_xaxis(ax_ins)
# # ax_ins.set_xlabel("")
# # ax_ins.yaxis.set_major_locator(ticker.MultipleLocator(20))
# # ax_ins.set_xlim(zoom_x1, zoom_x2)
# # ax_ins.set_ylim(zoom_y1, zoom_y2)
# # ax_ins.set_facecolor('white')
# # ax_ins.grid(True, alpha=0.4, linestyle=':')
# # mark_inset(plt.gca(), ax_ins, loc1=2, loc2=4, fc="none", ec="0.4", linestyle="--")

# # plt.savefig(f"{save_dir}/Fig1_Guard.pdf", format='pdf')
# # plt.close()

# # # ==========================================
# # # Fig 2: Collision Probability
# # # ==========================================
# # plt.figure(figsize=(10, 6))

# # for i, eta in enumerate(eta_values):
# #     s = STYLES[eta]
# #     plt.plot(a_values, results["coll_def"][eta], marker=s['m'], ls='-', c=s['c'],
# #              lw=normal_lw, markersize=normal_ms,
# #              label=f"NSPP $\eta={eta}$ (0.5s)")

# # for i, eta in enumerate(eta_values):
# #     s = STYLES[eta]
# #     plt.plot(a_values, results["coll_comp"][eta], marker=s['m'], ls=':', c=s['c'], alpha=0.7,
# #              lw=normal_lw, markersize=normal_ms,
# #              markerfacecolor='none',
# #              label=f"NSPP $\eta={eta}$ (2.0s)")

# # plt.plot(a_values, results["coll_def"]["Opt"], marker=STYLES['Opt']['m'], ls='-', c=STYLES['Opt']['c'],
# #          lw=2.5, markersize=normal_ms, label="TDMA (0.5s)")
# # plt.plot(a_values, results["coll_def"]["Poll"], marker=STYLES['Poll']['m'], ls='-', c=STYLES['Poll']['c'],
# #          lw=normal_lw, markersize=normal_ms, label="Polling (0.5s)")

# # plt.plot(a_values, results["coll_comp"]["Opt"], marker=STYLES['Opt']['m'], ls=':', c='darkred',
# #          lw=normal_lw, markersize=normal_ms, markerfacecolor='none',
# #          label="TDMA (2.0s)")

# # plt.plot(a_values, results["coll_comp"]["Poll"], marker=STYLES['Poll']['m'], ls=':', c='darkgreen',
# #          lw=normal_lw, markersize=normal_ms, markerfacecolor='none',
# #          label="Polling (2.0s)")

# # set_equidistant_xaxis(plt.gca())
# # plt.ylabel("Collision Probability $P_c$", fontsize=23)
# # plt.legend(loc='upper right', ncol=3, fontsize=11, framealpha=0.95)

# # # === 插图 ===
# # ax_ins = inset_axes(plt.gca(), width="35%", height="20%", loc='lower left',
# #                     bbox_to_anchor=(0.55, 0.12, 1, 1), bbox_transform=plt.gca().transAxes)

# # zoom_x1, zoom_x2 = 10, 16
# # zoom_y1, zoom_y2 = -0.00001, 0.00012

# # target_etas = [0.92, 0.93, 0.99]
# # for eta in target_etas:
# #     s = STYLES[eta]
# #     ax_ins.plot(a_values, results["coll_def"][eta], marker=s['m'], ls='-', c=s['c'],
# #                 lw=fine_lw, markersize=fine_ms, markeredgewidth=fine_mew)
# #     ax_ins.plot(a_values, results["coll_comp"][eta], marker=s['m'], ls=':', c=s['c'],
# #                 lw=fine_lw, markersize=fine_ms, markeredgewidth=fine_mew, markerfacecolor='none')

# # ax_ins.plot(a_values, results["coll_def"]["Opt"], marker=STYLES['Opt']['m'], ls='-', c=STYLES['Opt']['c'],
# #             lw=fine_lw, markersize=fine_ms, markeredgewidth=fine_mew)
# # ax_ins.plot(a_values, results["coll_comp"]["Opt"], marker=STYLES['Opt']['m'], ls=':', c='darkred',
# #             lw=fine_lw, markersize=fine_ms, markeredgewidth=fine_mew, markerfacecolor='none')

# # set_equidistant_xaxis(ax_ins)
# # ax_ins.set_xlabel("")
# # ax_ins.yaxis.set_major_locator(ticker.MultipleLocator(0.00002))
# # ax_ins.set_xlim(zoom_x1, zoom_x2)
# # ax_ins.set_ylim(zoom_y1, zoom_y2)
# # ax_ins.set_facecolor('white')
# # ax_ins.grid(True, alpha=0.4, linestyle=':')
# # ax_ins.ticklabel_format(style='sci', axis='y', scilimits=(0,0))
# # mark_inset(plt.gca(), ax_ins, loc1=1, loc2=3, fc="none", ec="0.4", linestyle="--")

# # plt.savefig(f"{save_dir}/Fig2_Collision.pdf", format='pdf')
# # plt.close()

# # # ==========================================
# # # Fig 3: Average Delay
# # # ==========================================
# # plt.figure(figsize=(10, 6))

# # for eta in eta_values:
# #     s = STYLES[eta]
# #     plt.plot(a_values, results["delay"][eta], marker=s['m'], ls=s['ls'], c=s['c'],
# #              lw=normal_lw, markersize=normal_ms,
# #              label=f"NSPP $\eta={eta}$")

# # plt.plot(a_values, results["delay"]["Opt"], marker=STYLES['Opt']['m'], ls=STYLES['Opt']['ls'], c=STYLES['Opt']['c'],
# #          lw=2.5, markersize=normal_ms, label="TDMA")
# # plt.plot(a_values, results["delay"]["Poll"], marker=STYLES['Poll']['m'], ls=STYLES['Poll']['ls'], c=STYLES['Poll']['c'],
# #          lw=normal_lw, markersize=normal_ms, label="Polling")

# # set_equidistant_xaxis(plt.gca())
# # plt.ylabel("Average Delay (s)", fontsize=23)
# # plt.legend(loc='upper left')

# # # --- 插图 ---
# # ax_ins = inset_axes(plt.gca(), width="30%", height="25%", loc='lower left',
# #                     bbox_to_anchor=(0.13, 0.25, 1, 1), bbox_transform=plt.gca().transAxes)

# # zoom_x1, zoom_x2 = 8, 14
# # y_slice = []
# # idx_start = a_values.index(8)
# # idx_end = a_values.index(14) + 1

# # for k in eta_values:
# #     y_slice.extend(results["delay"][k][idx_start:idx_end])
# # y_slice.extend(results["delay"]["Opt"][idx_start:idx_end])
# # zoom_y1, zoom_y2 = min(y_slice)*0.95, max(y_slice)*1.05

# # for eta in eta_values:
# #     s = STYLES[eta]
# #     ax_ins.plot(a_values, results["delay"][eta], marker=s['m'], ls=s['ls'], c=s['c'],
# #                 lw=fine_lw, markersize=fine_ms, markeredgewidth=fine_mew)

# # ax_ins.plot(a_values, results["delay"]["Opt"], marker=STYLES['Opt']['m'], ls='-', c=STYLES['Opt']['c'],
# #             lw=fine_lw, markersize=fine_ms, markeredgewidth=fine_mew)

# # set_equidistant_xaxis(ax_ins)
# # ax_ins.set_xlabel("")
# # ax_ins.yaxis.set_major_locator(ticker.MultipleLocator(5))
# # ax_ins.set_xlim(zoom_x1, zoom_x2)
# # ax_ins.set_ylim(zoom_y1, zoom_y2)
# # ax_ins.set_facecolor('white')
# # ax_ins.grid(True, alpha=0.4, linestyle=':')
# # mark_inset(plt.gca(), ax_ins, loc1=2, loc2=4, fc="none", ec="0.4", linestyle="--")

# # plt.savefig(f"{save_dir}/Fig3_Delay.pdf", format='pdf')
# # plt.close()


# # # ==========================================
# # # Fig 4: Throughput vs Scale
# # # ==========================================
# # plt.figure(figsize=(10, 6))

# # for eta in eta_values:
# #     s = STYLES[eta]
# #     plt.plot(a_values, results["thru_kbps"][eta], marker=s['m'], ls=s['ls'], c=s['c'],
# #              lw=normal_lw, markersize=normal_ms,
# #              label=f"NSPP $\eta={eta}$")

# # plt.plot(a_values, results["thru_kbps"]["Opt"], marker=STYLES['Opt']['m'], ls=STYLES['Opt']['ls'], c=STYLES['Opt']['c'],
# #          lw=2.5, markersize=normal_ms, label="TDMA")
# # plt.plot(a_values, results["thru_kbps"]["Poll"], marker=STYLES['Poll']['m'], ls=STYLES['Poll']['ls'], c=STYLES['Poll']['c'],
# #          lw=normal_lw, markersize=normal_ms, label="Polling")

# # set_equidistant_xaxis(plt.gca())
# # plt.ylabel("Network Throughput (kbps)", fontsize=23)
# # plt.legend(loc='best')

# # # --- 插图 ---
# # ax_ins = inset_axes(plt.gca(), width="35%", height="20%", loc='lower left',
# #                     bbox_to_anchor=(0.4, 0.23, 1, 1), bbox_transform=plt.gca().transAxes)

# # zoom_x1, zoom_x2 = 10, 16
# # zoom_y1, zoom_y2 = 3.0, 3.8

# # target_etas_thru = [0.91,0.92,0.93,0.99]
# # for eta in target_etas_thru:
# #     s = STYLES[eta]
# #     ax_ins.plot(a_values, results["thru_kbps"][eta], marker=s['m'], ls=s['ls'], c=s['c'],
# #                 lw=fine_lw, markersize=fine_ms, markeredgewidth=fine_mew)

# # ax_ins.plot(a_values, results["thru_kbps"]["Opt"], marker=STYLES['Opt']['m'], ls='-', c=STYLES['Opt']['c'],
# #             lw=fine_lw, markersize=fine_ms, markeredgewidth=fine_mew)

# # set_equidistant_xaxis(ax_ins)
# # ax_ins.set_xlabel("")
# # ax_ins.yaxis.set_major_locator(ticker.MultipleLocator(0.2))
# # ax_ins.set_xlim(zoom_x1, zoom_x2)
# # ax_ins.set_ylim(zoom_y1, zoom_y2)
# # ax_ins.set_facecolor('white')
# # ax_ins.grid(True, alpha=0.4, linestyle=':')
# # mark_inset(plt.gca(), ax_ins, loc1=2, loc2=4, fc="none", ec="0.4", linestyle="--")

# # plt.savefig(f"{save_dir}/Fig4_Thru_Scale.pdf", format='pdf')
# # plt.close()


# # # ==========================================
# # # Fig 5: Throughput vs Tf
# # # ==========================================
# # plt.figure(figsize=(10, 6))

# # for eta in eta_values:
# #     s = STYLES[eta]
# #     plt.plot(Tf_range, results_tf[eta], marker=s['m'], ls=s['ls'], c=s['c'],
# #              lw=normal_lw, markersize=normal_ms,
# #              label=f"NSPP $\eta={eta}$")

# # plt.plot(Tf_range, results_tf["Opt"], marker=STYLES['Opt']['m'], ls=STYLES['Opt']['ls'], c=STYLES['Opt']['c'],
# #          lw=2.5, markersize=normal_ms, label="TDMA")
# # plt.plot(Tf_range, results_tf["Poll"], marker=STYLES['Poll']['m'], ls=STYLES['Poll']['ls'], c=STYLES['Poll']['c'],
# #          lw=normal_lw, markersize=normal_ms, label="Polling")

# # plt.axhline(y=sending_rate_kbps, color='gray', ls='--', alpha=0.5, lw=1.5, label="Max Theory Rate")

# # plt.xlabel("Packet Duration $t_f$ (s)", fontsize=23)
# # plt.ylabel("Network Throughput (kbps)", fontsize=23)
# # plt.legend(loc='lower right')

# # # --- 插图 ---
# # ax_ins = inset_axes(plt.gca(), width="30%", height="25%", loc='lower left',
# #                     bbox_to_anchor=(0.25, 0.5, 1, 1), bbox_transform=plt.gca().transAxes)

# # zoom_x1, zoom_x2 = 0.5, 1.2
# # zoom_y1, zoom_y2 = 3.0, 3.9

# # for eta in [0.91,0.92,0.93,0.99]:
# #     s = STYLES[eta]
# #     ax_ins.plot(Tf_range, results_tf[eta], marker=s['m'], ls=s['ls'], c=s['c'],
# #                 lw=fine_lw, markersize=fine_ms, markeredgewidth=fine_mew)

# # ax_ins.plot(Tf_range, results_tf["Opt"], marker=STYLES['Opt']['m'], ls='-', c=STYLES['Opt']['c'],
# #             lw=fine_lw, markersize=fine_ms, markeredgewidth=fine_mew)

# # ax_ins.set_xlabel("")
# # ax_ins.yaxis.set_major_locator(ticker.MultipleLocator(0.2))
# # ax_ins.set_xlim(zoom_x1, zoom_x2)
# # ax_ins.set_ylim(zoom_y1, zoom_y2)
# # ax_ins.set_facecolor('white')
# # ax_ins.grid(True, alpha=0.4, linestyle=':')
# # mark_inset(plt.gca(), ax_ins, loc1=2, loc2=4, fc="none", ec="0.4", linestyle="--")

# # plt.savefig(f"{save_dir}/Fig5_Thru_Tf.pdf", format='pdf')
# # plt.close()

# # print(f"\nOptimization complete! Saved to: {save_dir}")
# import os
# import numpy as np
# import pandas as pd
# import matplotlib
# import matplotlib.ticker as ticker
# import matplotlib.pyplot as plt
# from scipy.stats import norm
# from mpl_toolkits.axes_grid1.inset_locator import inset_axes, mark_inset

# # -----------------------------
# # 1. 全局设置
# # -----------------------------
# save_dir = "results_final_full_points_svg"
# os.makedirs(save_dir, exist_ok=True)

# # === 字体与绘图风格设置 (中英文混排优化) ===
# # === 字体与绘图风格设置 (中英文混排优化) ===
# # === 字体与绘图风格设置 (终极防丢失版) ===
# plt.rcParams.update({
#     'font.family': 'serif',
#     # 优先全局使用宋体，确保中文绝对显示。加入 macOS 的 Songti SC。
#     'font.serif': ['SimSun', 'Songti SC', 'STSong', 'Times New Roman'],
#     'mathtext.fontset': 'stix',  # 让 $...$ 内的公式和英文显示为 Times New Roman
#     'axes.unicode_minus': False,
#     'font.size': 14,
#     'axes.labelsize': 16,
#     'xtick.labelsize': 14,
#     'ytick.labelsize': 14,
#     'legend.fontsize': 12,
#     'axes.linewidth': 1.2,
#     'axes.grid': True,
#     'grid.alpha': 0.3,
#     'grid.linestyle': '--',
#     'xtick.direction': 'in',
#     'ytick.direction': 'in',
#     'legend.frameon': True,
#     'legend.framealpha': 0.9,
#     'legend.edgecolor': 'gray',
#     'savefig.dpi': 300,
#     'savefig.bbox': 'tight',
#     'svg.fonttype': 'path'  # 保持为 path，转为矢量形状
# })

# # 仿真参数
# np.random.seed(42)
# v = 1500
# Tf_default = 0.5
# Tf_compare = 2.0
# error_ratio = 0.05
# MC_N = 200
# b = 100
# sending_rate_kbps = 4.0

# # 变量范围
# a_values = range(2, 20)
# N_labels = [str(x**2) for x in a_values]
# eta_values = [0.91, 0.92, 0.93, 0.99]

# # 统一配色字典
# STYLES = {
#     0.91:  {'c': '#5DADE2', 'm': 'v', 'ls': '-'},
#     0.92:  {'c': '#2874A6', 'm': 's', 'ls': '--'},
#     0.93:  {'c': '#154360', 'm': 'p', 'ls': '-.'},
#     0.99:  {'c': '#2ca02c', 'm': '^', 'ls': ':'},
#     'Opt': {'c': '#d62728', 'm': 'd', 'ls': '-'},
#     'Poll':{'c': '#7f7f7f', 'm': 'h', 'ls': '--'}
# }

# # -----------------------------
# # 2. 调度算法
# # -----------------------------
# def generate_nodes(a, d):
#     coords = []
#     for i in range(a):
#         for j in range(a):
#             x = i * d + np.random.rand() * d
#             y = j * d + np.random.rand() * d
#             coords.append([x, y])
#     coords = np.array(coords)
#     receiver = coords[0]
#     dist = np.linalg.norm(coords - receiver, axis=1)
#     return coords, dist

# def apply_error(dist):
#     delta = dist * np.random.uniform(-error_ratio, error_ratio, size=len(dist))
#     return dist + delta

# def heuristic_schedule(dist, Tf, v, eta):
#     order = np.argsort(dist)
#     t = np.zeros(len(dist))
#     Phi_inv = norm.ppf(eta)
#     sigma_d = error_ratio * dist
#     guards = []
#     for k in range(1, len(dist)):
#         i, j = order[k-1], order[k]
#         guard = Phi_inv * np.sqrt(sigma_d[i]**2 + sigma_d[j]**2) / v
#         guards.append(guard)
#         t[j] = t[i] + dist[i]/v + Tf + guard - dist[j]/v
#     avg_guard = np.mean(guards) if guards else 0.0
#     return t, avg_guard

# def fixed_guard_schedule(dist, Tf, v):
#     dist = np.asarray(dist, dtype=float)
#     if len(dist) <= 1: return np.array([0.0]*len(dist)), 0.0
#     max_delay = np.max(dist) / v
#     slot_duration = Tf + (0.1) * max_delay
#     order = np.argsort(dist)
#     t = np.full(len(dist), np.inf)
#     slot_ends = []
#     for idx in order:
#         send_time_cand = 0.0
#         while True:
#             arrival_start = send_time_cand + dist[idx] / v
#             arrival_end = arrival_start + slot_duration
#             conflict = False
#             for prev_slot_end in slot_ends:
#                 if arrival_start < prev_slot_end:
#                     conflict = True; break
#             if not conflict:
#                 t[idx] = send_time_cand
#                 slot_ends.append(arrival_end)
#                 break
#             else:
#                 send_time_cand += slot_duration
#     actual_arrivals = t + dist / v
#     sorted_arrivals = np.sort(actual_arrivals)
#     if len(sorted_arrivals) > 1:
#         real_gaps = sorted_arrivals[1:] - (sorted_arrivals[:-1] + Tf)
#         avg_real_guard = np.mean(real_gaps)
#     else:
#         avg_real_guard = 0.0
#     return t, avg_real_guard

# def polling_schedule(dist, Tf, v):
#     order = np.argsort(dist)
#     t = np.zeros(len(dist))
#     gaps = []
#     for k in range(1, len(dist)):
#         i, j = order[k-1], order[k]
#         t[j] = t[i] + Tf + (dist[i] + dist[j]) / v
#         arr_i = t[i] + dist[i]/v
#         arr_j = t[j] + dist[j]/v
#         gaps.append(arr_j - arr_i - Tf)
#     avg_guard = np.mean(gaps) if gaps else 0.0
#     return t, avg_guard

# def collision_probability(dist, t, Tf, v, MC=200):
#     order = np.argsort(dist)
#     total_packets = len(dist) * MC
#     collided_packets = 0
#     for _ in range(MC):
#         d_e = apply_error(dist)
#         arrival = t + d_e / v
#         arrival_sorted = arrival[order]
#         diffs = np.diff(arrival_sorted)
#         collision_indices = np.where(diffs < Tf)[0]
#         collided_packets += len(collision_indices)
#     return collided_packets / total_packets

# # -----------------------------
# # 3. 仿真计算
# # -----------------------------
# print("Starting simulation (this may take a while)...")
# results = {
#     "guard": {eta: [] for eta in eta_values},
#     "coll_def": {eta: [] for eta in eta_values},
#     "coll_comp": {eta: [] for eta in eta_values},
#     "delay": {eta: [] for eta in eta_values},
#     "thru_kbps": {eta: [] for eta in eta_values},
# }
# for key in results:
#     results[key]["Opt"] = []
#     results[key]["Poll"] = []

# # Loop 1: Scale a
# pkt_size_kb_def = Tf_default * sending_rate_kbps
# for a in a_values:
#     coords, dist = generate_nodes(a, b)
#     N = len(dist)

#     # NSPP
#     for eta in eta_values:
#         t, g = heuristic_schedule(dist, Tf_default, v, eta)
#         p = collision_probability(dist, t, Tf_default, v, MC=MC_N)
#         arr = t + dist/v
#         mx = np.max(arr) if np.max(arr) > 1e-9 else 1e-9
#         results["guard"][eta].append(g * 1000)
#         results["coll_def"][eta].append(p)
#         results["delay"][eta].append(np.mean(arr))
#         s_val = (N * (1 - p) * pkt_size_kb_def) / mx
#         results["thru_kbps"][eta].append(s_val)

#     # TDMA
#     t_opt, g_opt = fixed_guard_schedule(dist, Tf_default, v)
#     p_opt = collision_probability(dist, t_opt, Tf_default, v, MC=MC_N)
#     arr_opt = t_opt + dist/v
#     mx_opt = np.max(arr_opt) if np.max(arr_opt) > 1e-9 else 1e-9
#     results["guard"]["Opt"].append(g_opt * 1000)
#     results["coll_def"]["Opt"].append(p_opt)
#     results["delay"]["Opt"].append(np.mean(arr_opt))
#     results["thru_kbps"]["Opt"].append((N * (1 - p_opt) * pkt_size_kb_def) / mx_opt)

#     # Polling
#     t_poll, g_poll = polling_schedule(dist, Tf_default, v)
#     p_poll = collision_probability(dist, t_poll, Tf_default, v, MC=MC_N)
#     arr_poll = t_poll + dist/v
#     mx_poll = np.max(arr_poll) if np.max(arr_poll) > 1e-9 else 1e-9
#     results["guard"]["Poll"].append(g_poll * 1000)
#     results["coll_def"]["Poll"].append(p_poll)
#     results["delay"]["Poll"].append(np.mean(arr_poll))
#     results["thru_kbps"]["Poll"].append((N * (1 - p_poll) * pkt_size_kb_def) / mx_poll)

#     # Tf comparison
#     for eta in eta_values:
#         t, _ = heuristic_schedule(dist, Tf_compare, v, eta)
#         p = collision_probability(dist, t, Tf_compare, v, MC=MC_N)
#         results["coll_comp"][eta].append(p)
#     t, _ = fixed_guard_schedule(dist, Tf_compare, v)
#     p = collision_probability(dist, t, Tf_compare, v, MC=MC_N)
#     results["coll_comp"]["Opt"].append(p)
#     t, _ = polling_schedule(dist, Tf_compare, v)
#     p = collision_probability(dist, t, Tf_compare, v, MC=MC_N)
#     results["coll_comp"]["Poll"].append(p)

# # Loop 2: Tf variable
# a_fixed = 18
# Tf_range = np.arange(0.1, 2.51, 0.2)
# results_tf = {eta: [] for eta in eta_values}
# results_tf["Opt"] = []
# results_tf["Poll"] = []
# coords_fix, dist_fix = generate_nodes(a_fixed, b)
# N_fix = len(dist_fix)

# for Tf_curr in Tf_range:
#     pkt_size_kb = Tf_curr * sending_rate_kbps
#     for eta in eta_values:
#         t, _ = heuristic_schedule(dist_fix, Tf_curr, v, eta)
#         p = collision_probability(dist_fix, t, Tf_curr, v, MC=MC_N)
#         mx = np.max(t + dist_fix/v)
#         mx = mx if mx > 1e-9 else 1e-9
#         results_tf[eta].append((N_fix * (1 - p) * pkt_size_kb) / mx)

#     t, _ = fixed_guard_schedule(dist_fix, Tf_curr, v)
#     p = collision_probability(dist_fix, t, Tf_curr, v, MC=MC_N)
#     results_tf["Opt"].append((N_fix * (1 - p) * pkt_size_kb) / np.max(t + dist_fix/v))
#     t, _ = polling_schedule(dist_fix, Tf_curr, v)
#     p = collision_probability(dist_fix, t, Tf_curr, v, MC=MC_N)
#     results_tf["Poll"].append((N_fix * (1 - p) * pkt_size_kb) / np.max(t + dist_fix/v))

# # -----------------------------
# # 4. 数据保存模块
# # -----------------------------
# print("Saving simulation data to CSV...")

# def save_scale_data(filename, data_dict):
#     df = pd.DataFrame()
#     df['a'] = list(a_values)
#     df['N'] = [x**2 for x in a_values]

#     for eta in eta_values:
#         df[f'NSPP_{eta}'] = data_dict[eta]

#     df['TDMA'] = data_dict['Opt']
#     df['Polling'] = data_dict['Poll']

#     filepath = os.path.join(save_dir, filename)
#     df.to_csv(filepath, index=False)
#     print(f"  -> Saved: {filename}")

# save_scale_data("Fig1_Guard_Data.csv", results["guard"])
# save_scale_data("Fig2_Collision_0.5s_Data.csv", results["coll_def"])
# save_scale_data("Fig2_Collision_2.0s_Data.csv", results["coll_comp"])
# save_scale_data("Fig3_Delay_Data.csv", results["delay"])
# save_scale_data("Fig4_Throughput_Data.csv", results["thru_kbps"])

# df_tf = pd.DataFrame()
# df_tf['Tf'] = Tf_range
# for eta in eta_values:
#     df_tf[f'NSPP_{eta}'] = results_tf[eta]
# df_tf['TDMA'] = results_tf['Opt']
# df_tf['Polling'] = results_tf['Poll']
# df_tf.to_csv(os.path.join(save_dir, "Fig5_Throughput_vs_Tf_Data.csv"), index=False)
# print(f"  -> Saved: Fig5_Throughput_vs_Tf_Data.csv")

# print("All data saved.\n")

# # -----------------------------
# # 5. 绘图通用函数
# # -----------------------------
# def set_equidistant_xaxis(ax):
#     """统一设置X轴格式"""
#     ax.set_xticks(a_values)
#     ax.set_xticklabels(N_labels, rotation=45, fontsize=12)
#     ax.set_xlabel("节点总数 $N$", fontsize=23)

# # 统一参数
# normal_ms = 8
# normal_lw = 2.0
# fine_ms = 4.5
# fine_lw = 1.5
# fine_mew = 0.8

# # -----------------------------
# # 6. 开始绘图 (输出为 SVG)
# # -----------------------------
# print("Generating SVG plots...")

# # ==========================================
# # Fig 1: Guard Interval
# # ==========================================
# plt.figure(figsize=(10, 6))

# for eta in eta_values:
#     s = STYLES[eta]
#     plt.plot(a_values, results["guard"][eta], marker=s['m'], ls=s['ls'], c=s['c'],
#              lw=normal_lw, markersize=normal_ms,
#              label=f"NSPP $\eta={eta}$")

# plt.plot(a_values, results["guard"]["Opt"], marker=STYLES['Opt']['m'], ls='-', c=STYLES['Opt']['c'],
#          lw=2.5, markersize=normal_ms, label="TDMA", zorder=3)
# plt.plot(a_values, results["guard"]["Poll"], marker=STYLES['Poll']['m'], ls=STYLES['Poll']['ls'], c=STYLES['Poll']['c'],
#          lw=normal_lw, markersize=normal_ms, label="Polling")

# plt.yscale('linear')
# set_equidistant_xaxis(plt.gca())
# plt.ylabel("平均接收间隔 (ms)", fontsize=23)
# plt.legend(loc='best')

# # === 插图 ===
# ax_ins = inset_axes(plt.gca(), width="30%", height="27%", loc='lower left',
#                     bbox_to_anchor=(0.6, 0.25, 1, 1), bbox_transform=plt.gca().transAxes)

# zoom_x1, zoom_x2 = 10, 14
# zoom_y1, zoom_y2 = 40, 135
# target_etas = [0.91, 0.92, 0.93, 0.99]

# for eta in eta_values:
#     if eta in target_etas:
#         s = STYLES[eta]
#         ax_ins.plot(a_values, results["guard"][eta], marker=s['m'], ls=s['ls'], c=s['c'],
#                     lw=fine_lw, markersize=fine_ms, markeredgewidth=fine_mew)

# ax_ins.plot(a_values, results["guard"]["Opt"], marker=STYLES['Opt']['m'], ls='-', c=STYLES['Opt']['c'],
#             lw=fine_lw, markersize=fine_ms, markeredgewidth=fine_mew)

# set_equidistant_xaxis(ax_ins)
# ax_ins.set_xlabel("")
# ax_ins.yaxis.set_major_locator(ticker.MultipleLocator(20))
# ax_ins.set_xlim(zoom_x1, zoom_x2)
# ax_ins.set_ylim(zoom_y1, zoom_y2)
# ax_ins.set_facecolor('white')
# ax_ins.grid(True, alpha=0.4, linestyle=':')
# mark_inset(plt.gca(), ax_ins, loc1=2, loc2=4, fc="none", ec="0.4", linestyle="--")

# plt.savefig(f"{save_dir}/Fig1_Guard.svg", format='svg')
# plt.close()

# # ==========================================
# # Fig 2: Collision Probability
# # ==========================================
# plt.figure(figsize=(10, 6))

# for i, eta in enumerate(eta_values):
#     s = STYLES[eta]
#     plt.plot(a_values, results["coll_def"][eta], marker=s['m'], ls='-', c=s['c'],
#              lw=normal_lw, markersize=normal_ms,
#              label=f"NSPP $\eta={eta}$ (0.5s)")

# for i, eta in enumerate(eta_values):
#     s = STYLES[eta]
#     plt.plot(a_values, results["coll_comp"][eta], marker=s['m'], ls=':', c=s['c'], alpha=0.7,
#              lw=normal_lw, markersize=normal_ms,
#              markerfacecolor='none',
#              label=f"NSPP $\eta={eta}$ (2.0s)")

# plt.plot(a_values, results["coll_def"]["Opt"], marker=STYLES['Opt']['m'], ls='-', c=STYLES['Opt']['c'],
#          lw=2.5, markersize=normal_ms, label="TDMA (0.5s)")
# plt.plot(a_values, results["coll_def"]["Poll"], marker=STYLES['Poll']['m'], ls='-', c=STYLES['Poll']['c'],
#          lw=normal_lw, markersize=normal_ms, label="Polling (0.5s)")

# plt.plot(a_values, results["coll_comp"]["Opt"], marker=STYLES['Opt']['m'], ls=':', c='darkred',
#          lw=normal_lw, markersize=normal_ms, markerfacecolor='none',
#          label="TDMA (2.0s)")

# plt.plot(a_values, results["coll_comp"]["Poll"], marker=STYLES['Poll']['m'], ls=':', c='darkgreen',
#          lw=normal_lw, markersize=normal_ms, markerfacecolor='none',
#          label="Polling (2.0s)")

# set_equidistant_xaxis(plt.gca())
# plt.ylabel("碰撞概率 $P_c$", fontsize=23)
# plt.legend(loc='upper right', ncol=3, fontsize=11, framealpha=0.95)

# # === 插图 ===
# ax_ins = inset_axes(plt.gca(), width="35%", height="20%", loc='lower left',
#                     bbox_to_anchor=(0.55, 0.12, 1, 1), bbox_transform=plt.gca().transAxes)

# zoom_x1, zoom_x2 = 10, 16
# zoom_y1, zoom_y2 = -0.00001, 0.00012

# target_etas = [0.92, 0.93, 0.99]
# for eta in target_etas:
#     s = STYLES[eta]
#     ax_ins.plot(a_values, results["coll_def"][eta], marker=s['m'], ls='-', c=s['c'],
#                 lw=fine_lw, markersize=fine_ms, markeredgewidth=fine_mew)
#     ax_ins.plot(a_values, results["coll_comp"][eta], marker=s['m'], ls=':', c=s['c'],
#                 lw=fine_lw, markersize=fine_ms, markeredgewidth=fine_mew, markerfacecolor='none')

# ax_ins.plot(a_values, results["coll_def"]["Opt"], marker=STYLES['Opt']['m'], ls='-', c=STYLES['Opt']['c'],
#             lw=fine_lw, markersize=fine_ms, markeredgewidth=fine_mew)
# ax_ins.plot(a_values, results["coll_comp"]["Opt"], marker=STYLES['Opt']['m'], ls=':', c='darkred',
#             lw=fine_lw, markersize=fine_ms, markeredgewidth=fine_mew, markerfacecolor='none')

# set_equidistant_xaxis(ax_ins)
# ax_ins.set_xlabel("")
# ax_ins.yaxis.set_major_locator(ticker.MultipleLocator(0.00002))
# ax_ins.set_xlim(zoom_x1, zoom_x2)
# ax_ins.set_ylim(zoom_y1, zoom_y2)
# ax_ins.set_facecolor('white')
# ax_ins.grid(True, alpha=0.4, linestyle=':')
# ax_ins.ticklabel_format(style='sci', axis='y', scilimits=(0,0))
# mark_inset(plt.gca(), ax_ins, loc1=1, loc2=3, fc="none", ec="0.4", linestyle="--")

# plt.savefig(f"{save_dir}/Fig2_Collision.svg", format='svg')
# plt.close()

# # ==========================================
# # Fig 3: Average Delay
# # ==========================================
# plt.figure(figsize=(10, 6))

# for eta in eta_values:
#     s = STYLES[eta]
#     plt.plot(a_values, results["delay"][eta], marker=s['m'], ls=s['ls'], c=s['c'],
#              lw=normal_lw, markersize=normal_ms,
#              label=f"NSPP $\eta={eta}$")

# plt.plot(a_values, results["delay"]["Opt"], marker=STYLES['Opt']['m'], ls=STYLES['Opt']['ls'], c=STYLES['Opt']['c'],
#          lw=2.5, markersize=normal_ms, label="TDMA")
# plt.plot(a_values, results["delay"]["Poll"], marker=STYLES['Poll']['m'], ls=STYLES['Poll']['ls'], c=STYLES['Poll']['c'],
#          lw=normal_lw, markersize=normal_ms, label="Polling")

# set_equidistant_xaxis(plt.gca())
# plt.ylabel("平均延迟 (s)", fontsize=23)
# plt.legend(loc='upper left')

# # --- 插图 ---
# ax_ins = inset_axes(plt.gca(), width="30%", height="25%", loc='lower left',
#                     bbox_to_anchor=(0.13, 0.25, 1, 1), bbox_transform=plt.gca().transAxes)

# zoom_x1, zoom_x2 = 8, 14
# y_slice = []
# idx_start = a_values.index(8)
# idx_end = a_values.index(14) + 1

# for k in eta_values:
#     y_slice.extend(results["delay"][k][idx_start:idx_end])
# y_slice.extend(results["delay"]["Opt"][idx_start:idx_end])
# zoom_y1, zoom_y2 = min(y_slice)*0.95, max(y_slice)*1.05

# for eta in eta_values:
#     s = STYLES[eta]
#     ax_ins.plot(a_values, results["delay"][eta], marker=s['m'], ls=s['ls'], c=s['c'],
#                 lw=fine_lw, markersize=fine_ms, markeredgewidth=fine_mew)

# ax_ins.plot(a_values, results["delay"]["Opt"], marker=STYLES['Opt']['m'], ls='-', c=STYLES['Opt']['c'],
#             lw=fine_lw, markersize=fine_ms, markeredgewidth=fine_mew)

# set_equidistant_xaxis(ax_ins)
# ax_ins.set_xlabel("")
# ax_ins.yaxis.set_major_locator(ticker.MultipleLocator(5))
# ax_ins.set_xlim(zoom_x1, zoom_x2)
# ax_ins.set_ylim(zoom_y1, zoom_y2)
# ax_ins.set_facecolor('white')
# ax_ins.grid(True, alpha=0.4, linestyle=':')
# mark_inset(plt.gca(), ax_ins, loc1=2, loc2=4, fc="none", ec="0.4", linestyle="--")

# plt.savefig(f"{save_dir}/Fig3_Delay.svg", format='svg')
# plt.close()


# # ==========================================
# # Fig 4: Throughput vs Scale
# # ==========================================
# plt.figure(figsize=(10, 6))

# for eta in eta_values:
#     s = STYLES[eta]
#     plt.plot(a_values, results["thru_kbps"][eta], marker=s['m'], ls=s['ls'], c=s['c'],
#              lw=normal_lw, markersize=normal_ms,
#              label=f"NSPP $\eta={eta}$")

# plt.plot(a_values, results["thru_kbps"]["Opt"], marker=STYLES['Opt']['m'], ls=STYLES['Opt']['ls'], c=STYLES['Opt']['c'],
#          lw=2.5, markersize=normal_ms, label="TDMA")
# plt.plot(a_values, results["thru_kbps"]["Poll"], marker=STYLES['Poll']['m'], ls=STYLES['Poll']['ls'], c=STYLES['Poll']['c'],
#          lw=normal_lw, markersize=normal_ms, label="Polling")

# set_equidistant_xaxis(plt.gca())
# plt.ylabel("网络吞吐量 (kbps)", fontsize=23)
# plt.legend(loc='best')

# # --- 插图 ---
# ax_ins = inset_axes(plt.gca(), width="35%", height="20%", loc='lower left',
#                     bbox_to_anchor=(0.4, 0.23, 1, 1), bbox_transform=plt.gca().transAxes)

# zoom_x1, zoom_x2 = 10, 16
# zoom_y1, zoom_y2 = 3.0, 3.8

# target_etas_thru = [0.91,0.92,0.93,0.99]
# for eta in target_etas_thru:
#     s = STYLES[eta]
#     ax_ins.plot(a_values, results["thru_kbps"][eta], marker=s['m'], ls=s['ls'], c=s['c'],
#                 lw=fine_lw, markersize=fine_ms, markeredgewidth=fine_mew)

# ax_ins.plot(a_values, results["thru_kbps"]["Opt"], marker=STYLES['Opt']['m'], ls='-', c=STYLES['Opt']['c'],
#             lw=fine_lw, markersize=fine_ms, markeredgewidth=fine_mew)

# set_equidistant_xaxis(ax_ins)
# ax_ins.set_xlabel("")
# ax_ins.yaxis.set_major_locator(ticker.MultipleLocator(0.2))
# ax_ins.set_xlim(zoom_x1, zoom_x2)
# ax_ins.set_ylim(zoom_y1, zoom_y2)
# ax_ins.set_facecolor('white')
# ax_ins.grid(True, alpha=0.4, linestyle=':')
# mark_inset(plt.gca(), ax_ins, loc1=2, loc2=4, fc="none", ec="0.4", linestyle="--")

# plt.savefig(f"{save_dir}/Fig4_Thru_Scale.svg", format='svg')
# plt.close()


# # ==========================================
# # Fig 5: Throughput vs Tf
# # ==========================================
# plt.figure(figsize=(10, 6))

# for eta in eta_values:
#     s = STYLES[eta]
#     plt.plot(Tf_range, results_tf[eta], marker=s['m'], ls=s['ls'], c=s['c'],
#              lw=normal_lw, markersize=normal_ms,
#              label=f"NSPP $\eta={eta}$")

# plt.plot(Tf_range, results_tf["Opt"], marker=STYLES['Opt']['m'], ls=STYLES['Opt']['ls'], c=STYLES['Opt']['c'],
#          lw=2.5, markersize=normal_ms, label="TDMA")
# plt.plot(Tf_range, results_tf["Poll"], marker=STYLES['Poll']['m'], ls=STYLES['Poll']['ls'], c=STYLES['Poll']['c'],
#          lw=normal_lw, markersize=normal_ms, label="Polling")

# plt.axhline(y=sending_rate_kbps, color='gray', ls='--', alpha=0.5, lw=1.5, label="最大理论速率")

# plt.xlabel("数据包持续时间 $t_f$ (s)", fontsize=23)
# plt.ylabel("网络吞吐量 (kbps)", fontsize=23)
# plt.legend(loc='lower right')

# # --- 插图 ---
# ax_ins = inset_axes(plt.gca(), width="30%", height="25%", loc='lower left',
#                     bbox_to_anchor=(0.25, 0.5, 1, 1), bbox_transform=plt.gca().transAxes)

# zoom_x1, zoom_x2 = 0.5, 1.2
# zoom_y1, zoom_y2 = 3.0, 3.9

# for eta in [0.91,0.92,0.93,0.99]:
#     s = STYLES[eta]
#     ax_ins.plot(Tf_range, results_tf[eta], marker=s['m'], ls=s['ls'], c=s['c'],
#                 lw=fine_lw, markersize=fine_ms, markeredgewidth=fine_mew)

# ax_ins.plot(Tf_range, results_tf["Opt"], marker=STYLES['Opt']['m'], ls='-', c=STYLES['Opt']['c'],
#             lw=fine_lw, markersize=fine_ms, markeredgewidth=fine_mew)

# ax_ins.set_xlabel("")
# ax_ins.yaxis.set_major_locator(ticker.MultipleLocator(0.2))
# ax_ins.set_xlim(zoom_x1, zoom_x2)
# ax_ins.set_ylim(zoom_y1, zoom_y2)
# ax_ins.set_facecolor('white')
# ax_ins.grid(True, alpha=0.4, linestyle=':')
# mark_inset(plt.gca(), ax_ins, loc1=2, loc2=4, fc="none", ec="0.4", linestyle="--")

# plt.savefig(f"{save_dir}/Fig5_Thru_Tf.svg", format='svg')
# plt.close()

# print(f"\nOptimization complete! Saved to: {save_dir}")
import os
import numpy as np
import pandas as pd
import matplotlib
import matplotlib.ticker as ticker
import matplotlib.pyplot as plt
from scipy.stats import norm
from mpl_toolkits.axes_grid1.inset_locator import inset_axes, mark_inset

# -----------------------------
# 1. 全局设置
# -----------------------------
save_dir = "results_final_full_points_pdf"
os.makedirs(save_dir, exist_ok=True)

# === 字体与绘图风格设置 (中英文混排优化) ===
plt.rcParams.update({
    'font.family': 'serif',
    'font.serif': ['SimSun', 'Songti SC', 'STSong', 'Times New Roman'],
    'mathtext.fontset': 'stix',
    'axes.unicode_minus': False,
    'font.size': 18,             # 【修改】全局基准字体：14 -> 18
    'axes.labelsize': 22,        # 【修改】坐标轴标签字体：16 -> 22
    'xtick.labelsize': 18,       # 【修改】X轴刻度字体：14 -> 18
    'ytick.labelsize': 18,       # 【修改】Y轴刻度字体：14 -> 18
    'legend.fontsize': 16,       # 【修改】图例字体：12 -> 16
    'axes.linewidth': 1.8,       # 【修改】坐标轴边框加粗：1.2 -> 1.8
    'axes.grid': True,
    'grid.alpha': 0.3,
    'grid.linestyle': '--',
    'xtick.direction': 'in',
    'ytick.direction': 'in',
    'legend.frameon': True,
    'legend.framealpha': 0.9,
    'legend.edgecolor': 'gray',
    'savefig.dpi': 300,
    'savefig.bbox': 'tight',
    'pdf.fonttype': 42
})

# 仿真参数
np.random.seed(42)
v = 1500
Tf_default = 0.5
Tf_compare = 2.0
error_ratio = 0.05
MC_N = 200
b = 100
sending_rate_kbps = 4.0

# 变量范围
a_values = range(2, 20)
N_labels = [str(x**2) for x in a_values]
eta_values = [0.91, 0.92, 0.93, 0.99]

# 统一配色字典
STYLES = {
    0.91:  {'c': '#5DADE2', 'm': 'v', 'ls': '-'},
    0.92:  {'c': '#2874A6', 'm': 's', 'ls': '--'},
    0.93:  {'c': '#154360', 'm': 'p', 'ls': '-.'},
    0.99:  {'c': '#2ca02c', 'm': '^', 'ls': ':'},
    'Opt': {'c': '#d62728', 'm': 'd', 'ls': '-'},
    'Poll':{'c': '#7f7f7f', 'm': 'h', 'ls': '--'}
}

# -----------------------------
# 2. 调度算法 (保持不变)
# -----------------------------
def generate_nodes(a, d):
    coords = []
    for i in range(a):
        for j in range(a):
            x = i * d + np.random.rand() * d
            y = j * d + np.random.rand() * d
            coords.append([x, y])
    coords = np.array(coords)
    receiver = coords[0]
    dist = np.linalg.norm(coords - receiver, axis=1)
    return coords, dist

def apply_error(dist):
    delta = dist * np.random.uniform(-error_ratio, error_ratio, size=len(dist))
    return dist + delta

def heuristic_schedule(dist, Tf, v, eta):
    order = np.argsort(dist)
    t = np.zeros(len(dist))
    Phi_inv = norm.ppf(eta)
    sigma_d = error_ratio * dist
    guards = []
    for k in range(1, len(dist)):
        i, j = order[k-1], order[k]
        guard = Phi_inv * np.sqrt(sigma_d[i]**2 + sigma_d[j]**2) / v
        guards.append(guard)
        t[j] = t[i] + dist[i]/v + Tf + guard - dist[j]/v
    avg_guard = np.mean(guards) if guards else 0.0
    return t, avg_guard

def fixed_guard_schedule(dist, Tf, v):
    dist = np.asarray(dist, dtype=float)
    if len(dist) <= 1: return np.array([0.0]*len(dist)), 0.0
    max_delay = np.max(dist) / v
    slot_duration = Tf + (0.1) * max_delay
    order = np.argsort(dist)
    t = np.full(len(dist), np.inf)
    slot_ends = []
    for idx in order:
        send_time_cand = 0.0
        while True:
            arrival_start = send_time_cand + dist[idx] / v
            arrival_end = arrival_start + slot_duration
            conflict = False
            for prev_slot_end in slot_ends:
                if arrival_start < prev_slot_end:
                    conflict = True; break
            if not conflict:
                t[idx] = send_time_cand
                slot_ends.append(arrival_end)
                break
            else:
                send_time_cand += slot_duration
    actual_arrivals = t + dist / v
    sorted_arrivals = np.sort(actual_arrivals)
    if len(sorted_arrivals) > 1:
        real_gaps = sorted_arrivals[1:] - (sorted_arrivals[:-1] + Tf)
        avg_real_guard = np.mean(real_gaps)
    else:
        avg_real_guard = 0.0
    return t, avg_real_guard

def polling_schedule(dist, Tf, v):
    order = np.argsort(dist)
    t = np.zeros(len(dist))
    gaps = []
    for k in range(1, len(dist)):
        i, j = order[k-1], order[k]
        t[j] = t[i] + Tf + (dist[i] + dist[j]) / v
        arr_i = t[i] + dist[i]/v
        arr_j = t[j] + dist[j]/v
        gaps.append(arr_j - arr_i - Tf)
    avg_guard = np.mean(gaps) if gaps else 0.0
    return t, avg_guard

def collision_probability(dist, t, Tf, v, MC=200):
    order = np.argsort(dist)
    total_packets = len(dist) * MC
    collided_packets = 0
    for _ in range(MC):
        d_e = apply_error(dist)
        arrival = t + d_e / v
        arrival_sorted = arrival[order]
        diffs = np.diff(arrival_sorted)
        collision_indices = np.where(diffs < Tf)[0]
        collided_packets += len(collision_indices)
    return collided_packets / total_packets

# -----------------------------
# 3. 仿真计算 (保持不变)
# -----------------------------
print("Starting simulation (this may take a while)...")
results = {
    "guard": {eta: [] for eta in eta_values},
    "coll_def": {eta: [] for eta in eta_values},
    "coll_comp": {eta: [] for eta in eta_values},
    "delay": {eta: [] for eta in eta_values},
    "thru_kbps": {eta: [] for eta in eta_values},
}
for key in results:
    results[key]["Opt"] = []
    results[key]["Poll"] = []

# Loop 1: Scale a
pkt_size_kb_def = Tf_default * sending_rate_kbps
for a in a_values:
    coords, dist = generate_nodes(a, b)
    N = len(dist)

    # NSPP
    for eta in eta_values:
        t, g = heuristic_schedule(dist, Tf_default, v, eta)
        p = collision_probability(dist, t, Tf_default, v, MC=MC_N)
        arr = t + dist/v
        mx = np.max(arr) if np.max(arr) > 1e-9 else 1e-9
        results["guard"][eta].append(g * 1000)
        results["coll_def"][eta].append(p)
        results["delay"][eta].append(np.mean(arr))
        s_val = (N * (1 - p) * pkt_size_kb_def) / mx
        results["thru_kbps"][eta].append(s_val)

    # TDMA
    t_opt, g_opt = fixed_guard_schedule(dist, Tf_default, v)
    p_opt = collision_probability(dist, t_opt, Tf_default, v, MC=MC_N)
    arr_opt = t_opt + dist/v
    mx_opt = np.max(arr_opt) if np.max(arr_opt) > 1e-9 else 1e-9
    results["guard"]["Opt"].append(g_opt * 1000)
    results["coll_def"]["Opt"].append(p_opt)
    results["delay"]["Opt"].append(np.mean(arr_opt))
    results["thru_kbps"]["Opt"].append((N * (1 - p_opt) * pkt_size_kb_def) / mx_opt)

    # Polling
    t_poll, g_poll = polling_schedule(dist, Tf_default, v)
    p_poll = collision_probability(dist, t_poll, Tf_default, v, MC=MC_N)
    arr_poll = t_poll + dist/v
    mx_poll = np.max(arr_poll) if np.max(arr_poll) > 1e-9 else 1e-9
    results["guard"]["Poll"].append(g_poll * 1000)
    results["coll_def"]["Poll"].append(p_poll)
    results["delay"]["Poll"].append(np.mean(arr_poll))
    results["thru_kbps"]["Poll"].append((N * (1 - p_poll) * pkt_size_kb_def) / mx_poll)

    # Tf comparison
    for eta in eta_values:
        t, _ = heuristic_schedule(dist, Tf_compare, v, eta)
        p = collision_probability(dist, t, Tf_compare, v, MC=MC_N)
        results["coll_comp"][eta].append(p)
    t, _ = fixed_guard_schedule(dist, Tf_compare, v)
    p = collision_probability(dist, t, Tf_compare, v, MC=MC_N)
    results["coll_comp"]["Opt"].append(p)
    t, _ = polling_schedule(dist, Tf_compare, v)
    p = collision_probability(dist, t, Tf_compare, v, MC=MC_N)
    results["coll_comp"]["Poll"].append(p)

# Loop 2: Tf variable
a_fixed = 18
Tf_range = np.arange(0.1, 2.51, 0.2)
results_tf = {eta: [] for eta in eta_values}
results_tf["Opt"] = []
results_tf["Poll"] = []
coords_fix, dist_fix = generate_nodes(a_fixed, b)
N_fix = len(dist_fix)

for Tf_curr in Tf_range:
    pkt_size_kb = Tf_curr * sending_rate_kbps
    for eta in eta_values:
        t, _ = heuristic_schedule(dist_fix, Tf_curr, v, eta)
        p = collision_probability(dist_fix, t, Tf_curr, v, MC=MC_N)
        mx = np.max(t + dist_fix/v)
        mx = mx if mx > 1e-9 else 1e-9
        results_tf[eta].append((N_fix * (1 - p) * pkt_size_kb) / mx)

    t, _ = fixed_guard_schedule(dist_fix, Tf_curr, v)
    p = collision_probability(dist_fix, t, Tf_curr, v, MC=MC_N)
    results_tf["Opt"].append((N_fix * (1 - p) * pkt_size_kb) / np.max(t + dist_fix/v))
    t, _ = polling_schedule(dist_fix, Tf_curr, v)
    p = collision_probability(dist_fix, t, Tf_curr, v, MC=MC_N)
    results_tf["Poll"].append((N_fix * (1 - p) * pkt_size_kb) / np.max(t + dist_fix/v))

# -----------------------------
# 4. 数据保存模块 (保持不变)
# -----------------------------
print("Saving simulation data to CSV...")

def save_scale_data(filename, data_dict):
    df = pd.DataFrame()
    df['a'] = list(a_values)
    df['N'] = [x**2 for x in a_values]

    for eta in eta_values:
        df[f'NSPP_{eta}'] = data_dict[eta]

    df['TDMA'] = data_dict['Opt']
    df['Polling'] = data_dict['Poll']

    filepath = os.path.join(save_dir, filename)
    df.to_csv(filepath, index=False)
    print(f"  -> Saved: {filename}")

save_scale_data("Fig1_Guard_Data.csv", results["guard"])
save_scale_data("Fig2_Collision_0.5s_Data.csv", results["coll_def"])
save_scale_data("Fig2_Collision_2.0s_Data.csv", results["coll_comp"])
save_scale_data("Fig3_Delay_Data.csv", results["delay"])
save_scale_data("Fig4_Throughput_Data.csv", results["thru_kbps"])

df_tf = pd.DataFrame()
df_tf['Tf'] = Tf_range
for eta in eta_values:
    df_tf[f'NSPP_{eta}'] = results_tf[eta]
df_tf['TDMA'] = results_tf['Opt']
df_tf['Polling'] = results_tf['Poll']
df_tf.to_csv(os.path.join(save_dir, "Fig5_Throughput_vs_Tf_Data.csv"), index=False)
print(f"  -> Saved: Fig5_Throughput_vs_Tf_Data.csv")

print("All data saved.\n")

# -----------------------------
# 5. 绘图通用函数 (已调整字体和线宽参数)
# -----------------------------
def set_equidistant_xaxis(ax):
    """统一设置X轴格式"""
    ax.set_xticks(a_values)
    # 【修改】X轴刻度硬编码字体调大：12 -> 16
    ax.set_xticklabels(N_labels, rotation=45, fontsize=16)
    # 【修改】X轴标签硬编码字体调大：23 -> 26
    ax.set_xlabel("Total Nodes $N$", fontsize=26)

# === 【修改】统一控制图表中线条和标记大小的参数 ===
normal_ms = 10      # 主图 Marker 大小: 8 -> 10
normal_lw = 2.5     # 主图线条宽度: 2.0 -> 2.5
fine_ms = 6         # 插图 Marker 大小: 4.5 -> 6
fine_lw = 2.0       # 插图线条宽度: 1.5 -> 2.0
fine_mew = 1.2      # 插图 Marker 边框: 0.8 -> 1.2

# -----------------------------
# 6. 开始绘图 (输出为 SVG)
# -----------------------------
print("Generating SVG plots...")

# ==========================================
# Fig 1: Guard Interval
# ==========================================
plt.figure(figsize=(10, 6))

for eta in eta_values:
    s = STYLES[eta]
    plt.plot(a_values, results["guard"][eta], marker=s['m'], ls=s['ls'], c=s['c'],
             lw=normal_lw, markersize=normal_ms,
             label=f"NSPP $\eta={eta}$")

plt.plot(a_values, results["guard"]["Opt"], marker=STYLES['Opt']['m'], ls='-', c=STYLES['Opt']['c'],
         lw=normal_lw + 0.5, markersize=normal_ms, label="TDMA", zorder=3) # TDMA额外加粗一点点
plt.plot(a_values, results["guard"]["Poll"], marker=STYLES['Poll']['m'], ls=STYLES['Poll']['ls'], c=STYLES['Poll']['c'],
         lw=normal_lw, markersize=normal_ms, label="Polling")

plt.yscale('linear')
set_equidistant_xaxis(plt.gca())
plt.ylabel("Average Guard Interval (ms)", fontsize=26) # 【修改】23 -> 26
plt.legend(loc='best')

# === 插图 ===
ax_ins = inset_axes(plt.gca(), width="30%", height="27%", loc='lower left',
                    bbox_to_anchor=(0.6, 0.25, 1, 1), bbox_transform=plt.gca().transAxes)

zoom_x1, zoom_x2 = 10, 14
zoom_y1, zoom_y2 = 40, 135
target_etas = [0.91, 0.92, 0.93, 0.99]

for eta in eta_values:
    if eta in target_etas:
        s = STYLES[eta]
        ax_ins.plot(a_values, results["guard"][eta], marker=s['m'], ls=s['ls'], c=s['c'],
                    lw=fine_lw, markersize=fine_ms, markeredgewidth=fine_mew)

ax_ins.plot(a_values, results["guard"]["Opt"], marker=STYLES['Opt']['m'], ls='-', c=STYLES['Opt']['c'],
            lw=fine_lw, markersize=fine_ms, markeredgewidth=fine_mew)

set_equidistant_xaxis(ax_ins)
ax_ins.set_xlabel("")
ax_ins.yaxis.set_major_locator(ticker.MultipleLocator(20))
ax_ins.set_xlim(zoom_x1, zoom_x2)
ax_ins.set_ylim(zoom_y1, zoom_y2)
ax_ins.set_facecolor('white')
ax_ins.grid(True, alpha=0.4, linestyle=':')
mark_inset(plt.gca(), ax_ins, loc1=2, loc2=4, fc="none", ec="0.4", linestyle="--")

plt.savefig(f"{save_dir}/Fig1_Guard.pdf", format='pdf')
plt.close()

# ==========================================
# Fig 2: Collision Probability
# ==========================================
plt.figure(figsize=(10, 6))

for i, eta in enumerate(eta_values):
    s = STYLES[eta]
    plt.plot(a_values, results["coll_def"][eta], marker=s['m'], ls='-', c=s['c'],
             lw=normal_lw, markersize=normal_ms,
             label=f"NSPP $\eta={eta}$ (0.5s)")

for i, eta in enumerate(eta_values):
    s = STYLES[eta]
    plt.plot(a_values, results["coll_comp"][eta], marker=s['m'], ls=':', c=s['c'], alpha=0.7,
             lw=normal_lw, markersize=normal_ms,
             markerfacecolor='none',
             label=f"NSPP $\eta={eta}$ (2.0s)")

plt.plot(a_values, results["coll_def"]["Opt"], marker=STYLES['Opt']['m'], ls='-', c=STYLES['Opt']['c'],
         lw=normal_lw + 0.5, markersize=normal_ms, label="TDMA (0.5s)")
plt.plot(a_values, results["coll_def"]["Poll"], marker=STYLES['Poll']['m'], ls='-', c=STYLES['Poll']['c'],
         lw=normal_lw, markersize=normal_ms, label="Polling (0.5s)")

plt.plot(a_values, results["coll_comp"]["Opt"], marker=STYLES['Opt']['m'], ls=':', c='darkred',
         lw=normal_lw, markersize=normal_ms, markerfacecolor='none',
         label="TDMA (2.0s)")

plt.plot(a_values, results["coll_comp"]["Poll"], marker=STYLES['Poll']['m'], ls=':', c='darkgreen',
         lw=normal_lw, markersize=normal_ms, markerfacecolor='none',
         label="Polling (2.0s)")

set_equidistant_xaxis(plt.gca())
plt.ylabel("Collision Probability $P_c$", fontsize=26) # 【修改】23 -> 26
# 【修改】图例字体 11 -> 15，避免拥挤适当调整
plt.legend(loc='upper right', ncol=3, fontsize=15, framealpha=0.95)

# === 插图 ===
ax_ins = inset_axes(plt.gca(), width="35%", height="20%", loc='lower left',
                    bbox_to_anchor=(0.55, 0.12, 1, 1), bbox_transform=plt.gca().transAxes)

zoom_x1, zoom_x2 = 10, 16
zoom_y1, zoom_y2 = -0.00001, 0.00012

target_etas = [0.92, 0.93, 0.99]
for eta in target_etas:
    s = STYLES[eta]
    ax_ins.plot(a_values, results["coll_def"][eta], marker=s['m'], ls='-', c=s['c'],
                lw=fine_lw, markersize=fine_ms, markeredgewidth=fine_mew)
    ax_ins.plot(a_values, results["coll_comp"][eta], marker=s['m'], ls=':', c=s['c'],
                lw=fine_lw, markersize=fine_ms, markeredgewidth=fine_mew, markerfacecolor='none')

ax_ins.plot(a_values, results["coll_def"]["Opt"], marker=STYLES['Opt']['m'], ls='-', c=STYLES['Opt']['c'],
            lw=fine_lw, markersize=fine_ms, markeredgewidth=fine_mew)
ax_ins.plot(a_values, results["coll_comp"]["Opt"], marker=STYLES['Opt']['m'], ls=':', c='darkred',
            lw=fine_lw, markersize=fine_ms, markeredgewidth=fine_mew, markerfacecolor='none')

set_equidistant_xaxis(ax_ins)
ax_ins.set_xlabel("")
ax_ins.yaxis.set_major_locator(ticker.MultipleLocator(0.00002))
ax_ins.set_xlim(zoom_x1, zoom_x2)
ax_ins.set_ylim(zoom_y1, zoom_y2)
ax_ins.set_facecolor('white')
ax_ins.grid(True, alpha=0.4, linestyle=':')
ax_ins.ticklabel_format(style='sci', axis='y', scilimits=(0,0))
mark_inset(plt.gca(), ax_ins, loc1=1, loc2=3, fc="none", ec="0.4", linestyle="--")

plt.savefig(f"{save_dir}/Fig2_Collision.pdf", format='pdf')
plt.close()

# ==========================================
# Fig 3: Average Delay
# ==========================================
plt.figure(figsize=(10, 6))

for eta in eta_values:
    s = STYLES[eta]
    plt.plot(a_values, results["delay"][eta], marker=s['m'], ls=s['ls'], c=s['c'],
             lw=normal_lw, markersize=normal_ms,
             label=f"NSPP $\eta={eta}$")

plt.plot(a_values, results["delay"]["Opt"], marker=STYLES['Opt']['m'], ls=STYLES['Opt']['ls'], c=STYLES['Opt']['c'],
         lw=normal_lw + 0.5, markersize=normal_ms, label="TDMA")
plt.plot(a_values, results["delay"]["Poll"], marker=STYLES['Poll']['m'], ls=STYLES['Poll']['ls'], c=STYLES['Poll']['c'],
         lw=normal_lw, markersize=normal_ms, label="Polling")

set_equidistant_xaxis(plt.gca())
plt.ylabel("Average End-to-End Latency (s)", fontsize=26) # 【修改】23 -> 26
plt.legend(loc='upper left')

# --- 插图 ---
ax_ins = inset_axes(plt.gca(), width="30%", height="25%", loc='lower left',
                    bbox_to_anchor=(0.13, 0.25, 1, 1), bbox_transform=plt.gca().transAxes)

zoom_x1, zoom_x2 = 8, 14
y_slice = []
idx_start = a_values.index(8)
idx_end = a_values.index(14) + 1

for k in eta_values:
    y_slice.extend(results["delay"][k][idx_start:idx_end])
y_slice.extend(results["delay"]["Opt"][idx_start:idx_end])
zoom_y1, zoom_y2 = min(y_slice)*0.95, max(y_slice)*1.05

for eta in eta_values:
    s = STYLES[eta]
    ax_ins.plot(a_values, results["delay"][eta], marker=s['m'], ls=s['ls'], c=s['c'],
                lw=fine_lw, markersize=fine_ms, markeredgewidth=fine_mew)

ax_ins.plot(a_values, results["delay"]["Opt"], marker=STYLES['Opt']['m'], ls='-', c=STYLES['Opt']['c'],
            lw=fine_lw, markersize=fine_ms, markeredgewidth=fine_mew)

set_equidistant_xaxis(ax_ins)
ax_ins.set_xlabel("")
ax_ins.yaxis.set_major_locator(ticker.MultipleLocator(5))
ax_ins.set_xlim(zoom_x1, zoom_x2)
ax_ins.set_ylim(zoom_y1, zoom_y2)
ax_ins.set_facecolor('white')
ax_ins.grid(True, alpha=0.4, linestyle=':')
mark_inset(plt.gca(), ax_ins, loc1=2, loc2=4, fc="none", ec="0.4", linestyle="--")

plt.savefig(f"{save_dir}/Fig3_Delay.pdf", format='pdf')
plt.close()


# ==========================================
# Fig 4: Throughput vs Scale
# ==========================================
plt.figure(figsize=(10, 6))

for eta in eta_values:
    s = STYLES[eta]
    plt.plot(a_values, results["thru_kbps"][eta], marker=s['m'], ls=s['ls'], c=s['c'],
             lw=normal_lw, markersize=normal_ms,
             label=f"NSPP $\eta={eta}$")

plt.plot(a_values, results["thru_kbps"]["Opt"], marker=STYLES['Opt']['m'], ls=STYLES['Opt']['ls'], c=STYLES['Opt']['c'],
         lw=normal_lw + 0.5, markersize=normal_ms, label="TDMA")
plt.plot(a_values, results["thru_kbps"]["Poll"], marker=STYLES['Poll']['m'], ls=STYLES['Poll']['ls'], c=STYLES['Poll']['c'],
         lw=normal_lw, markersize=normal_ms, label="Polling")

set_equidistant_xaxis(plt.gca())
plt.ylabel("Throughput (kbps)", fontsize=26) # 【修改】23 -> 26
plt.legend(loc='best')

# --- 插图 ---
ax_ins = inset_axes(plt.gca(), width="35%", height="20%", loc='lower left',
                    bbox_to_anchor=(0.4, 0.23, 1, 1), bbox_transform=plt.gca().transAxes)

zoom_x1, zoom_x2 = 10, 16
zoom_y1, zoom_y2 = 3.0, 3.8

target_etas_thru = [0.91,0.92,0.93,0.99]
for eta in target_etas_thru:
    s = STYLES[eta]
    ax_ins.plot(a_values, results["thru_kbps"][eta], marker=s['m'], ls=s['ls'], c=s['c'],
                lw=fine_lw, markersize=fine_ms, markeredgewidth=fine_mew)

ax_ins.plot(a_values, results["thru_kbps"]["Opt"], marker=STYLES['Opt']['m'], ls='-', c=STYLES['Opt']['c'],
            lw=fine_lw, markersize=fine_ms, markeredgewidth=fine_mew)

set_equidistant_xaxis(ax_ins)
ax_ins.set_xlabel("")
ax_ins.yaxis.set_major_locator(ticker.MultipleLocator(0.2))
ax_ins.set_xlim(zoom_x1, zoom_x2)
ax_ins.set_ylim(zoom_y1, zoom_y2)
ax_ins.set_facecolor('white')
ax_ins.grid(True, alpha=0.4, linestyle=':')
mark_inset(plt.gca(), ax_ins, loc1=2, loc2=4, fc="none", ec="0.4", linestyle="--")

plt.savefig(f"{save_dir}/Fig4_Thru_Scale.pdf", format='pdf')
plt.close()


# ==========================================
# Fig 5: Throughput vs Tf
# ==========================================
plt.figure(figsize=(10, 6))

for eta in eta_values:
    s = STYLES[eta]
    plt.plot(Tf_range, results_tf[eta], marker=s['m'], ls=s['ls'], c=s['c'],
             lw=normal_lw, markersize=normal_ms,
             label=f"NSPP $\eta={eta}$")

plt.plot(Tf_range, results_tf["Opt"], marker=STYLES['Opt']['m'], ls=STYLES['Opt']['ls'], c=STYLES['Opt']['c'],
         lw=normal_lw + 0.5, markersize=normal_ms, label="TDMA")
plt.plot(Tf_range, results_tf["Poll"], marker=STYLES['Poll']['m'], ls=STYLES['Poll']['ls'], c=STYLES['Poll']['c'],
         lw=normal_lw, markersize=normal_ms, label="Polling")

plt.axhline(y=sending_rate_kbps, color='gray', ls='--', alpha=0.5, lw=2.0, label="Maximum Theoretical Rate") # 【修改】1.5 -> 2.0

plt.xlabel("Packet Duration $t_f$ (s)", fontsize=26) # 【修改】23 -> 26
plt.ylabel("Throughput (kbps)", fontsize=26) # 【修改】23 -> 26
plt.legend(loc='lower right')

# --- 插图 ---
ax_ins = inset_axes(plt.gca(), width="30%", height="25%", loc='lower left',
                    bbox_to_anchor=(0.25, 0.5, 1, 1), bbox_transform=plt.gca().transAxes)

zoom_x1, zoom_x2 = 0.5, 1.2
zoom_y1, zoom_y2 = 3.0, 3.9

for eta in [0.91,0.92,0.93,0.99]:
    s = STYLES[eta]
    ax_ins.plot(Tf_range, results_tf[eta], marker=s['m'], ls=s['ls'], c=s['c'],
                lw=fine_lw, markersize=fine_ms, markeredgewidth=fine_mew)

ax_ins.plot(Tf_range, results_tf["Opt"], marker=STYLES['Opt']['m'], ls='-', c=STYLES['Opt']['c'],
            lw=fine_lw, markersize=fine_ms, markeredgewidth=fine_mew)

ax_ins.set_xlabel("")
ax_ins.yaxis.set_major_locator(ticker.MultipleLocator(0.2))
ax_ins.set_xlim(zoom_x1, zoom_x2)
ax_ins.set_ylim(zoom_y1, zoom_y2)
ax_ins.set_facecolor('white')
ax_ins.grid(True, alpha=0.4, linestyle=':')
mark_inset(plt.gca(), ax_ins, loc1=2, loc2=4, fc="none", ec="0.4", linestyle="--")

plt.savefig(f"{save_dir}/Fig5_Thru_Tf.pdf", format='pdf')
plt.close()

print(f"\nOptimization complete! Saved to: {save_dir}")
