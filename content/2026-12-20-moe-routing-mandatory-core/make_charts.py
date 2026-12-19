#!/usr/bin/env python3
"""本篇脚本图 3 张（01/03/04）；02 为 AI 概念图。数字来源：.grill/2026-12-20-moe-routing-mandatory-core-research.md 已核项。

- 01-routing-violation.png  单层 TV / 单目标 |dp| / 4 层联合 违反率 + 强制核心 6.48–7.09/8
- 03-routing-theory.png     路由可行性/复杂度判据对照（含内存下界）
- 04-simulator-gap.png      ρ 3.63→3.22（联合链 3.16）；random-swap vs router-score 几乎重合
"""
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib import font_manager
from matplotlib.patches import FancyBboxPatch

for c in ("/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc",
          "/usr/share/fonts/opentype/noto/NotoSansCJK-Bold.ttc"):
    try:
        font_manager.fontManager.addfont(c)
    except Exception:
        pass
plt.rcParams["font.family"] = font_manager.FontProperties(
    fname="/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc").get_name()
plt.rcParams["axes.unicode_minus"] = False

INK = "#26292F"
GREY = "#8a8a93"
RED = "#B23A2E"
TEAL = "#0E7A6E"
GOLD = "#B87C0E"
BLUE = "#5B5BD6"
GRID = "#DCD8CE"
BG = "#F8F6F1"


def canvas(w, h, xlim=(0, 1), ylim=(0, 1)):
    f, ax = plt.subplots(figsize=(w, h), facecolor=BG)
    ax.set_facecolor(BG)
    ax.set_xlim(*xlim)
    ax.set_ylim(*ylim)
    ax.set_axis_off()
    return f, ax


def save(f, name):
    f.savefig(name, dpi=200, bbox_inches="tight", facecolor=BG, pad_inches=0.18)
    plt.close(f)


# ---------- 01 违反率 + 强制核心 ----------
def chart_01():
    f, axes = plt.subplots(1, 2, figsize=(12.6, 5.4), facecolor=BG,
                           gridspec_kw={"width_ratios": [1.35, 1]})
    f.subplots_adjust(wspace=0.28)

    ax = axes[0]
    ax.set_facecolor(BG)
    labels = ["单层 TV 过滤器\n→ 4 层联合", "单目标 |dp| 过滤器\n→ 4 层联合", "4 层联合 TV 验证\n（同队列样本内）"]
    vals = [17.71, 80.21, 0.0]
    colors = [GOLD, RED, TEAL]
    bars = ax.bar(labels, vals, color=colors, width=0.52)
    for b, v in zip(bars, vals):
        txt = "0.00%" if v == 0 else f"{v:.2f}%"
        ax.text(b.get_x() + b.get_width() / 2, v + 2.2, txt, ha="center",
                va="bottom", fontsize=15, color=INK, fontweight="bold")
    ax.text(1, 74, "154/192", ha="center", va="bottom", fontsize=10.5, color="white")
    ax.set_ylim(0, 100)
    ax.set_title("4 层联合总变差 ≤ 0.01 的违反率", fontsize=14, color=INK,
                 loc="left", pad=12)
    ax.tick_params(axis="x", length=0, labelsize=10.5, colors=INK)
    ax.tick_params(axis="y", colors=GREY, labelsize=9)
    ax.set_ylabel("违反率 %", fontsize=10, color=GREY)
    for s in ("top", "right"):
        ax.spines[s].set_visible(False)
    ax.spines["left"].set_color(GRID)
    ax.spines["bottom"].set_color(GRID)
    ax.grid(axis="y", color=GRID, linewidth=0.8, alpha=0.8)
    ax.set_axisbelow(True)

    ax = axes[1]
    ax.set_facecolor(BG)
    ax.barh([1], [8], color=GRID, height=0.42)
    ax.barh([1], [7.09], color=GOLD, height=0.42)
    ax.barh([0], [8], color=GRID, height=0.42)
    ax.barh([0], [4.37], color=BLUE, height=0.42)
    ax.text(6.48, 1.02, "6.48–7.09 / 8", ha="left", va="center", fontsize=12.5,
            color=INK, fontweight="bold")
    ax.text(4.5, 0.02, "4.37 / 8", ha="left", va="center", fontsize=12.5,
            color=INK, fontweight="bold")
    ax.set_ylim(-0.55, 1.72)
    ax.set_yticks([0, 1])
    ax.set_yticklabels(["TV ≤ 0.05\nreal 核心", "TV ≤ 0.01\n强制核心"], fontsize=10.5, color=INK)
    ax.set_xlim(0, 9)
    ax.set_xticks([0, 4, 8])
    ax.set_xticklabels(["0", "4", "8"], fontsize=9, color=GREY)
    ax.set_title("32 候选池里“动不得”的专家数", fontsize=14, color=INK,
                 loc="left", pad=12)
    ax.tick_params(axis="both", length=0)
    for s in ("top", "right", "left"):
        ax.spines[s].set_visible(False)
    ax.spines["bottom"].set_color(GRID)
    ax.grid(axis="x", color=GRID, linewidth=0.8, alpha=0.8)
    ax.set_axisbelow(True)

    f.suptitle("单层过了，四层一起换仍然会崩", fontsize=17, color=INK,
               fontweight="bold", x=0.02, ha="left", y=1.02)
    f.text(0.02, -0.04,
           "arXiv:2612.28906v1 / OLMoE-1B-7B / 7,419,763 次离线评估；17.71% 为指定 router-score Gumbel 对照臂；80.21% = 154/192，该臂 |dp| 自身违反 42.71%",
           fontsize=9.5, color=GREY, ha="left")
    save(f, "01-routing-violation.png")


