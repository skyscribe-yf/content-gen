#!/usr/bin/env python3
"""本篇脚本图 4 张（01/02/04/05）。数字来源：arXiv:2612.28503v1（On the Bias of Sparse
Attention Prefilling），2026-12-20 按 arXiv HTML 复核；与 .grill/<slug>-research.md 一致。

- 01-tail-cliff.png      问题后 +256 token：带尾部先验方法 68–78% → 1–34%；PLACE vs 同密度基线
- 02-row-layer-error.png 干预 NLL：问题行 +7.6 / 证据行 +23.7 / 其它行 ≤0.13；0–13 层恢复 22→67
- 04-boundary-map.png    适用条件 / 未测项 / 不能外推（概念示意，不承载数字）
- 05-eval-checklist.png  评测前自查清单（概念示意，不承载数字）
"""
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib import font_manager
from matplotlib.patches import FancyBboxPatch, FancyArrowPatch, Rectangle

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
GREY = "#72747d"
RED = "#B23A2E"
TEAL = "#0E7A6E"
GOLD = "#B87C0E"
BLUE = "#3E5BB6"
GRID = "#DCD8CE"
BG = "#F8F6F1"
MUTED = "#C8C2B6"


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


def clean(ax):
    for s in ("top", "right"):
        ax.spines[s].set_visible(False)
    ax.spines["left"].set_color(GRID)
    ax.spines["bottom"].set_color(GRID)


# ---------- 01 256 token 断崖 + PLACE 对照 ----------
def chart_01():
    f, axes = plt.subplots(1, 2, figsize=(13.2, 5.4), facecolor=BG,
                           gridspec_kw={"width_ratios": [1.12, 1]})
    f.subplots_adjust(wspace=0.30)

    ax = axes[0]
    ax.set_xlim(-0.55, 1.55)
    ax.set_ylim(0, 118)
    ax.set_title("问题后多接 256 个 token：带尾部先验的方法成绩骤降",
                 fontsize=13.5, color=INK, loc="left", pad=12)

    # 柱子从 X 轴起（贴着 X），深色段表示范围的上下限：68–78% 与 1–34%
    for x, lo, hi in [(0, 68, 78), (1, 1, 34)]:
        ax.bar(x, lo, width=0.48, color="#F3DDD8", edgecolor=RED, lw=1.6, zorder=2)
        ax.bar(x, hi - lo, bottom=lo, width=0.48, color="#D98273",
               edgecolor=RED, lw=1.6, zorder=3)
    ax.text(0, 82, "68–78%", ha="center", va="bottom", fontsize=17,
            color=INK, fontweight="bold")
    ax.text(1, 38, "1–34%", ha="center", va="bottom", fontsize=17,
            color=INK, fontweight="bold")
    ax.annotate("", xy=(0.82, 34), xytext=(0.18, 78),
                arrowprops=dict(arrowstyle="-|>", color=RED, lw=2.0,
                                connectionstyle="arc3,rad=-0.25"))
    ax.text(0.5, 106, "dense = 100%", ha="center", fontsize=10.5, color=GREY)
    ax.axhline(100, color=GREY, lw=1.1, ls=(0, (5, 4)), alpha=0.7)
    ax.set_xticks([0, 1])
    ax.set_xticklabels(["问题在末尾", "问题后\n+256 token"], fontsize=11,
                       color=INK)
    ax.tick_params(axis="x", length=0, pad=8)
    ax.tick_params(axis="y", colors=GREY, labelsize=9)
    ax.set_ylabel("相对 dense 准确率（%）", fontsize=10, color=GREY)
    clean(ax)
    ax.axhline(0, color=GRID, lw=1)
    ax.text(0.5, -0.20, "三种带尾部先验的方法：ProxyAttn / MInference / FlexPrefill（kv_retrieval）",
            transform=ax.transAxes, ha="center", va="top", fontsize=9.5, color=GREY)

    ax2 = axes[1]
    groups = ["Qwen2.5-7B", "GLM-4-9B"]
    place = [94, 102]
    base = [68, 92]
    x = [0, 1]
    w = 0.30
    b1 = ax2.bar([i - w / 2 - 0.03 for i in x], place, width=w,
                 color=TEAL, label="PLACE（均值）")
    b2 = ax2.bar([i + w / 2 + 0.03 for i in x], base, width=w,
                 color=MUTED, label="同密度基线最高")
    for b, v in zip(b1, place):
        ax2.text(b.get_x() + b.get_width() / 2, v + 2, f"{v}%", ha="center",
                 va="bottom", fontsize=14, color=INK, fontweight="bold")
    for b, v in zip(b2, base):
        ax2.text(b.get_x() + b.get_width() / 2, v + 2, f"{v}%", ha="center",
                 va="bottom", fontsize=14, color=GREY, fontweight="bold")
    ax2.set_ylim(0, 130)
    ax2.set_xticks(x)
    ax2.set_xticklabels(groups, fontsize=11, color=INK)
    ax2.tick_params(axis="x", length=0)
    ax2.tick_params(axis="y", colors=GREY, labelsize=9)
    ax2.set_ylabel("相对 dense 准确率（%）", fontsize=10, color=GREY)
    ax2.set_title("PLACE 不引用问题位置：问题后有文本时仍接近 dense",
                  fontsize=13, color=INK, loc="left", pad=12)
    clean(ax2)
    ax2.legend(loc="upper left", frameon=False, fontsize=9.5, ncol=1,
               bbox_to_anchor=(0.0, 1.0))
    ax2.text(0.0, -0.19, "同 TTFT：PLACE 96% / 102%，基线最高 91% / 94%",
             transform=ax2.transAxes, fontsize=9.8, color=GREY)

    save(f, "01-tail-cliff.png")


