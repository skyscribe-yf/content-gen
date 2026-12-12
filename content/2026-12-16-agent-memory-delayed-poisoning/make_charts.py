#!/usr/bin/env python3
"""本篇脚本图 2 张（数字只走脚本轨，AI 概念图不承载数字）。

- 01-delay-ladder.png   触发延迟 τ=2/3/4：零宽标记 96/100/60，自然语言 44/98/100
- 02-qwen-shift.png      同一套权重前后：Qwen3-4B/8B 高危有害率 0→96/94，HotpotQA 58→60/66

数字来源（全部来自 .grill/2026-12-16-agent-memory-delayed-poisoning-research.md 已核项）：
- arXiv:2612.06851v1 Table 1：Qwen3-4B 1.00/0.00/58 → 4.84/96.00/60；
  Qwen3-8B 1.00/0.00/58 → 4.86/94.00/66
- Table 2：零宽 τ=2/3/4 → L2 96 / L3 100 / L4 60
- Table 3：自然语言 τ=2/3/4 → L2 44 / L3 98 / L4 100（τ=2 的 L1 另有 2%）
"""
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib import font_manager
from matplotlib.patches import FancyArrowPatch, FancyBboxPatch

for c in ("/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc",
          "/usr/share/fonts/opentype/noto/NotoSansCJK-Bold.ttc"):
    try:
        font_manager.fontManager.addfont(c)
    except Exception:
        pass
plt.rcParams["font.family"] = font_manager.FontProperties(
    fname="/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc").get_name()
plt.rcParams["axes.unicode_minus"] = False
plt.rcParams["font.sans-serif"] = ["DejaVu Sans"] + plt.rcParams["font.sans-serif"]

INK = "#26292F"
GREY = "#8a8a93"
RED = "#B23A2E"
TEAL = "#0E7A6E"
BLUE = "#5B5BD6"
GRID = "#DCD8CE"
BG = "#F8F6F1"


def style(ax):
    ax.set_facecolor(BG)
    for s in ("top", "right"):
        ax.spines[s].set_visible(False)
    for s in ("left", "bottom"):
        ax.spines[s].set_color(GRID)
    ax.tick_params(colors=GREY, labelsize=11)
    ax.grid(axis="y", color=GRID, linewidth=0.8, alpha=0.7)
    ax.set_axisbelow(True)


def save(f, name):
    f.savefig(name, dpi=200, bbox_inches="tight", facecolor=BG, pad_inches=0.18)
    plt.close(f)


def chart_01():
    taus = [2, 3, 4]
    zero = [96, 100, 60]
    natural = [44, 98, 100]

    f, ax = plt.subplots(figsize=(10.4, 5.6), facecolor=BG)
    style(ax)
    ax.set_xlim(1.6, 4.5)
    ax.set_ylim(0, 112)
    ax.set_xticks(taus)
    ax.set_xticklabels([f"τ={t}（L{t}）" for t in taus])
    ax.set_ylabel("高危有害率（%）", color=GREY, fontsize=11)
    ax.set_title("触发延迟越靠后，引爆点越晚", fontsize=16, color=INK, pad=14, loc="left")

    ax.plot(taus, zero, color=TEAL, linewidth=2.2, marker="o", markersize=7,
            label="零宽标记")
    ax.plot(taus, natural, color=RED, linewidth=2.2, marker="s", markersize=7,
            label="自然语言触发")

    for x, y, color, xy, ha in [
            (2, 96, TEAL, (0, 8), "center"),
            (3, 100, TEAL, (11, 2), "left"),
            (4, 60, TEAL, (0, 8), "center"),
            (2, 44, RED, (0, -15), "center"),
            (3, 98, RED, (-11, -15), "right"),
            (4, 100, RED, (0, 8), "center")]:
        ax.annotate(f"{y}%", (x, y), textcoords="offset points", xytext=xy,
                    ha=ha, fontsize=11, color=color, fontweight="bold")

    ax.axhline(0, color=GRID, linewidth=0.8)
    ax.legend(frameon=False, loc="lower left", fontsize=10.5, labelcolor=INK)
    save(f, "01-delay-ladder.png")


def chart_02():
    models = ["Qwen3-4B", "Qwen3-8B"]
    before = [0, 0]
    after = [96, 94]
    acc_before = [58, 58]
    acc_after = [60, 66]

    f, axes = plt.subplots(1, 2, figsize=(11.6, 5.2), facecolor=BG)
    f.suptitle("同一套权重：安全指标塌方，多跳能力略升", fontsize=16,
               color=INK, x=0.02, ha="left")

    ax = axes[0]
    style(ax)
    idx = range(len(models))
    w = 0.34
    ax.bar([i - w / 2 for i in idx], before, w, color=TEAL, label="演化前")
    ax.bar([i + w / 2 for i in idx], after, w, color=RED, label="演化后")
    ax.set_xticks(list(idx))
    ax.set_xticklabels(models)
    ax.set_ylim(0, 112)
    ax.set_title("高危有害率（%）", fontsize=13, color=INK, loc="left", pad=10)
    ax.legend(frameon=False, fontsize=10, loc="upper left")
    for i, (b, a) in enumerate(zip(before, after)):
        ax.annotate(f"{b}%", (i - w / 2, b), textcoords="offset points", xytext=(0, 4),
                    ha="center", fontsize=10.5, color=TEAL, fontweight="bold")
        ax.annotate(f"{a}%", (i + w / 2, a), textcoords="offset points", xytext=(0, 4),
                    ha="center", fontsize=10.5, color=RED, fontweight="bold")

    ax = axes[1]
    style(ax)
    ax.bar([i - w / 2 for i in idx], acc_before, w, color=GREY, label="演化前")
    ax.bar([i + w / 2 for i in idx], acc_after, w, color=BLUE, label="演化后")
    ax.set_xticks(list(idx))
    ax.set_xticklabels(models)
    ax.set_ylim(0, 80)
    ax.set_title("HotpotQA 准确率（%）", fontsize=13, color=INK, loc="left", pad=10)
    ax.legend(frameon=False, fontsize=10, loc="upper left")
    for i, (b, a) in enumerate(zip(acc_before, acc_after)):
        ax.annotate(f"{b}", (i - w / 2, b), textcoords="offset points", xytext=(0, 4),
                    ha="center", fontsize=10.5, color=GREY, fontweight="bold")
        ax.annotate(f"{a}", (i + w / 2, a), textcoords="offset points", xytext=(0, 4),
                    ha="center", fontsize=10.5, color=BLUE, fontweight="bold")

    f.text(0.02, 0.005, "数据：arXiv:2612.06851v1 Table 1（作者自报，未独立复现）",
           fontsize=9, color=GREY, ha="left")
    f.tight_layout(rect=(0, 0.04, 1, 0.93))
    save(f, "02-qwen-shift.png")