# ---------- 03 理论边界对照 ----------
def chart_03():
    f, ax = canvas(13.2, 7.0, (0, 13.2), (0, 7.0))
    ax.text(0.3, 6.62, "路由可行性：三类问题的硬边界", fontsize=18, color=INK,
            fontweight="bold")

    rows = [
        ("路由集合形态", "判定 / 复杂度", "备注"),
        ("因式分解路由 + 任意副本", "精确最大流判据\n多项式时间整数调度", "可行性有精确判据"),
        ("耦合路由（k ≥ 2, C ≥ 2,\n每 token 两条路径, 无副本）",
         "求解 NP-complete\n优于 (C+1)/C 近似亦 NP-hard", "近似比本身也不好求"),
        ("静态固定放置 + 均匀常驻副本", "每 GPU 副本内存下界\nN/(kρmax)·mE", "不随 GPU 数增加而消失"),
    ]
    cols = [0.45, 4.55, 8.65, 12.75]
    y_top = 6.3
    hh = 0.78
    p = FancyBboxPatch((0.25, y_top - hh), 12.7, hh,
                       boxstyle="round,pad=0.02,rounding_size=0.08",
                       linewidth=1.0, edgecolor=GRID, facecolor="#2C3038")
    ax.add_patch(p)
    for j, txt in enumerate(rows[0]):
        ax.text(cols[j], y_top - hh / 2, txt, fontsize=12.5, color="#F8F6F1",
                fontweight="bold", va="center", ha="left")
    y = y_top - hh - 0.14
    row_h = 1.22
    for i, (c1, c2, c3) in enumerate(rows[1:]):
        bottom = y - row_h
        fc = "#FFFFFF" if i % 2 == 0 else "#F1EDE4"
        p = FancyBboxPatch((0.25, bottom), 12.7, row_h,
                           boxstyle="round,pad=0.02,rounding_size=0.08",
                           linewidth=1.0, edgecolor=GRID, facecolor=fc)
        ax.add_patch(p)
        cy = bottom + row_h / 2
        ax.text(cols[0], cy, c1, fontsize=12.0, color=INK, va="center", ha="left",
                linespacing=1.45)
        ax.text(cols[1], cy, c2, fontsize=12.0, color=INK, va="center", ha="left",
                linespacing=1.45)
        ax.text(cols[2], cy, c3, fontsize=11.5, color=INK, va="center", ha="left",
                linespacing=1.45)
        y = bottom - 0.14

    ax.text(0.35, 0.72,
            "边界：理论判据不等同于 OLMoE 推理加速；LP-CE-LS 120 个 trace batch 平均 1.011× 精确验证器，仅算法近似表现",
            fontsize=9.5, color=GREY, ha="left")
    save(f, "03-routing-theory.png")


