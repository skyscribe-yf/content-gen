#!/usr/bin/env python3
"""本篇脚本图 5 张（01-05）。数字来源：.grill/2026-12-22-full-loop-conversion-cost-research.md 与 arXiv:2612.28848v1 Table 4/5/10/12。

- 01-memory-ledger.png         128K 请求页 4,158 vs 131 MiB（31.74×）+ 逻辑状态 82.25 + 2K 反转
- 02-task-family-quality.png   LCB/GPQA/HumanEval/MBPP teacher vs Kwen + RULER 128K 任务端点
- 03-all-loop-conversion.png   3:1 混合层 → KDA+ES-KDA 全循环 + 两阶段训练 token
- 04-theory-and-split.png      Θ((JT)^(-1/d)) 理论前沿 + 28608 混合记忆分工
- 05-gdn-vs-kda.png            GDN head 级 decay vs KDA 通道级 decay
"""
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib import font_manager
from matplotlib.patches import FancyBboxPatch, FancyArrowPatch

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


# ---------- 01 内存三本账 ----------
def chart_01():
    f, axes = plt.subplots(1, 2, figsize=(12.6, 5.3), facecolor=BG,
                           gridspec_kw={"width_ratios": [1.25, 1]})
    f.subplots_adjust(wspace=0.32)

    ax = axes[0]
    ax.set_facecolor(BG)
    labels = ["Qwen3.5-4B\n请求页", "Kwen 4B\n请求页", "Kwen\n逻辑状态"]
    vals = [4158.0, 131.0, 82.25]
    colors = [GREY, TEAL, GOLD]
    bars = ax.bar(labels, vals, color=colors, width=0.52)
    for b, v in zip(bars, vals):
        txt = f"{v:,.2f}".rstrip("0").rstrip(".") if v < 1000 else f"{v:,.0f}"
        ax.text(b.get_x() + b.get_width() / 2, v + 90, txt, ha="center",
                va="bottom", fontsize=13.5, color=INK, fontweight="bold")
    ax.annotate("", xy=(1, 131 + 260), xytext=(0, 4158),
                arrowprops=dict(arrowstyle="->", color=RED, lw=1.4,
                                connectionstyle="arc3,rad=-0.22"))
    ax.text(0.52, 1880, "31.74×", ha="center", va="center", fontsize=19,
            color=RED, fontweight="bold")
    ax.set_ylim(0, 4700)
    ax.set_title("128K 单请求分配（MiB，batch=1，2 输出 token）",
                 fontsize=13, color=INK, loc="left", pad=12)
    ax.tick_params(axis="x", length=0, labelsize=10.5, colors=INK)
    ax.tick_params(axis="y", colors=GREY, labelsize=9)
    ax.set_ylabel("MiB", fontsize=10, color=GREY)
    for s in ("top", "right"):
        ax.spines[s].set_visible(False)
    ax.spines["left"].set_color(GRID)
    ax.spines["bottom"].set_color(GRID)
    ax.grid(axis="y", color=GRID, linewidth=0.8, alpha=0.8)
    ax.set_axisbelow(True)

    ax = axes[1]
    ax.set_facecolor(BG)
    labels2 = ["2K 请求页"]
    x = [0, 1]
    vals2 = [115.5, 131.0]
    bars = ax.bar(x, vals2, color=[GREY, TEAL], width=0.46)
    for b, v in zip(bars, vals2):
        ax.text(b.get_x() + b.get_width() / 2, v + 2.5, f"{v:g}", ha="center",
                va="bottom", fontsize=13.5, color=INK, fontweight="bold")
    ax.set_xticks(x)
    ax.set_xticklabels(["Qwen3.5-4B", "Kwen 4B"], fontsize=10.5, color=INK)
    ax.set_xlim(-0.6, 1.6)
    ax.set_ylim(0, 185)
    ax.text(0.5, 165, "Qwen / Kwen = 0.88×\n短上下文时 Kwen 反而更大",
            ha="center", va="center", fontsize=10.5, color=RED, fontweight="bold")
    ax.set_title("2K 短上下文：页对齐填充的固定开销", fontsize=13, color=INK,
                 loc="left", pad=12)
    ax.tick_params(axis="both", length=0)
    ax.tick_params(axis="y", colors=GREY, labelsize=9)
    for s in ("top", "right", "left"):
        ax.spines[s].set_visible(False)
    ax.spines["bottom"].set_color(GRID)
    ax.grid(axis="y", color=GRID, linewidth=0.8, alpha=0.8)
    ax.set_axisbelow(True)

    f.suptitle("31 倍缓存收益只在 128K 口径成立", fontsize=17, color=INK,
               fontweight="bold", x=0.02, ha="left", y=1.03)
    f.text(0.02, -0.05,
           "arXiv:2612.28848v1 Table 12；请求页含 runtime page padding，不含模型权重/激活/workspace；逻辑状态 82.25 MiB = recurrence 80 (FP32) + conv 2.25 (BF16)",
           fontsize=9.2, color=GREY, ha="left")
    save(f, "01-memory-ledger.png")


