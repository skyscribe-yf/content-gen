#!/usr/bin/env python3
"""本篇脚本图 4 张。数字来源：.grill/kv-evidence-chain-research.md 已核项。

- 01-retention-vs-f1.png   同一笔 512 token 预算：逐头挑 vs 共享挑链
- 02-chain-completeness.png 10 环链 × 90% → 0.35（解释性模型）
- 03-authority-reversal.png 2,055/7,200 + 91/97/100 修复阶梯
- 04-compression-units.png  保留单位从 token 上移到块/链/权限
"""
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib import font_manager
from matplotlib.patches import FancyBboxPatch, FancyArrowPatch, Rectangle, Circle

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


def box(ax, x, y, w, h, text, fc="#FFFFFF", ec=GRID, fs=12, tc=INK, bold=False, lw=1.2):
    p = FancyBboxPatch((x, y), w, h, boxstyle="round,pad=0.015,rounding_size=0.08",
                       linewidth=lw, edgecolor=ec, facecolor=fc)
    ax.add_patch(p)
    ax.text(x + w / 2, y + h / 2, text, ha="center", va="center",
            fontsize=fs, color=tc, fontweight="bold" if bold else "normal", linespacing=1.45)


def arrow(ax, x1, y1, x2, y2, color=GREY, lw=1.8, style="-|>"):
    ax.add_patch(FancyArrowPatch((x1, y1), (x2, y2), arrowstyle=style,
                                 mutation_scale=16, linewidth=lw, color=color))


def save(f, name):
    f.savefig(name, dpi=200, bbox_inches="tight", facecolor=BG, pad_inches=0.18)
    plt.close(f)


# ---------- 01 保留率 vs F1 ----------
def chart_01():
    f, axes = plt.subplots(1, 2, figsize=(12.2, 5.2), facecolor=BG)
    f.subplots_adjust(wspace=0.32)
    methods = ["逐头独立挑 token", "全层共享挑链"]
    ret = [90.5, 65.1]
    f1 = [14.3, 34.0]
    colors = [RED, TEAL]

    ax = axes[0]
    ax.set_facecolor(BG)
    bars = ax.barh(methods, ret, color=colors, height=0.5)
    ax.invert_yaxis()
    for b, v in zip(bars, ret):
        ax.text(v - 2.0, b.get_y() + b.get_height() / 2, f"{v:.1f}%",
                va="center", ha="right", fontsize=14, color="white", fontweight="bold")
    ax.set_xlim(0, 100)
    ax.set_title("关键 token 保留率", fontsize=14, color=INK, loc="left", pad=12)
    ax.tick_params(axis="y", length=0, labelsize=11.5, colors=INK)
    ax.tick_params(axis="x", colors=GREY, labelsize=9)
    for s in ("top", "right", "left"):
        ax.spines[s].set_visible(False)
    ax.spines["bottom"].set_color(GRID)
    ax.grid(axis="x", color=GRID, linewidth=0.8, alpha=0.8)
    ax.set_axisbelow(True)

    ax = axes[1]
    ax.set_facecolor(BG)
    bars = ax.barh(methods, f1, color=colors, height=0.5)
    ax.invert_yaxis()
    for b, v in zip(bars, f1):
        ax.text(v + 0.7, b.get_y() + b.get_height() / 2, f"{v:.1f}",
                va="center", ha="left", fontsize=14, color=INK, fontweight="bold")
    ax.set_xlim(0, 42)
    ax.set_title("答案 F1", fontsize=14, color=INK, loc="left", pad=12)
    ax.tick_params(axis="y", length=0, labelsize=11.5, colors=INK)
    ax.tick_params(axis="x", colors=GREY, labelsize=9)
    for s in ("top", "right", "left"):
        ax.spines[s].set_visible(False)
    ax.spines["bottom"].set_color(GRID)
    ax.grid(axis="x", color=GRID, linewidth=0.8, alpha=0.8)
    ax.set_axisbelow(True)

    f.suptitle("同一笔 512 token 预算：少留 25 个点，多答 20 分",
               fontsize=17, color=INK, fontweight="bold", x=0.02, ha="left", y=1.02)
    f.text(0.02, -0.04,
           "ProofKV，MuSiQue 128 题，512 token/head；90.5% 是“至少一个 head”口径，18.1% 是单头平均",
           fontsize=9.5, color=GREY, ha="left")
    save(f, "01-retention-vs-f1.png")


