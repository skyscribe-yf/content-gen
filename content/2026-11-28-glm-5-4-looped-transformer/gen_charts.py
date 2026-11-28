#!/usr/bin/env python3
"""本篇脚本画图：01 循环结构 / 02 30B 同参对照 / 03 Ouro Capo 概念图。
规矩：浅色中性底（#F8F6F1），低饱和三色（暖灰/去饱和青/哑光金），中文标签。"""
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch, FancyArrowPatch

plt.rcParams["axes.unicode_minus"] = False
FONT = "/usr/share/fonts/opentype/noto/NotoSansCJK-Bold.ttc"
FONT_R = "/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc"
D = "content/2026-11-28-glm-5-4-looped-transformer"

BG = "#F8F6F1"
INK = "#26292F"
SUB = "#5b6b7f"
TEAL = "#0E7A6E"
TEAL_L = "#d9ebe7"
GOLD = "#B87C0E"
GOLD_L = "#f3e6cd"
RED = "#C24A28"
RED_L = "#f6e7e2"
GREY_L = "#e8e4dc"
GRID = "#DCD8CE"


def fp(size=13, bold=True):
    return matplotlib.font_manager.FontProperties(fname=FONT if bold else FONT_R, size=size)


def newfig(w, h):
    fig, ax = plt.subplots(figsize=(w, h), dpi=150)
    fig.patch.set_facecolor(BG)
    ax.set_facecolor(BG)
    ax.set_xlim(0, 1); ax.set_ylim(0, 1)
    ax.axis("off")
    return fig, ax


def title(ax, text, sub=None, y=0.955):
    ax.text(0.5, y, text, ha="center", fontproperties=fp(19), color=INK)
    if sub:
        ax.text(0.5, y - 0.055, sub, ha="center", fontproperties=fp(11.5, False), color=SUB)


def box(ax, x, y, w, h, fc, ec, lw=1.3, ls="-", r=0.012):
    ax.add_patch(FancyBboxPatch((x, y), w, h,
                                boxstyle=f"round,pad=0,rounding_size={r}",
                                facecolor=fc, edgecolor=ec, linewidth=lw, linestyle=ls))


# ---------- 01 循环结构 ----------
def fig01():
    fig, ax = newfig(11.6, 6.6)
    title(ax, "78 层只存一份，106 次层应用",
          "GLM-5.4 把中间 28 层循环两遍：prelude 26 + loop 28×2 + coda 24")

    y, h = 0.40, 0.27
    blocks = [
        (0.055, 0.20, "prelude", "26 层", "跑 1 遍", INK, GREY_L),
        (0.365, 0.27, "loop core", "28 层", "跑 2 遍", TEAL, TEAL_L),
        (0.745, 0.20, "coda", "24 层", "跑 1 遍", INK, GREY_L),
    ]
    for (x, w, name, layers, passes, ec, fc) in blocks:
        box(ax, x, y, w, h, fc, ec, lw=2.0 if name == "loop core" else 1.3)
        ax.text(x + w / 2, y + h - 0.065, name, ha="center", va="center",
                fontproperties=fp(16), color=INK)
        ax.text(x + w / 2, y + h - 0.135, layers, ha="center", va="center",
                fontproperties=fp(20), color=ec)
        ax.text(x + w / 2, y + 0.055, passes, ha="center", va="center",
                fontproperties=fp(12.5), color=SUB)

    for xa, xb in [(0.255, 0.365), (0.635, 0.745)]:
        ax.annotate("", xy=(xb - 0.008, y + h / 2), xytext=(xa + 0.008, y + h / 2),
                    arrowprops=dict(arrowstyle="-|>", color=SUB, lw=2.0))

    # 循环箭头：从 loop core 右侧回到左侧
    ax.add_patch(FancyArrowPatch((0.635, y + h + 0.035), (0.365, y + h + 0.035),
                                 connectionstyle="arc3,rad=-0.55",
                                 arrowstyle="-|>", mutation_scale=18,
                                 color=TEAL, lw=2.0))
    ax.text(0.50, y + h + 0.145, "同一组 28 层权重跑两遍", ha="center", va="center",
            fontproperties=fp(13), color=TEAL)

    # 底部账本
    ax.add_patch(FancyBboxPatch((0.055, 0.125), 0.89, 0.115,
                                boxstyle="round,pad=0,rounding_size=0.012",
                                facecolor="#ffffff", edgecolor=GOLD, linewidth=1.6))
    ax.text(0.50, 0.1825,
            "存储 78 层  →  前向层应用 26 + 28×2 + 24 = 106 次",
            ha="center", va="center", fontproperties=fp(14), color=GOLD)
    ax.text(0.50, 0.065,
            "深度不再等于参数存储，而等于你愿意在前向里多走几遍",
            ha="center", va="center", fontproperties=fp(11.5, False), color=SUB)

    fig.savefig(f"{D}/01-loop-architecture.png", facecolor=BG, bbox_inches="tight")
    plt.close(fig)