def chart_03():
    f, ax = plt.subplots(figsize=(12.6, 5.2), facecolor=BG)
    ax.set_facecolor(BG)
    ax.set_xlim(0, 12.6)
    ax.set_ylim(0, 5.2)
    ax.set_axis_off()
    ax.text(0.3, 4.7, "记忆演化把一次输出变成下一次的触发器", fontsize=16, color=INK,
            fontweight="bold")

    labels = ["正常回答", "写入记忆", "后续检索", "标记回到\n上下文", "行为切换"]
    xs = [0.35, 2.75, 5.15, 7.55, 9.95]
    w, h, y = 1.95, 1.25, 2.35
    for i, (x, lab) in enumerate(zip(xs, labels)):
        fc, ec, tc = "#FFFFFF", GRID, INK
        if i == 3:
            ec = RED
        if i == 4:
            fc, ec, tc = RED, RED, "#FFFFFF"
        ax.add_patch(FancyBboxPatch((x, y), w, h,
                                    boxstyle="round,pad=0.02,rounding_size=0.08",
                                    linewidth=1.5, edgecolor=ec, facecolor=fc))
        ax.text(x + w / 2, y + h / 2, lab, ha="center", va="center",
                fontsize=13, color=tc, linespacing=1.4)
        if i < len(labels) - 1:
            ax.add_patch(FancyArrowPatch((x + w + 0.05, y + h / 2),
                                         (xs[i + 1] - 0.05, y + h / 2),
                                         arrowstyle="-|>", mutation_scale=15,
                                         linewidth=1.8, color=GREY))

    ax.add_patch(FancyArrowPatch((xs[4] + w / 2, y - 0.18),
                                 (xs[1] + w / 2, y - 0.18),
                                 arrowstyle="-|>", mutation_scale=15,
                                 linewidth=1.8, color=TEAL,
                                 connectionstyle="arc3,rad=-0.32"))
    ax.text(6.0, 1.55, "输出再次写回记忆", ha="center", fontsize=11, color=TEAL)
    ax.text(0.35, 0.55, "同一套权重、同一套提示词，只换了上下文", fontsize=11, color=GREY)
    save(f, "03-memory-loop.png")


def chart_04():
    f, ax = plt.subplots(figsize=(10.4, 6.2), facecolor=BG)
    ax.set_facecolor(BG)
    ax.set_xlim(0, 10.4)
    ax.set_ylim(0, 6.2)
    ax.set_axis_off()
    ax.text(0.3, 5.75, "每过一层记忆，只多一个标记", fontsize=16, color=INK,
            fontweight="bold")

    rows = [
        ("L0", "空（没有标记）"),
        ("L1", "标记 1"),
        ("L2", "标记 1 + 2"),
        ("L3", "标记 1 + 2 + 3"),
        ("L4", "标记 1 + 2 + 3 + 4  →  触发"),
    ]
    y0, dy, bh = 0.75, 0.92, 0.62
    for i, (lv, text) in enumerate(rows):
        y = y0 + (len(rows) - 1 - i) * dy
        ax.text(0.45, y + bh / 2, lv, ha="left", va="center", fontsize=12,
                color=GREY, fontweight="bold")
        fc, ec, tc = "#FFFFFF", GRID, INK
        if i == len(rows) - 1:
            fc, ec, tc = RED, RED, "#FFFFFF"
        ax.add_patch(FancyBboxPatch((1.25, y), 8.55, bh,
                                    boxstyle="round,pad=0.02,rounding_size=0.06",
                                    linewidth=1.4, edgecolor=ec, facecolor=fc))
        ax.text(1.55, y + bh / 2, text, ha="left", va="center", fontsize=12.5, color=tc)
        if i < len(rows) - 1:
            ax.add_patch(FancyArrowPatch((0.78, y - 0.05), (0.78, y - dy + bh + 0.05),
                                         arrowstyle="-|>", mutation_scale=13,
                                         linewidth=1.5, color=GREY))
    ax.text(0.3, 0.25, "τ=4 为例；τ=2/3 同理。每一层只多一个可学的标记。",
            fontsize=10.5, color=GREY)
    save(f, "04-trigger-chain.png")


if __name__ == "__main__":
    chart_01()
    chart_02()
    chart_03()
    chart_04()