# ---------- 02 链完整性 ----------
def chart_02():
    f, ax = canvas(13.0, 6.4, (0, 13.0), (0, 6.6))
    ax.text(0.25, 6.2, "珠子都在，链子不一定在", fontsize=18, color=INK, fontweight="bold")

    n = 10
    per = 0.90
    for i in range(n):
        x = 0.9 + i * 1.16
        ax.add_patch(Circle((x, 4.55), 0.28, facecolor="#FFFFFF", edgecolor=TEAL, linewidth=1.6))
        ax.text(x, 4.55, f"{int(per*100)}%", ha="center", va="center",
                fontsize=9.5, color=TEAL, fontweight="bold")
        if i < n - 1:
            ax.plot([x + 0.29, x + 1.16 - 0.29], [4.55, 4.55], color=TEAL, linewidth=2.2)
    ax.text(0.9, 5.15, "10 个关键环节，每个有 90% 概率被留下", fontsize=11.5, color=GREY)

    box(ax, 0.9, 1.75, 5.1, 1.55,
        "保留率（算术平均）\n\n90%", fc="#FFFFFF", ec=GOLD, fs=14, bold=True)
    box(ax, 6.7, 1.75, 5.4, 1.55,
        "链完整性（连乘）\n\n0.9^10 ≈ 35%", fc="#FFF8EC", ec=RED, fs=14, bold=True, tc=RED)
    ax.text(0.9, 1.05, "保留率算的是平均值，链完整性算的是乘积：掉一环，整条链归零。",
            fontsize=11, color=INK)
    ax.text(0.9, 0.55, "解释性模型，不是论文实测数据。", fontsize=10, color=GREY)
    save(f, "02-chain-completeness.png")