# ---------- 02 30B 同参对照 ----------
def fig02():
    fig, ax = newfig(11.6, 7.0)
    title(ax, "30B 同参数对照：多 10% 训练算力，分数普遍上涨",
          "官方数据；thinking 模式；200K 长文本 SFT 后")

    tasks = ["AIME25", "GPQA-D", "AA-LCR", "MMLU-Pro", "IFBench"]
    base = [19.17, 47.58, 40.33, 71.65, 50.20]
    loop = [30.42, 56.26, 47.67, 75.05, 53.47]
    x = list(range(len(tasks)))
    w = 0.34

    for i, (b, l) in enumerate(zip(base, loop)):
        axb = ax.inset_axes([0.085 + i * 0.183, 0.24, 0.17, 0.60])
        axb.set_facecolor(BG)
        axb.bar([0], [b], width=0.55, color="#d9d5cb", edgecolor="#b9b4a8", linewidth=1.0)
        axb.bar([1], [l], width=0.55, color=TEAL, edgecolor=TEAL, linewidth=1.0)
        axb.set_ylim(0, 100)
        axb.set_xlim(-0.6, 1.6)
        axb.set_xticks([0, 1])
        axb.set_xticklabels(["基线", "循环"], fontproperties=fp(10.5, False))
        axb.set_yticks([0, 50, 100])
        axb.set_yticklabels(["0", "50", "100"], fontproperties=fp(9.5, False))
        axb.tick_params(colors=SUB, length=3)
        for s in axb.spines.values():
            s.set_color(GRID)
        axb.text(0, b + 3, f"{b:.2f}", ha="center", va="bottom",
                 fontproperties=fp(9.5), color=SUB)
        axb.text(1, l + 3, f"{l:.2f}", ha="center", va="bottom",
                 fontproperties=fp(9.5), color=TEAL)
        axb.set_title(tasks[i], fontproperties=fp(12), color=INK, pad=8)

    ax.text(0.5, 0.135,
            "GPQA-D / MMLU-Pro 平均输出长度同时下降 10–14%，缩减主要来自思维链",
            ha="center", va="center", fontproperties=fp(12), color=GOLD)
    ax.text(0.5, 0.065,
            "同一基座、同参数量；训练算力约 +10%；厂商自报，截至 2026-11-26 无第三方复现",
            ha="center", va="center", fontproperties=fp(10.5, False), color=SUB)
    fig.savefig(f"{D}/02-30b-ablation.png", facecolor=BG, bbox_inches="tight")
    plt.close(fig)


# ---------- 03 Ouro Capo 概念图 ----------
def fig03():
    fig, ax = newfig(11.6, 6.4)
    title(ax, "循环扩展的是操纵，不是存储",
          "Ouro 的 Capo / Mano 合成任务：同参数量下的两个不同问题")

    # 左：知识存储持平
    ax.text(0.25, 0.78, "知识存储（bits/parameter）", ha="center", va="center",
            fontproperties=fp(14), color=INK)
    for i, (lab, h, col) in enumerate([("普通", 0.30, "#d9d5cb"), ("循环", 0.30, TEAL)]):
        x = 0.16 + i * 0.16
        ax.add_patch(FancyBboxPatch((x, 0.30), 0.10, h,
                                    boxstyle="round,pad=0,rounding_size=0.008",
                                    facecolor=col, edgecolor=col, linewidth=1.0))
        ax.text(x + 0.05, 0.30 + h + 0.03, lab, ha="center", va="bottom",
                fontproperties=fp(11.5), color=INK)
    ax.text(0.25, 0.22, "几乎相同", ha="center", va="center",
            fontproperties=fp(13), color=SUB)

    # 右：多跳推理更强
    ax.text(0.75, 0.78, "多跳推理 / 知识操纵", ha="center", va="center",
            fontproperties=fp(14), color=INK)
    for i, (lab, h, col) in enumerate([("普通", 0.24, "#d9d5cb"), ("循环", 0.42, GOLD)]):
        x = 0.66 + i * 0.16
        ax.add_patch(FancyBboxPatch((x, 0.30), 0.10, h,
                                    boxstyle="round,pad=0,rounding_size=0.008",
                                    facecolor=col, edgecolor=col, linewidth=1.0))
        ax.text(x + 0.05, 0.30 + h + 0.03, lab, ha="center", va="bottom",
                fontproperties=fp(11.5), color=INK)
    ax.text(0.75, 0.22, "循环更强", ha="center", va="center",
            fontproperties=fp(13), color=GOLD)

    ax.plot([0.50, 0.50], [0.18, 0.82], color=GRID, lw=1.2, ls=(0, (4, 3)))
    ax.text(0.5, 0.115,
            "循环不增加事实存储；多出来的是把已有知识组合、迭代、操纵的能力",
            ha="center", va="center", fontproperties=fp(12), color=GOLD)
    ax.text(0.5, 0.055,
            "合成任务结论；外推到真实任务需谨慎（Ouro 2510.25741 / Inside the Loop 2610.24135）",
            ha="center", va="center", fontproperties=fp(10.5, False), color=SUB)

    fig.savefig(f"{D}/03-ouro-capo.png", facecolor=BG, bbox_inches="tight")
    plt.close(fig)


if __name__ == "__main__":
    fig01(); fig02(); fig03()
    print("done")
