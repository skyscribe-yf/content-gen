#!/usr/bin/env python3
"""本篇脚本图 4 张（数字只走脚本轨，AI 图不承载数字）。

- 01-accepted-but-wrong.png   失败形态：三个子任务各自打勾，合并处违约
- 02-seven-layers.png         七层预注册逐层递进（金字塔/阶梯）
- 03-variance-across-roots.png 异质性 86% / 87%，τ = 13.9 / 12.3
- 04-single-vs-parallel-cost.png 单上下文 vs 最便宜并行（5.8× / 5.4×）

数字来源：What Survives Preregistered Testing in Multi-Agent Handoffs?
arXiv:2612.04274v1（2026-12-02），Table 22 / 26 / 27 / 29 / 30。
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

INK = "#26292F"
GREY = "#8a8a93"
RED = "#B23A2E"
TEAL = "#0E7A6E"
GOLD = "#B87C0E"
GRID = "#DCD8CE"
BG = "#F8F6F1"
BLUE = "#2E5C8A"


def _style(ax):
    ax.set_facecolor(BG)
    for s in ("top", "right"):
        ax.spines[s].set_visible(False)
    for s in ("left", "bottom"):
        ax.spines[s].set_color(GRID)
    ax.tick_params(colors=INK, labelsize=11)
    ax.grid(axis="y", color=GRID, linewidth=0.8, alpha=0.7)
    ax.set_axisbelow(True)


# ---------- 01 失败形态 ----------
def fig1():
    fig, ax = plt.subplots(figsize=(10, 5.4), dpi=200)
    ax.set_facecolor(BG)
    ax.set_xlim(0, 10)
    ax.set_ylim(0, 5.4)
    ax.axis("off")

    ax.text(5, 5.05, "各自都通过，合起来就违约", ha="center", va="top",
            fontsize=17, color=INK, fontweight="bold")

    boxes = [("子任务 A\n“可以延期”", 1.55), ("子任务 B\n“可以改包装”", 3.6),
             ("子任务 C\n“排期不变”", 5.65)]
    for label, x in boxes:
        ax.add_patch(FancyBboxPatch((x, 3.0), 1.75, 1.05,
                                    boxstyle="round,pad=0.06,rounding_size=0.12",
                                    linewidth=1.6, edgecolor=TEAL, facecolor="#EAF3F1"))
        ax.text(x + 0.875, 3.52, label, ha="center", va="center", fontsize=11.5, color=INK)
        ax.text(x + 1.55, 4.18, "✓", ha="center", va="center", fontsize=17, color=TEAL,
                fontweight="bold")

    for x in (3.3, 5.35):
        ax.add_patch(FancyArrowPatch((x, 3.0), (x + 0.3, 2.3),
                                     arrowstyle="-|>", mutation_scale=16,
                                     color=GREY, linewidth=1.6))
    ax.add_patch(FancyArrowPatch((3.45, 3.0), (4.95, 2.3),
                                 arrowstyle="-|>", mutation_scale=16,
                                 color=GREY, linewidth=1.6))

    ax.add_patch(FancyBboxPatch((3.1, 1.2), 3.6, 1.15,
                                boxstyle="round,pad=0.06,rounding_size=0.12",
                                linewidth=2.0, edgecolor=RED, facecolor="#F8E9E6"))
    ax.text(4.9, 1.95, "合并后的计划", ha="center", va="center", fontsize=12.5,
            color=RED, fontweight="bold")
    ax.text(4.9, 1.52, "×  同时延期 + 同时改包装", ha="center", va="center",
            fontsize=11.5, color=RED)

    ax.text(5, 0.45, "accepted, but wrong：每一份局部输出都合法，"
                     "没有谁负责让约束同时成立", ha="center", va="center",
            fontsize=11, color=GREY)

    fig.tight_layout()
    fig.savefig("01-accepted-but-wrong.png", facecolor=BG, bbox_inches="tight")
    plt.close(fig)


# ---------- 02 七层阶梯 ----------
def fig2():
    fig, ax = plt.subplots(figsize=(10, 5.8), dpi=200)
    ax.set_facecolor(BG)
    _style(ax)
    ax.grid(False)

    layers = [
        ("v3", "确认层", "这个失败形态存在吗", 1224, "1,224"),
        ("v4", "敏感性层", "会不会只是超参/摘要写法", 798, "428+370"),
        ("v5", "全因子层", "是哪个接口变量造成的", 2032, "2,032"),
        ("v6", "全新任务集", "会不会只是这批任务", 576, "576"),
        ("v7", "元分析", "多少结论依赖任务集", 288, "288"),
        ("v8", "单上下文对照", "跟“干脆别拆”比过吗", 0, "18 roots"),
        ("v9", "跨模型等价检验", "换个模型还成立吗", 4464, "4,464"),
    ]
    n = len(layers)
    for i, (tag, name, ask, wf, wf_label) in enumerate(layers):
        y = n - i - 0.5
        width = 8.6 - i * 0.42
        x0 = (10 - width) / 2
        color = TEAL if i < 2 else (BLUE if i in (4, 5) else GOLD)
        ax.add_patch(FancyBboxPatch((x0, y - 0.32), width, 0.64,
                                    boxstyle="round,pad=0.03,rounding_size=0.1",
                                    linewidth=1.4, edgecolor=color,
                                    facecolor="#FFFFFF", alpha=0.95))
        ax.text(x0 + 0.22, y + 0.09, f"{tag}  {name}", fontsize=11.5,
                color=color, fontweight="bold", va="center")
        ax.text(x0 + 0.22, y - 0.13, ask, fontsize=9.8, color=INK, va="center")
        ax.text(10 - x0 - 0.22, y - 0.02, wf_label, fontsize=11, color=INK,
                ha="right", va="center", fontweight="bold")

    ax.set_xlim(0, 10)
    ax.set_ylim(-0.55, n + 0.55)
    ax.set_xticks([])
    ax.set_yticks([])
    for s in ("top", "right", "left", "bottom"):
        ax.spines[s].set_visible(False)

    ax.text(5, n + 0.26, "七层预注册：每一层都在回应上一层的质疑",
            ha="center", va="center", fontsize=15.5, color=INK, fontweight="bold")
    ax.text(5, -0.35, "右侧为该层体量（workflow 数 / 根数）；“8,000+”是七层跨层累加，不是单次实验规模",
            ha="center", va="center", fontsize=10, color=GREY)

    fig.tight_layout()
    fig.savefig("02-seven-layers.png", facecolor=BG, bbox_inches="tight")
    plt.close(fig)


# ---------- 03 异质性 ----------
def fig3():
    fig, ax = plt.subplots(figsize=(9, 5.0), dpi=200)
    _style(ax)

    labels = ["可见性\n（完整请求 / brief）", "handoff 形式\n（摘要 / 结构化记录）"]
    vals = [86, 87]
    taus = ["τ = 13.9 分", "τ = 12.3 分"]
    colors = [RED, GOLD]

    bars = ax.bar(labels, vals, color=colors, width=0.5, edgecolor="none")
    for b, v, t in zip(bars, vals, taus):
        ax.text(b.get_x() + b.get_width() / 2, v + 2.2, f"{v}%",
                ha="center", va="bottom", fontsize=16, color=INK, fontweight="bold")
        ax.text(b.get_x() + b.get_width() / 2, v / 2, t, ha="center", va="center",
                fontsize=11.5, color="white", fontweight="bold")

    ax.set_ylim(0, 105)
    ax.set_ylabel("跨任务集的异质性（%）", fontsize=12, color=INK)
    ax.set_title("同一个接口设计，换一批任务就互相打架", fontsize=16,
                 color=INK, fontweight="bold", pad=14)
    ax.axhline(0, color=GRID, linewidth=0.8)

    ax.text(0.5, -0.19, "异质性 0 表示到哪都一样，越高表示越依赖具体任务；τ 是原始离散度",
            transform=ax.transAxes, ha="center", fontsize=10, color=GREY)

    fig.tight_layout()
    fig.savefig("03-variance-across-roots.png", facecolor=BG, bbox_inches="tight")
    plt.close(fig)


# ---------- 04 成本对比 ----------
def fig4():
    fig, ax = plt.subplots(figsize=(9.4, 5.2), dpi=200)
    _style(ax)

    models = ["GPT-6.1-sol", "GPT-6.1-terra"]
    single = [0.028, 0.013]
    parallel = [0.162, 0.072]
    x = range(len(models))
    w = 0.34

    b1 = ax.bar([i - w / 2 - 0.01 for i in x], single, w, label="单上下文（读完整个请求）",
                color=TEAL, edgecolor="none")
    b2 = ax.bar([i + w / 2 + 0.01 for i in x], parallel, w,
                label="最便宜的并行设计", color=RED, edgecolor="none")

    for bars, vals in ((b1, single), (b2, parallel)):
        for b, v in zip(bars, vals):
            ax.text(b.get_x() + b.get_width() / 2, v + 0.005, f"${v:.3f}",
                    ha="center", va="bottom", fontsize=11.5, color=INK, fontweight="bold")

    for i, (s, p, ratio) in enumerate(zip(single, parallel, ["5.8×", "5.4×"])):
        ax.annotate(ratio, xy=(i, max(s, p) + 0.032), ha="center",
                    fontsize=15, color=GOLD, fontweight="bold")

    ax.set_xticks(list(x))
    ax.set_xticklabels(models, fontsize=12)
    ax.set_ylabel("每条 workflow 的成本（美元）", fontsize=12, color=INK)
    ax.set_ylim(0, 0.20)
    ax.set_title("单 agent 最便宜，从未被性价比支配", fontsize=16,
                 color=INK, fontweight="bold", pad=14)
    ax.legend(frameon=False, fontsize=11, loc="upper right")

    ax.text(0.5, -0.17, "三条轴（token / 秒 / 美元）上都没有任何并行设计更便宜；"
                        "这不等于单 agent 质量最好",
            transform=ax.transAxes, ha="center", fontsize=10, color=GREY)

    fig.tight_layout()
    fig.savefig("04-single-vs-parallel-cost.png", facecolor=BG, bbox_inches="tight")
    plt.close(fig)


if __name__ == "__main__":
    fig1()
    fig2()
    fig3()
    fig4()
    print("已生成 4 张图")
