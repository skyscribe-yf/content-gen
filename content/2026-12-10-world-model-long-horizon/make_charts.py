#!/usr/bin/env python3
"""本篇脚本图 4 张（数字只走脚本轨，AI 图不承载数字）。

- 01-cost-of-evaluation.png  评测成本：17 模型总 21,800 H800 GPU-hours；单模型 170–5,101 h
- 02-quadratic-vs-hours.png  因果注意力帧对关系随时长平方增长，1h 是 30s 的 14,384 倍（作者推算）
- 03-revisit-decay.png       回访成功率随离开间隔三级台阶 + 位姿闭合后只剩 5.58%
- 04-ranking-flip.png        1 分钟档 vs 1 小时档排名颠倒（Alaya-EVOKE / AlayaWorld）

数字来源：
- WBench-Long, arXiv:2612.05396v1 §5.1（21,800 GPU-hours / 170–5,101 / 840 sessions / 17 models）
- 同上 §5.4（82.52 / 40.08 / 19.39 / 5.58；AlayaWorld 7.22、Alaya-EVOKE 2.55）
- 同上 §5.5（Alaya-EVOKE 1 分钟领先 9.65 点，1 小时落后 13.14 点）
- 14,384 倍为作者推算（30fps + 因果注意力上三角），图上必须标推算，不得标成论文结论
"""
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib import font_manager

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


def _style(ax):
    ax.set_facecolor(BG)
    for s in ("top", "right"):
        ax.spines[s].set_visible(False)
    for s in ("left", "bottom"):
        ax.spines[s].set_color(GRID)
    ax.tick_params(colors=GREY, labelsize=11)
    ax.grid(axis="y", color=GRID, linewidth=0.8, alpha=0.7)
    ax.set_axisbelow(True)


def fig(w=10, h=5.6):
    f = plt.figure(figsize=(w, h), facecolor=BG)
    return f


def save(f, name):
    f.tight_layout()
    f.savefig(name, facecolor=BG, dpi=170, bbox_inches="tight")
    plt.close(f)
    print("  ✓", name)


# ---------------------------------------------------------------- 01 成本
def chart_cost():
    f = fig(10, 5.4)
    ax = f.add_subplot(111)
    _style(ax)

    labels = ["评测总开销\n(17 个模型 × 840 段会话)", "最贵的单个模型", "最便宜的单个模型"]
    vals = [21800, 5101, 170]
    colors = [INK, RED, TEAL]

    bars = ax.barh(labels, vals, color=colors, height=0.55)
    for b, v in zip(bars, vals):
        ax.text(v + 400, b.get_y() + b.get_height() / 2, f"{v:,} h",
                va="center", ha="left", fontsize=13, color=INK, fontweight="bold")

    ax.set_xlim(0, 26000)
    ax.set_xlabel("H800 GPU-hours", fontsize=12, color=GREY)
    ax.set_title("测一次一小时世界模型，先烧 2.5 张显卡一整年",
                 fontsize=16, color=INK, fontweight="bold", pad=16, loc="left")
    ax.text(0, -0.42, "21,800 GPU-hours ≈ 908 卡·天 ≈ 2.5 卡·年；最贵单模型 5,101 h ≈ 213 天",
            transform=ax.transAxes, fontsize=11, color=GREY)
    save(f, "01-cost-of-evaluation.png")


# ---------------------------------------------------- 02 平方项 vs 时长
def chart_quadratic():
    f = fig(10, 5.6)
    ax = f.add_subplot(111)
    _style(ax)

    minutes = [1, 2, 5, 10, 20, 30, 60]
    # 因果注意力（上三角，含自身）：n(n+1)/2
    pairs = [(m * 60 * 30) * (m * 60 * 30 + 1) / 2 / 1e9 for m in minutes]  # 十亿对

    ax.plot(minutes, pairs, marker="o", markersize=7, linewidth=2.6,
            color=RED, markerfacecolor=BG, markeredgewidth=2.2)

    ax.annotate("58.3 亿对", (60, pairs[-1]), textcoords="offset points",
                xytext=(-12, 12), fontsize=12, color=INK,
                fontweight="bold", ha="right")
    ax.annotate("30 秒约 40.5 万对", (0.5, pairs[0] * 0.05), textcoords="offset points",
                xytext=(30, 18), fontsize=11.5, color=GREY, ha="left",
                arrowprops=dict(arrowstyle="-", color=GREY, lw=1, alpha=0.6))

    ax.set_xlabel("会话时长（分钟）", fontsize=12, color=GREY)
    ax.set_ylabel("帧对关系（十亿对，因果注意力）", fontsize=12, color=GREY)
    ax.set_title("帧数只涨 120 倍，帧对关系涨 14,384 倍",
                 fontsize=16, color=INK, fontweight="bold", pad=16, loc="left")

    # 倍数的强调
    ax.annotate("", xy=(60, pairs[-1]), xytext=(0.5, pairs[-1]),
                arrowprops=dict(arrowstyle="<->", color=GOLD, lw=2))
    ax.text(30, pairs[-1] * 0.62, "1 小时 vs 30 秒\n14,384 倍",
            fontsize=14, color=GOLD, fontweight="bold", ha="center",
            bbox=dict(boxstyle="round,pad=0.5", facecolor=BG, edgecolor=GOLD, linewidth=1.6))

    ax.text(0, -0.30, "作者推算：按 30 fps、因果注意力（上三角，含自身）估算；非论文结论",
            transform=ax.transAxes, fontsize=10.5, color=RED)
    save(f, "02-quadratic-vs-hours.png")