# ---------- 04 模拟器负载与对照 ----------
def chart_04():
    f, axes = plt.subplots(1, 2, figsize=(12.8, 5.2), facecolor=BG,
                           gridspec_kw={"width_ratios": [1, 1.15]})
    f.subplots_adjust(wspace=0.3)

    ax = axes[0]
    ax.set_facecolor(BG)
    labels = ["4 层 TV ≤ 0.01", "联合链口径"]
    vals = [3.22, 3.16]
    bars = ax.bar(labels, vals, color=[TEAL, BLUE], width=0.46)
    ax.axhline(3.63, color=RED, linewidth=1.6, linestyle="--")
    ax.text(1.42, 3.66, "基线 3.63", ha="right", va="bottom", fontsize=10,
            color=RED, fontweight="bold")
    for b, v in zip(bars, vals):
        ax.text(b.get_x() + b.get_width() / 2, v + 0.04, f"{v:.2f}", ha="center",
                va="bottom", fontsize=14, color=INK, fontweight="bold")
    ax.set_ylim(0, 4.3)
    ax.set_title("峰值/平均负载比 ρ（B = P = 64）", fontsize=14, color=INK, loc="left", pad=12)
    ax.tick_params(axis="x", length=0, labelsize=10.5, colors=INK)
    ax.tick_params(axis="y", colors=GREY, labelsize=9)
    for s in ("top", "right"):
        ax.spines[s].set_visible(False)
    ax.spines["left"].set_color(GRID)
    ax.spines["bottom"].set_color(GRID)
    ax.grid(axis="y", color=GRID, linewidth=0.8, alpha=0.8)
    ax.set_axisbelow(True)

    ax = axes[1]
    ax.set_facecolor(BG)
    groups = ["随机交换对照", "路由分数对照"]
    rho = [2.33, 2.34]
    lat = [158.9, 159.0]
    x = [0, 1]
    bars = ax.bar(x, rho, color=[GREY, GOLD], width=0.44)
    for b, v, l in zip(bars, rho, lat):
        ax.text(b.get_x() + b.get_width() / 2, v + 0.03, f"{v:.2f}", ha="center",
                va="bottom", fontsize=14, color=INK, fontweight="bold")
        ax.text(b.get_x() + b.get_width() / 2, v / 2, f"{l:.1f} µs", ha="center",
                va="center", fontsize=11.5, color="white", fontweight="bold")
    ax.set_xticks(x)
    ax.set_xticklabels(groups, fontsize=10.5, color=INK)
    ax.set_xlim(-0.6, 1.6)
    ax.set_ylim(0, 3.0)
    ax.set_title("容差放宽到 0.05：两组对照几乎重合", fontsize=14, color=INK,
                 loc="left", pad=12)
    ax.tick_params(axis="both", length=0)
    ax.tick_params(axis="y", colors=GREY, labelsize=9)
    for s in ("top", "right", "left"):
        ax.spines[s].set_visible(False)
    ax.spines["bottom"].set_color(GRID)
    ax.grid(axis="y", color=GRID, linewidth=0.8, alpha=0.8)
    ax.set_axisbelow(True)

    f.suptitle("模拟器只是描述性检查，因果还没裁决", fontsize=17, color=INK,
               fontweight="bold", x=0.02, ha="left", y=1.02)
    f.text(0.02, -0.04,
           "arXiv:2612.28906v1 §模拟器；作者明说 descriptive analytical checks, not serving benchmarks",
           fontsize=9.5, color=GREY, ha="left")
    save(f, "04-simulator-gap.png")


chart_01()
chart_03()
chart_04()
print("charts done")