# ---------- 02 行与层的误差定位 ----------
def chart_02():
    f, axes = plt.subplots(1, 2, figsize=(12.8, 5.0), facecolor=BG,
                           gridspec_kw={"width_ratios": [1.25, 1]})
    f.subplots_adjust(wspace=0.32)

    ax = axes[0]
    labels = ["问题行", "证据（key–value）行", "句末 / 问题后 /\n中间 / 随机（64 行）"]
    vals = [7.6, 23.7, 0.13]
    colors = [GOLD, RED, MUTED]
    ypos = [2, 1, 0]
    bars = ax.barh(ypos, vals, color=colors, height=0.46)
    ax.text(7.8, 2, "+7.6 nats", va="center", fontsize=15, color=INK,
            fontweight="bold")
    ax.text(24.2, 1, "+23.7 nats", va="center", fontsize=15, color=INK,
            fontweight="bold")
    ax.text(0.4, 0, "≤0.13 nats", va="center", fontsize=13, color=GREY,
            fontweight="bold")
    ax.set_yticks(ypos)
    ax.set_yticklabels(labels, fontsize=10.5, color=INK)
    ax.set_xlim(0, 33)
    ax.set_ylim(-0.55, 2.55)
    ax.set_xlabel("答案 NLL 涨幅（nats）", fontsize=10, color=GREY)
    ax.tick_params(axis="x", colors=GREY, labelsize=9)
    ax.tick_params(axis="y", length=0)
    ax.set_title("只让 64 行变稀疏（top-8192 keys）：NLL 涨在哪",
                 fontsize=13.2, color=INK, loc="left", pad=12)
    clean(ax)
    ax.axvline(0, color=GRID, lw=1)

    ax2 = axes[1]
    labels2 = ["恢复前", "0–13 层\n问题/证据行\ndense"]
    vals2 = [22, 67]
    bars2 = ax2.bar(labels2, vals2, width=0.50, color=[GREY, TEAL])
    for b, v in zip(bars2, vals2):
        ax2.text(b.get_x() + b.get_width() / 2, v + 2.5, f"{v}", ha="center",
                 va="bottom", fontsize=17, color=INK, fontweight="bold")
    ax2.set_ylim(0, 88)
    ax2.set_xticks([0, 1])
    ax2.set_xticklabels(labels2, fontsize=10.5, color=INK, linespacing=1.4)
    ax2.tick_params(axis="x", length=0)
    ax2.tick_params(axis="y", colors=GREY, labelsize=9)
    ax2.set_ylabel("ProxyAttn 准确率（%）", fontsize=10, color=GREY)
    ax2.set_title("在前半网络把问题/证据行改回 dense",
                  fontsize=13.2, color=INK, loc="left", pad=12)
    clean(ax2)
    ax2.annotate("22 → 67", xy=(1, 67), xytext=(0.5, 78), ha="center",
                 fontsize=12.5, color=RED, fontweight="bold")

    save(f, "02-row-layer-error.png")