# ------------------------------------------------------- 03 回访衰减
def chart_revisit():
    f = fig(10, 5.8)
    ax = f.add_subplot(111)
    _style(ax)

    labels = ["离开 0.5–2 分钟", "离开 2–10 分钟", "离开 >10 分钟", ">10 分钟\n且位姿闭合"]
    vals = [82.52, 40.08, 19.39, 5.58]
    colors = [TEAL, TEAL, TEAL, RED]

    bars = ax.bar(labels, vals, color=colors, width=0.58)
    for b, v in zip(bars, vals):
        ax.text(b.get_x() + b.get_width() / 2, v + 2, f"{v}%",
                ha="center", fontsize=14, color=INK, fontweight="bold")

    ax.set_ylim(0, 100)
    ax.set_ylabel("回访成功率（%）", fontsize=12, color=GREY)
    ax.set_title("走得越远，越回不去：WorldCrafter 的回访成功率",
                 fontsize=16, color=INK, fontweight="bold", pad=16, loc="left")

    ax.annotate("", xy=(2, 21), xytext=(0, 80),
                arrowprops=dict(arrowstyle="->", color=GREY, lw=1.6,
                                connectionstyle="arc3,rad=-0.25"))
    ax.text(0, -0.32, "前三个是“画面看着像同一个地方”（DreamSim ≤ 0.1）；"
                      "最后一个还要求实测位姿闭合（旋转 ≤20°、位移 <12%）。"
                      "其他模型 >10 分钟：AlayaWorld 7.22%、Alaya-EVOKE 2.55%，余者低于 1%",
            transform=ax.transAxes, fontsize=10, color=GREY)
    save(f, "03-revisit-decay.png")


# ------------------------------------------------------- 04 排名颠倒
def chart_flip():
    """论文 §5.5 只给相对差距（1 分钟 +9.65、1 小时 −13.14），
    没给两者绝对分。所以画差值，不画绝对值。——禁编造绝对数。"""
    f = fig(9.4, 5.2)
    ax = f.add_subplot(111)
    _style(ax)
    ax.axhline(0, color=INK, linewidth=1.4)

    stages = ["1 分钟档", "1 小时档"]
    deltas = [9.65, -13.14]
    colors = [TEAL, RED]

    bars = ax.bar(stages, deltas, color=colors, width=0.44)
    for b, v in zip(bars, deltas):
        off = 1.1 if v > 0 else -1.1
        ax.text(b.get_x() + b.get_width() / 2, v + off, f"{v:+.2f} 点",
                ha="center", va="bottom" if v > 0 else "top",
                fontsize=15, color=INK, fontweight="bold")

    ax.set_ylim(-21, 15)
    ax.set_ylabel("Alaya-EVOKE 相对 AlayaWorld\n的回访成功率差（百分点）",
                  fontsize=11.5, color=GREY)
    ax.set_title("同一对模型，换个时长就换了个赢家",
                 fontsize=16, color=INK, fontweight="bold", pad=16, loc="left")

    ax.text(-0.42, 11, "EVOKE 领先", fontsize=12, color=TEAL, fontweight="bold")
    ax.text(-0.42, -18.5, "EVOKE 落后", fontsize=12, color=RED, fontweight="bold")

    ax.text(0, -0.34,
            "WBench-Long §5.5：只看超过 5% 的 5 个模型，1 分钟档与 1 小时档回访排名相关 0.60，"
            "10 组两两比较中 3 组颠倒。论文只给差值，未给两者绝对分，故此处画差值。",
            transform=ax.transAxes, fontsize=10, color=GREY)
    save(f, "04-ranking-flip.png")


if __name__ == "__main__":
    import os
    os.chdir(os.path.dirname(os.path.abspath(__file__)))
    chart_cost()
    chart_quadratic()
    chart_revisit()
    chart_flip()