# ---------- 02 任务族质量 ----------
def chart_02():
    f, axes = plt.subplots(1, 2, figsize=(13.2, 5.6), facecolor=BG,
                           gridspec_kw={"width_ratios": [1.05, 1.25]})
    f.subplots_adjust(wspace=0.30)

    ax = axes[0]
    ax.set_facecolor(BG)
    tasks = ["LCB-v6", "GPQA-D", "HumanEval", "MBPP"]
    teacher = [71.47, 78.28, 87.80, 66.60]
    kwen = [41.33, 57.07, 89.02, 67.80]
    x = range(len(tasks))
    w = 0.36
    b1 = ax.bar([i - w / 2 for i in x], teacher, width=w, color=GREY,
                label="Qwen3.5-4B teacher")
    b2 = ax.bar([i + w / 2 for i in x], kwen, width=w, color=TEAL,
                label="Kwen 4B（Stage 1）")
    for bars, vals in ((b1, teacher), (b2, kwen)):
        for b, v in zip(bars, vals):
            ax.text(b.get_x() + b.get_width() / 2, v + 1.2, f"{v:.2f}",
                    ha="center", va="bottom", fontsize=8.6, color=INK)
    ax.set_xticks(list(x))
    ax.set_xticklabels(tasks, fontsize=11, color=INK)
    ax.set_ylim(0, 105)
    ax.set_ylabel("准确率 / 得分 %", fontsize=9.5, color=GREY)
    ax.set_title("4B think mode：代码推理与科学推理掉分最狠", fontsize=13,
                 color=INK, loc="left", pad=12)
    ax.tick_params(axis="both", length=0, labelsize=9, colors=GREY)
    for s in ("top", "right"):
        ax.spines[s].set_visible(False)
    ax.spines["left"].set_color(GRID)
    ax.spines["bottom"].set_color(GRID)
    ax.grid(axis="y", color=GRID, linewidth=0.8, alpha=0.8)
    ax.set_axisbelow(True)
    ax.legend(frameon=False, fontsize=9.5, loc="upper left", bbox_to_anchor=(0.0, 1.02))
    ax.text(0, 6, "−30.14pp", ha="center", fontsize=10.5, color="white", fontweight="bold")
    ax.text(1, 6, "−21.21pp", ha="center", fontsize=10.5, color="white", fontweight="bold")

    ax = axes[1]
    ax.set_facecolor(BG)
    rlabels = ["九任务均值", "CWE", "MK-NIAH", "MV-NIAH", "S-NIAH-2/3",
               "FWE", "MQ-NIAH", "VT"]
    rvals = [96.5, 47.2, 70.0, 91.0, 98.0, 93.33, 97.0, 97.0]
    colors = [BLUE, RED, GOLD, TEAL, TEAL, TEAL, TEAL, TEAL]
    bars = ax.barh(list(range(len(rlabels)))[::-1], rvals, color=colors,
                   height=0.62)
    for b, v in zip(bars, rvals):
        ax.text(v + 1.5, b.get_y() + b.get_height() / 2, (f"{v:.2f}" if v not in (96.5, 70.0, 91.0, 98.0, 97.0) else f"{v:g}"),
                va="center", ha="left", fontsize=10.5, color=INK,
                fontweight="bold" if v < 90 else "normal")
    ax.set_yticks(list(range(len(rlabels)))[::-1])
    rlabels = ["九任务均值（4K–128K）" if x == "九任务均值" else x for x in rlabels]
    ax.set_yticklabels(rlabels, fontsize=10.3, color=INK)
    ax.set_xlim(0, 112)
    ax.set_xticks([0, 25, 50, 75, 100])
    ax.tick_params(axis="both", length=0, labelsize=9, colors=GREY)
    ax.set_title("RULER 均值 96.5% 掩盖 128K 端点 CWE 47.20", fontsize=13,
                 color=INK, loc="left", pad=12)
    for s in ("top", "right", "left"):
        ax.spines[s].set_visible(False)
    ax.spines["bottom"].set_color(GRID)
    ax.grid(axis="x", color=GRID, linewidth=0.8, alpha=0.8)
    ax.set_axisbelow(True)

    f.suptitle("省显存的代价按任务族分账，不是“代码全掉”", fontsize=17, color=INK,
               fontweight="bold", x=0.02, ha="left", y=1.03)
    f.text(0.02, -0.05,
           "arXiv:2612.28848v1 Table 4（think mode）/ Table 5（RULER 128K 端点）；九任务均值 96.5% 为 4K–128K 六长度平均；CWE teacher 99.60，Kwen 47.20",
           fontsize=9.2, color=GREY, ha="left")
    save(f, "02-task-family-quality.png")


