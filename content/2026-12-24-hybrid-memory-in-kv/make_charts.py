#!/usr/bin/env python3
"""本篇脚本图 5 张（01-05）。数字来源：arXiv:2612.23920v1（Compute, Commit, Retrieve）与
arXiv:2609.04434（Afendulev et al. 2026），均经 2026-12-20 复核实。

- 01-swap-flip.png          query 换 state 0% vs 换 KV 99–100%；prefill 换 recurrent 块 100% vs attention ≤10%
- 02-compute-commit-retrieve.png  Compute → Commit → Retrieve 三阶段流程示意（不承载数字）
- 03-probe-vs-control.png   线性探针 100% 解码 vs state swap 0% 翻转；35B 6.8 vs 15.5 logits
- 04-boundary-map.png       边界与例外：MoE / Nemotron-30B / 两跳逆序 / Afendulev 分工
- 05-local-edit.png         局部 KV 编辑 84–93% vs 0%；重算 4 vs 约 100 token；INT2 三组 EM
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


def clean(ax):
    for s in ("top", "right"):
        ax.spines[s].set_visible(False)
    ax.spines["left"].set_color(GRID)
    ax.spines["bottom"].set_color(GRID)


# ---------- 01 两个开关 ----------
def chart_01():
    f, axes = plt.subplots(1, 2, figsize=(13.0, 5.4), facecolor=BG,
                           gridspec_kw={"width_ratios": [1.15, 1]})
    f.subplots_adjust(wspace=0.30)

    ax = axes[0]
    labels = ["query\n换 state", "query\n换 KV cache",
              "prefill\n换 recurrent 块", "prefill\n换 attention 块"]
    vals = [0.0, 99.5, 100.0, 10.0]
    colors = [GREY, TEAL, GOLD, BLUE]
    txts = ["0%", "99–100%", "100%", "≤10%"]
    bars = ax.bar(labels, vals, color=colors, width=0.58)
    for b, v, t in zip(bars, vals, txts):
        ax.text(b.get_x() + b.get_width() / 2, v + 2.5, t, ha="center",
                va="bottom", fontsize=15, color=INK, fontweight="bold")
    ax.set_ylim(0, 118)
    ax.set_title("答案翻转率：干预时机决定结果", fontsize=14, color=INK,
                 loc="left", pad=12)
    ax.tick_params(axis="x", length=0, labelsize=10.5, colors=INK)
    ax.tick_params(axis="y", colors=GREY, labelsize=9)
    ax.set_ylabel("偏好翻转率（%）", fontsize=10, color=GREY)
    clean(ax)
    ax.axhline(0, color=GRID, lw=1)

    ax2 = axes[1]
    ax2.set_facecolor(BG)
    ax2.set_xlim(0, 1)
    ax2.set_ylim(0, 1)
    ax2.set_axis_off()
    ax2.set_title("prefill 干预后只保留一份记忆", fontsize=14, color=INK,
                  loc="left", pad=12)
    rows = [
        ("只留 KV*（state 复位 S_A）", "保住 70–93% margin shift\n96–100% source preference", TEAL, 0.80),
        ("只留 S*（cache 复位 KV_A）", "翻转率 0%，每题回到 A 答案", GREY, 0.42),
    ]
    y = 0.86
    for name, detail, col, frac in rows:
        ax2.add_patch(FancyBboxPatch((0.02, y - 0.26), 0.96, 0.30,
                                     boxstyle="round,pad=0.012,rounding_size=0.02",
                                     fc="#FFFFFF", ec=GRID, lw=1))
        ax2.text(0.05, y - 0.03, name, fontsize=12.5, color=INK, fontweight="bold",
                 va="top")
        ax2.text(0.05, y - 0.13, detail, fontsize=10.5, color=GREY, va="top")
        ax2.barh([y - 0.24], [frac], left=0.05, height=0.028, color=col)
        ax2.barh([y - 0.24], [0.0], left=0.05, height=0.028, color=GRID)
        y -= 0.40
    ax2.text(0.03, 0.04, "结论：compute-commit-retrieve —— recurrent 在 prefill 写入 KV，query 从 KV 读",
             fontsize=10.5, color=RED)

    save(f, "01-swap-flip.png")


# ---------- 02 三阶段流程示意 ----------
def chart_02():
    f, ax = canvas(12.6, 5.0)
    ax.text(0.02, 0.96, "混合模型的记忆路径：Compute → Commit → Retrieve",
            fontsize=15, color=INK, fontweight="bold", va="top")

    stages = [
        ("① Compute（prefill）", "recurrent 层把答案相关更新\n在读完上下文时算好", TEAL,
         "换 recurrent 块贡献 → 翻 100%"),
        ("② Commit（prefill）", "下游 attention 层把这些更新\n写进 KV cache", BLUE,
         "只留 KV* → 保住大部分 shift"),
        ("③ Retrieve（query）", "query 阶段从 attention 记忆\n读出答案", GOLD,
         "换 KV cache → 翻 99–100%"),
    ]
    x = 0.03
    w = 0.28
    for i, (title, body, col, note) in enumerate(stages):
        ax.add_patch(FancyBboxPatch((x, 0.30), w, 0.50,
                                    boxstyle="round,pad=0.014,rounding_size=0.025",
                                    fc="#FFFFFF", ec=col, lw=2.2))
        ax.text(x + w / 2, 0.72, title, ha="center", fontsize=12.5, color=col,
                fontweight="bold")
        ax.text(x + w / 2, 0.55, body, ha="center", va="center", fontsize=10.5,
                color=INK, linespacing=1.5)
        ax.text(x + w / 2, 0.37, note, ha="center", fontsize=9.8, color=GREY)
        if i < 2:
            ax.add_patch(FancyArrowPatch((x + w + 0.005, 0.55),
                                         (x + w + 0.045, 0.55),
                                         arrowstyle="-|>", mutation_scale=18,
                                         color=RED, lw=2.0))
        x += w + 0.055

    ax.add_patch(FancyBboxPatch((0.03, 0.05), 0.91, 0.16,
                                boxstyle="round,pad=0.012,rounding_size=0.02",
                                fc="#FCF3E6", ec=GOLD, lw=1.2))
    ax.text(0.48, 0.13, "query 时换最终 recurrent state 翻 0%：它没装答案，是因为答案已经在 prefill 写进 KV 了",
            ha="center", va="center", fontsize=11.5, color=INK, fontweight="bold")
    save(f, "02-compute-commit-retrieve.png")


# ---------- 03 探针 vs 控制 ----------
def chart_03():
    f, axes = plt.subplots(1, 2, figsize=(12.8, 5.0), facecolor=BG,
                           gridspec_kw={"width_ratios": [1, 1]})
    f.subplots_adjust(wspace=0.30)

    ax = axes[0]
    labels = ["线性探针\n解码准确率", "state swap\n答案翻转率"]
    vals = [100, 0]
    colors = [TEAL, GREY]
    bars = ax.bar(labels, vals, color=colors, width=0.45)
    for b, v in zip(bars, vals):
        ax.text(b.get_x() + b.get_width() / 2, v + 2.5,
                ("100%" if v else "0%"), ha="center", va="bottom",
                fontsize=16, color=INK, fontweight="bold")
    ax.set_ylim(0, 122)
    ax.set_title("可解码 ≠ 能控制答案（27B / 35B-A3B）",
                 fontsize=13.5, color=INK, loc="left", pad=12)
    ax.tick_params(axis="x", length=0, labelsize=11, colors=INK)
    ax.tick_params(axis="y", colors=GREY, labelsize=9)
    ax.set_ylabel("百分比（%）", fontsize=10, color=GREY)
    clean(ax)
    ax.text(1.0, 55, "标签打乱后 6–7%\n竞争事实加到 24 条 → 2.5–3.1%",
            ha="center", fontsize=9.5, color=GREY, linespacing=1.5)

    ax2 = axes[1]
    labels2 = ["state swap", "KV cache swap"]
    vals2 = [6.8, 15.5]
    colors2 = [GREY, TEAL]
    bars2 = ax2.bar(labels2, vals2, color=colors2, width=0.45)
    for b, v in zip(bars2, vals2):
        ax2.text(b.get_x() + b.get_width() / 2, v + 0.4, f"{v}", ha="center",
                 va="bottom", fontsize=16, color=INK, fontweight="bold")
    ax2.set_ylim(0, 19)
    ax2.set_title("35B-A3B：答案 margin 平均移动（logits）",
                  fontsize=13.5, color=INK, loc="left", pad=12)
    ax2.tick_params(axis="x", length=0, labelsize=11, colors=INK)
    ax2.tick_params(axis="y", colors=GREY, labelsize=9)
    ax2.set_ylabel("logits", fontsize=10, color=GREY)
    clean(ax2)
    ax2.annotate("约 2.3 倍", xy=(1, 15.5), xytext=(0.5, 17.4), ha="center",
                 fontsize=11, color=RED, fontweight="bold")

    save(f, "03-probe-vs-control.png")


# ---------- 04 边界与例外 ----------
def chart_04():
    f, ax = canvas(12.8, 7.6)
    ax.text(0.02, 0.98, "边界与例外：不是“state 没用”", fontsize=15,
            color=INK, fontweight="bold", va="top")

    cards = [
        ("MoE checkpoint 的 prefill 保留",
         "MoE 的 final state 保留更多 shift：R_S = 0.29\n高于 dense 模型的 0.07–0.12", TEAL),
        ("Nemotron-3-Nano-30B-A3B（Mamba-2 MoE）",
         "唯一一个 state swap 会翻答案的 checkpoint：11%\n其 C_KV = 0.67，KV 保留最少", GOLD),
        ("两跳检索（经理名字与房间事实分两处、逆序）",
         "final state 携带超过三分之一的效应：\n9B 0.34–0.36，27B 0.44–0.46；再补 2k token → 9B 0.10", BLUE),
        ("Afendulev 等（2026，EMNLP 2026 Findings，2609.04434）",
         "attention 侧重携带召回项；recurrence 侧重控制响应方式/语言/persona：\n语言保留 70–80%，仅 KV 时语言准确率只有 1%", RED),
    ]
    y = 0.86
    for title, detail, col in cards:
        ax.add_patch(FancyBboxPatch((0.02, y - 0.155), 0.96, 0.165,
                                    boxstyle="round,pad=0.01,rounding_size=0.018",
                                    fc="#FFFFFF", ec=col, lw=1.6))
        ax.add_patch(FancyBboxPatch((0.02, y - 0.155), 0.012, 0.165,
                                    boxstyle="square,pad=0", fc=col, ec=col))
        ax.text(0.05, y - 0.015, title, fontsize=11.5, color=col, fontweight="bold",
                va="top")
        ax.text(0.05, y - 0.065, detail, fontsize=10.2, color=INK, va="top",
                linespacing=1.4)
        y -= 0.185

    ax.text(0.03, 0.035,
            "论文明说：state-swap 效应小不构成丢弃 recurrent 的理由——它正是把信息写进 KV 的来源",
            fontsize=10.8, color=INK)
    save(f, "04-boundary-map.png")


# ---------- 05 局部编辑与 INT2 ----------
def chart_05():
    f, axes = plt.subplots(1, 3, figsize=(14.4, 5.0), facecolor=BG,
                           gridspec_kw={"width_ratios": [1, 0.95, 1.15]})
    f.subplots_adjust(wspace=0.34)

    ax = axes[0]
    labels = ["覆写\n人名+下一 token", "随机\n位置"]
    vals = [88.5, 0]
    bars = ax.bar(labels, vals, color=[TEAL, GREY], width=0.45)
    ax.text(0, 91, "84–93%", ha="center", va="bottom", fontsize=14.5,
            color=INK, fontweight="bold")
    ax.text(1, 2.5, "0%", ha="center", va="bottom", fontsize=14.5,
            color=INK, fontweight="bold")
    ax.set_ylim(0, 108)
    ax.set_title("局部 KV 编辑：答案恢复率", fontsize=13, color=INK,
                 loc="left", pad=12)
    ax.tick_params(axis="x", length=0, labelsize=10.5, colors=INK)
    ax.tick_params(axis="y", colors=GREY, labelsize=9)
    ax.set_ylabel("恢复率（%）", fontsize=10, color=GREY)
    clean(ax)

    ax2 = axes[1]
    labels2 = ["常规重算", "局部编辑"]
    vals2 = [100, 4]
    bars2 = ax2.bar(labels2, vals2, color=[GREY, TEAL], width=0.45)
    ax2.text(0, 103, "约 100 token", ha="center", va="bottom", fontsize=12.5,
             color=INK, fontweight="bold")
    ax2.text(1, 7, "中位 4 token", ha="center", va="bottom", fontsize=12.5,
             color=INK, fontweight="bold")
    ax2.set_ylim(0, 125)
    ax2.set_title("需要重算的 token 数", fontsize=13, color=INK, loc="left", pad=12)
    ax2.tick_params(axis="x", length=0, labelsize=10.5, colors=INK)
    ax2.tick_params(axis="y", colors=GREY, labelsize=9)
    ax2.set_ylabel("token 数", fontsize=10, color=GREY)
    clean(ax2)

    ax3 = axes[2]
    labels3 = ["最深 4 层\nINT2", "只量化\n浅层", "保 answer span\nBF16 其余 INT2"]
    vals3 = [15.5, 57, 97.5]
    bars3 = ax3.bar(labels3, vals3, color=[RED, GOLD, TEAL], width=0.55)
    txts3 = ["14–17%", "29–85%", "96–99%"]
    for b, v, t in zip(bars3, vals3, txts3):
        ax3.text(b.get_x() + b.get_width() / 2, v + 2.5, t, ha="center",
                 va="bottom", fontsize=12.5, color=INK, fontweight="bold")
    ax3.set_ylim(0, 118)
    ax3.set_title("INT2 量化诊断：EM 保留率（n=180–183）", fontsize=13,
                  color=INK, loc="left", pad=12)
    ax3.tick_params(axis="x", length=0, labelsize=10, colors=INK)
    ax3.tick_params(axis="y", colors=GREY, labelsize=9)
    ax3.set_ylabel("EM（%）", fontsize=10, color=GREY)
    clean(ax3)
    ax3.text(1.0, -28, "随机位置保护仅 6–12%", ha="center", fontsize=9.5, color=GREY)

    save(f, "05-local-edit.png")


if __name__ == "__main__":
    import os
    os.chdir(os.path.dirname(os.path.abspath(__file__)))
    chart_01()
    chart_02()
    chart_03()
    chart_04()
    chart_05()
    print("done")