# ---------- 04 边界地图（概念示意，无数字） ----------
def chart_04():
    f, ax = canvas(13.0, 6.2)
    ax.text(0.02, 0.97, "边界地图：这项研究能说到哪，不能说到哪",
            fontsize=15.5, color=INK, fontweight="bold", va="top")

    cols = [
        ("测了什么", TEAL, [
            "两个开源长上下文模型\n（十亿参数级）",
            "四个长上下文检索任务",
            "问题后追加文本的对照布局",
            "对问题行、证据行、前半层做干预",
            "GLM 的 dense 在 kv_retrieval\n上本身不合格",
        ]),
        ("还没测什么", GOLD, [
            "更大尺寸模型",
            "真实 agent 里问题在前、\n工具输出在后的顺序",
            "证据落在问题之后的情况",
            "追加文本与原文同类型，末句\n声明为额外阅读材料",
        ]),
        ("不能外推什么", RED, [
            "不能说稀疏注意力全没了",
            "不能把这组数字当成\n所有方法的普遍结果",
            "有些规则只是偏好末尾的 query",
            "PLACE 本身仍是稀疏方法",
        ]),
    ]
    x0 = 0.02
    w = 0.303
    for i, (title, col, items) in enumerate(cols):
        x = x0 + i * (w + 0.02)
        ax.add_patch(FancyBboxPatch((x, 0.10), w, 0.74,
                                    boxstyle="round,pad=0.012,rounding_size=0.02",
                                    fc="#FFFFFF", ec=col, lw=1.8))
        ax.add_patch(FancyBboxPatch((x, 0.78), w, 0.06,
                                    boxstyle="round,pad=0.012,rounding_size=0.02",
                                    fc=col, ec=col))
        ax.text(x + w / 2, 0.81, title, ha="center", va="center",
                fontsize=13, color="#FFFFFF", fontweight="bold")
        y = 0.70
        for it in items:
            lines = it.split("\n")
            ax.text(x + 0.022, y, "·", fontsize=12, color=col, va="top")
            for j, ln in enumerate(lines):
                ax.text(x + 0.050, y, ln, fontsize=9.6, color=INK, va="top")
                y -= 0.040
            y -= 0.038

    ax.text(0.03, 0.035,
            "结论只在“问题位于末尾”的评测里成立：不能顺着标题推出“稀疏注意力机制全没用”。",
            fontsize=11.2, color=INK)
    save(f, "04-boundary-map.png")


# ---------- 05 评测前自查清单（概念示意，无数字） ----------
def chart_05():
    f, ax = canvas(13.0, 6.0)
    ax.text(0.03, 0.96, "看稀疏预填充评测，先问三件事",
            fontsize=15.5, color=INK, fontweight="bold", va="top")

    items = [
        ("①", "问题放在哪？", TEAL,
         "问题在末尾，还是末尾后面还跟着文本？\n评测有没有把“问题在最后”当成默认布局？"),
        ("②", "比的是哪种口径？", BLUE,
         "同密度：每行留同样多的 token\n同 TTFT：首 token 延迟一样\n两者不是同一笔账，要分开比。"),
        ("③", "追加文本试过没有？", GOLD,
         "把问题提前、后面继续接材料，成绩掉多少？\n真实对话里，问题常常在工具输出与检索材料之前。"),
    ]
    y = 0.80
    for num, title, col, body in items:
        ax.add_patch(FancyBboxPatch((0.03, y - 0.195), 0.94, 0.195,
                                    boxstyle="round,pad=0.012,rounding_size=0.02",
                                    fc="#FFFFFF", ec=col, lw=1.7))
        ax.add_patch(FancyBboxPatch((0.03, y - 0.195), 0.012, 0.195,
                                    boxstyle="square,pad=0", fc=col, ec=col))
        ax.text(0.065, y - 0.045, num, fontsize=18, color=col,
                fontweight="bold", va="top")
        ax.text(0.12, y - 0.035, title, fontsize=13, color=INK,
                fontweight="bold", va="top")
        ax.text(0.33, y - 0.052, body, fontsize=10.5, color=GREY, va="top",
                linespacing=1.42)
        y -= 0.22

    ax.text(0.035, 0.035,
            "比较不同稀疏方法之前，先把问题位置、预算密度与速度口径统一，再谈谁更好。",
            fontsize=11.2, color=INK)
    save(f, "05-eval-checklist.png")


if __name__ == "__main__":
    import os
    os.chdir(os.path.dirname(os.path.abspath(__file__)))
    chart_01()
    chart_02()
    chart_04()
    chart_05()
    print("done")