# ---------- 03 架构与两阶段训练 ----------
def chart_03():
    f, ax = canvas(12.8, 6.8, (0, 12.8), (0, 6.8))
    ax.text(0.3, 6.38, "从 3:1 混合层到固定状态全循环：换发动机，不是重训", fontsize=17,
            color=INK, fontweight="bold")

    def box(x, y, w, h, fc, txt, tc=INK, fs=11.0, bold=False):
        p = FancyBboxPatch((x, y), w, h, boxstyle="round,pad=0.03,rounding_size=0.10",
                           linewidth=1.0, edgecolor="#D8D1C3", facecolor=fc)
        ax.add_patch(p)
        ax.text(x + w / 2, y + h / 2, txt, ha="center", va="center", fontsize=fs,
                color=tc, fontweight="bold" if bold else "normal", linespacing=1.4)

    # top row: teacher
    ax.text(0.35, 5.55, "Qwen3.5-4B（teacher）", fontsize=12, color=GREY)
    box(0.35, 4.55, 5.65, 0.85, "#EDEAE1", "24 × GDN 线性注意力层", fs=11.5, bold=True)
    box(6.30, 4.55, 3.35, 0.85, "#E7D8BF", "8 × Full Attention", fs=11.5, bold=True)
    box(9.95, 4.55, 2.45, 0.85, "#EDEAE1", "3:1 混合比例", fs=11.0)
    ax.text(0.35, 3.85, "2B：24 层（18 线性 + 6 全注意力）；4B：32 层（24 + 8）", fontsize=10.5, color=GREY)

    # arrow
    ax.add_patch(FancyArrowPatch((5.0, 3.65), (5.0, 2.75), arrowstyle="-|>",
                                 mutation_scale=18, linewidth=1.6, color=GOLD))
    ax.text(5.2, 3.2, "逐层替换 mixer + 迁移 teacher 投影 / GDN decay", fontsize=10.5,
            color=GOLD, fontweight="bold", va="center")

    # bottom row: student
    ax.text(0.35, 2.48, "Kwen 4B（固定状态全循环）", fontsize=12, color=GREY)
    box(0.35, 1.48, 5.65, 0.85, "#D7EAE4", "24 × KDA（普通线性注意力）", fs=11.5, bold=True)
    box(6.30, 1.48, 3.35, 0.85, "#D7EAE4", "8 × ES-KDA（状态 2×）", fs=11.5, bold=True)
    box(9.95, 1.48, 2.45, 0.85, "#D7EAE4", "全循环", fs=11.0, bold=True)

    # training stages
    box(0.35, 0.25, 5.85, 0.80, "#F1EDE4",
        "Stage 0：5.425B unique tokens，只训 mixer（约占学生参数 30%）", fs=10.5)
    box(6.45, 0.25, 5.95, 0.80, "#F1EDE4",
        "Stage 1：44.076B unique tokens，全模型交叉熵训练", fs=10.5)
    ax.text(0.35, 0.02, "无代码 / 无 HF 链接；受算力限制未做 RL 或 OPD", fontsize=9.2, color=GREY)
    save(f, "03-all-loop-conversion.png")