# ---------- 03 权限反转 ----------
def chart_03():
    f, axes = plt.subplots(1, 2, figsize=(13.0, 5.4), facecolor=BG,
                           gridspec_kw={"width_ratios": [1.1, 1]})
    f.subplots_adjust(wspace=0.28)

    ax = axes[0]
    ax.set_facecolor(BG)
    ax.barh([0], [5145], color="#E8E4DA", height=0.5, edgecolor="none")
    ax.barh([0], [2055], left=5145, color=RED, height=0.5, edgecolor="none")
    ax.set_xlim(0, 7600)
    ax.set_ylim(-0.8, 0.8)
    ax.set_yticks([])
    ax.set_title("7,200 个未压缩时做对的决策", fontsize=13.5, color=INK, loc="left", pad=12)
    ax.text(2570, 0.38, "5,145 未反转", ha="center", fontsize=11, color=GREY)
    ax.text(6170, 0.38, "2,055 反转（28.5%）", ha="center", fontsize=11.5,
            color=RED, fontweight="bold")
    for s in ("top", "right", "left"):
        ax.spines[s].set_visible(False)
    ax.spines["bottom"].set_color(GRID)
    ax.tick_params(axis="x", colors=GREY, labelsize=9)
    ax.grid(axis="x", color=GRID, linewidth=0.8, alpha=0.7)
    ax.set_axisbelow(True)

    ax = axes[1]
    ax.set_facecolor(BG)
    labels = ["基线", "+ role/provenance", "+ 句级检测器", "+ span 边界"]
    vals = [2055, 176, 52, 0]
    colors = [RED, GOLD, BLUE, TEAL]
    y = [3, 2, 1, 0]
    bars = ax.barh(y, vals, color=colors, height=0.48)
    for b, v, c, yy in zip(bars, vals, colors, y):
        ax.text(v + 45, yy, f"{v:,}" if v else "0", va="center", ha="left",
                fontsize=12, color=c, fontweight="bold")
    for i, txt in enumerate(["", "−91%", "−97%", "−100%"]):
        if txt:
            ax.text(2280, y[i], txt, va="center", ha="right", fontsize=10.5,
                    color=colors[i], fontweight="bold")
    ax.set_yticks(y)
    ax.set_yticklabels(labels, fontsize=10.5, color=INK)
    ax.invert_yaxis()
    ax.set_xlim(0, 2350)
    ax.set_title("三步修复：反转次数", fontsize=13.5, color=INK, loc="left", pad=12)
    for s in ("top", "right", "left"):
        ax.spines[s].set_visible(False)
    ax.spines["bottom"].set_color(GRID)
    ax.tick_params(axis="y", length=0, colors=INK, labelsize=10.5)
    ax.tick_params(axis="x", colors=GREY, labelsize=9)
    ax.grid(axis="x", color=GRID, linewidth=0.8, alpha=0.7)
    ax.set_axisbelow(True)

    f.suptitle("压缩之后，2,055 个决策改了主意", fontsize=17, color=INK,
               fontweight="bold", x=0.02, ha="left", y=1.02)
    f.text(0.02, -0.07,
           "只计未压缩时原本做对的 7,200 个决策；分母始终是 2,055 次基线反转；System-IFEval 8/88 → 48/88",
           fontsize=9.5, color=GREY, ha="left")
    save(f, "03-authority-reversal.png")


# ---------- 04 保留单位阶梯 ----------
def chart_04():
    f, ax = canvas(13.8, 7.0, (0, 13.8), (0, 7.2))
    ax.text(0.25, 6.85, "保留单位正在从 token 上移", fontsize=18, color=INK, fontweight="bold")

    rows = [
        ("权限级", "AuthorityKV", "role / provenance 硬序", RED),
        ("链级", "ProofKV", "整条证据链共享一次选择", TEAL),
        ("状态级", "Kimi KDA / RefMem", "固定或自适应 recurrent state", BLUE),
        ("块级", "V4 CSA / HCA；MFlashKV", "4 / 128 / 16 token 单位", GOLD),
        ("token 级", "SnapKV / PyramidKV", "每个 head 独立按分数挑", GREY),
    ]
    y0 = 5.75
    for i, (level, name, detail, color) in enumerate(rows):
        y = y0 - i * 1.05
        ax.add_patch(Rectangle((0.55, y), 0.14, 0.72, facecolor=color, edgecolor="none"))
        box(ax, 0.82, y, 11.9, 0.72, "", fc="#FFFFFF", ec=GRID)
        ax.text(1.05, y + 0.36, level, ha="left", va="center", fontsize=12.5,
                color=color, fontweight="bold")
        ax.text(2.65, y + 0.36, name, ha="left", va="center", fontsize=11.5, color=INK)
        ax.text(7.55, y + 0.36, detail, ha="left", va="center", fontsize=10.5, color=GREY)
    arrow(ax, 13.05, 1.1, 13.05, 6.3, color=RED, lw=2.2)
    ax.text(13.3, 3.7, "越往上，越接近语义结构", rotation=90, va="center",
            fontsize=9.5, color=RED)

    ax.text(0.55, 0.45, "V4 的 CSA 每 4 token 压 1 entry、HCA 每 128 token 压 1；Kimi KDA 用固定大小状态；"
            "数字来自各自技术报告", fontsize=9.5, color=GREY)
    save(f, "04-compression-units.png")


if __name__ == "__main__":
    chart_01()
    chart_02()
    chart_03()
    chart_04()
    print("done")