# ---------- 04 理论前沿 + 记忆分工 ----------
def chart_04():
    f, ax = canvas(12.8, 6.6, (0, 12.8), (0, 6.6))
    ax.text(0.3, 6.2, "理论前沿与混合记忆分工：两篇同期研究做侧栏", fontsize=17,
            color=INK, fontweight="bold")

    # left card: 29078
    p = FancyBboxPatch((0.3, 2.75), 5.9, 3.05, boxstyle="round,pad=0.04,rounding_size=0.12",
                       linewidth=1.0, edgecolor="#D8D1C3", facecolor="#FFFFFF")
    ax.add_patch(p)
    ax.text(0.55, 5.48, "29078 · 循环参数-计算前沿", fontsize=12.5, color=INK, fontweight="bold")
    ax.text(0.55, 4.78, r"$\Theta\left((JT)^{-1/d}\right)$", fontsize=22, color=BLUE)
    ax.text(0.55, 4.15, "J = 模块数   T = 每模块调用次数   d = 隐藏层维度",
            fontsize=10.5, color=INK)
    ax.text(0.55, 3.68, "J = 4, T = 12：调用顺序会影响误差率（W = 18 vs 42）",
            fontsize=10.5, color=INK)
    ax.text(0.55, 3.18, "口径：exact arithmetic / worst-case / 输入无关固定调用序列\n不是训练可达性保证，更不能直接等同 Kwen 实测分数",
            fontsize=9.5, color=RED, linespacing=1.45)

    # right card: 28608
    p = FancyBboxPatch((6.55, 0.35), 5.95, 5.45, boxstyle="round,pad=0.04,rounding_size=0.12",
                       linewidth=1.0, edgecolor="#D8D1C3", facecolor="#FFFFFF")
    ax.add_patch(p)
    ax.text(6.8, 5.45, "28608 · 混合模型里的三套记忆", fontsize=12.5, color=INK,
            fontweight="bold")
    ax.text(6.8, 5.05, "受控干预：24 层中保留 0–8 层 softmax", fontsize=10.3, color=GREY)

    rows = [
        ("事实回忆的 recurrent 效应（8 层 softmax）", "0.05–0.15", RED),
        ("线性探针解码答案（Gated / DeltaNet）", "0.55–0.83 / 1.00", TEAL),
        ("末 5% token 重建 state · 语言保留（4B / 9B）", "0.27 / 0.40", GOLD),
    ]
    y = 4.25
    for label, val, col in rows:
        ax.text(6.8, y, label, fontsize=10.0, color=INK, va="center")
        ax.text(12.25, y, val, fontsize=10.5, color=col, va="center", ha="right",
                fontweight="bold")
        ax.plot([6.8, 12.25], [y - 0.22, y - 0.22], color=GRID, lw=0.7)
        y -= 0.95

    ax.text(6.8, 1.28, "结论方向：softmax 注意力管精确复制，", fontsize=10.0, color=INK)
    ax.text(6.8, 0.95, "recurrent state 管语言/风格等全局属性；", fontsize=10.0, color=INK)
    ax.text(6.8, 0.58, "不能替代 Kwen 全循环转换实测（仍有 8 层 softmax）",
            fontsize=9.3, color=GREY)

    ax.text(0.3, 0.08,
            "arXiv:2612.29078v1（abs comment：Accepted at ICLR 2027）/ arXiv:2612.28608v1；均 v1 自报、未独立复现",
            fontsize=9.0, color=GREY)
    save(f, "04-theory-and-split.png")


# ---------- 05 GDN vs KDA ----------
def chart_05():
    f, axes = plt.subplots(1, 2, figsize=(12.6, 5.1), facecolor=BG)
    f.subplots_adjust(wspace=0.22)

    # left: GDN head-level scalar decay
    ax = axes[0]
    ax.set_facecolor("#F2EFE7")
    ax.set_xlim(0, 10)
    ax.set_ylim(0, 10)
    ax.set_xticks([])
    ax.set_yticks([])
    for s in ax.spines.values():
        s.set_visible(False)
    ax.set_title("GDN：每个头一个标量 decay", fontsize=14, color=INK,
                 fontweight="bold", pad=12)
    ax.text(5, 8.7, "head 1 … head H", ha="center", fontsize=11, color=GREY)
    ax.text(5, 7.8, r"$\alpha_t \in \mathbb{R}^{H}$", ha="center", fontsize=17, color=INK)
    for i in range(4):
        x = 1.2 + i * 2.0
        ax.add_patch(FancyBboxPatch((x, 4.6), 1.35, 1.15,
                                    boxstyle="round,pad=0.03,rounding_size=0.10",
                                    edgecolor="#C9C2B4", facecolor="#FFFFFF"))
        ax.text(x + 0.675, 5.18, f"head {i+1}", ha="center", va="center",
                fontsize=9.5, color=INK)
        ax.text(x + 0.675, 4.2, "α", ha="center", va="center", fontsize=12,
                color=RED, fontweight="bold")
    ax.text(5, 3.25, "同一个头里的所有通道共用一个遗忘率", ha="center",
            fontsize=10.5, color=INK)
    ax.text(5, 2.35, "每头一个标量衰减", ha="center", fontsize=10, color=GREY)
    ax.text(5, 1.35, "状态更新：$S_t=(I-\\beta_t k_t k_t^{\\top})\\operatorname{Diag}(\\alpha_t)S_{t-1}+\\beta_t k_t v_t^{\\top}$",
            ha="center", fontsize=6.6, color=INK)

    # right: KDA channel-level decay
    ax = axes[1]
    ax.set_facecolor("#E7F0EC")
    ax.set_xlim(0, 10)
    ax.set_ylim(0, 10)
    ax.set_xticks([])
    ax.set_yticks([])
    for s in ax.spines.values():
        s.set_visible(False)
    ax.set_title("KDA：每个通道一个 decay", fontsize=14, color=INK,
                 fontweight="bold", pad=12)
    ax.text(5, 8.7, "同一 token 的每个特征维度", ha="center", fontsize=11, color=GREY)
    ax.text(5, 7.8, r"$\alpha_t \in \mathbb{R}^{D}$", ha="center", fontsize=17, color=INK)
    for i in range(8):
        x = 1.05 + i * 1.0
        col = ["#FFFFFF", "#F5E6C8", "#D7EAE4", "#F5E6C8", "#FFFFFF", "#D7EAE4", "#F5E6C8", "#FFFFFF"][i]
        ax.add_patch(FancyBboxPatch((x, 4.55), 0.82, 1.3,
                                    boxstyle="round,pad=0.02,rounding_size=0.08",
                                    edgecolor="#C9C2B4", facecolor=col))
        ax.text(x + 0.41, 5.2, f"c{i+1}", ha="center", va="center", fontsize=8.0,
                color=INK)
    ax.annotate("", xy=(1.0, 4.15), xytext=(8.9, 4.15),
                arrowprops=dict(arrowstyle="<->", color=TEAL, lw=1.2))
    ax.text(5, 3.45, "每个通道各有自己的遗忘率", ha="center", fontsize=10.5, color=INK)
    ax.text(5, 2.45, "遗忘粒度从“头”细化到“通道”", ha="center", fontsize=10, color=GREY)
    ax.text(5, 1.35, r"$\operatorname{Diag}(\alpha_t)$ 是 D 维通道级衰减向量", ha="center",
            fontsize=8.5, color=INK)

    f.suptitle("KDA 把 GDN 的头级标量 decay 细化为通道级向量 decay", fontsize=16,
               color=INK, fontweight="bold", x=0.02, ha="left", y=1.03)
    f.text(0.02, -0.04,
           "arXiv:2612.28848v1 §3 / KDA 来自 Kimi Linear arXiv:2510.26692；示意图，公式内中文不在数学模式",
           fontsize=9.2, color=GREY, ha="left")
    save(f, "05-gdn-vs-kda.png")


chart_01()
chart_02()
chart_03()
chart_04()
chart_05()
print("charts done")
