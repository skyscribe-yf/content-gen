#!/usr/bin/env python3
"""本篇脚本图 3 张（01/03/05）。数字来源：arXiv:2612.29390v1（2026-12-17 抓取 arXiv HTML 复核）。

- 01-surge-collapse.png   200 会话 1 分钟涌入：30/30、8/8、TP4 8/8 全部失命中；延迟 ≥20.8–35.4×、未命中 prefill 9.5–25.9×
- 03-all-miss-threshold.png 稳定阈值=all-miss 容量：SGLang 细切 1.0055×（CI 0.9709–1.0371），深队列速度 1.019×
- 05-boundary-map.png     适用边界：测了什么 / 还没测什么 / 不能外推什么（概念示意，不承载额外数字）
"""
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib import font_manager
from matplotlib.patches import FancyBboxPatch, Rectangle

for c in ("/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc",
          "/usr/share/fonts/opentype/noto/NotoSansCJK-Bold.ttc"):
    try:
        font_manager.fontManager.addfont(c)
    except Exception:
        pass
plt.rcParams["font.family"] = font_manager.FontProperties(
    fname="/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc").get_name()
plt.rcParams["axes.unicode_minus"] = False

INK = "#1F2328"
GREY = "#666A73"
RED = "#B83A2D"
TEAL = "#0B7A6E"
GOLD = "#C4870B"
BLUE = "#345EBB"
GRID = "#D8D2C6"
BG = "#F7F4ED"
MUTED = "#C9C2B4"


def clean(ax):
    for s in ("top", "right"):
        ax.spines[s].set_visible(False)
    ax.spines["left"].set_color(GRID)
    ax.spines["bottom"].set_color(GRID)


def save(f, name):
    f.savefig(name, dpi=200, bbox_inches="tight", facecolor=BG, pad_inches=0.18)
    plt.close(f)


# ---------- 01 200 会话涌入：命中归零 + 延迟/prefill 放大 ----------
def chart_01():
    f, axes = plt.subplots(1, 2, figsize=(13.0, 5.4), facecolor=BG,
                           gridspec_kw={"width_ratios": [1.05, 1]})
    f.subplots_adjust(wspace=0.32)

    ax = axes[0]
    labels = ["Qwen2.5 7B /\nLlama 3.1 8B", "48GB A40", "4-GPU TP4\nQwen2.5-32B"]
    hits = [1.0, 1.0, 1.0]
    texts = ["30/30", "8/8", "8/8"]
    colors = [RED, RED, RED]
    ypos = [2, 1, 0]
    ax.barh(ypos, hits, color=colors, height=0.50, alpha=0.88, zorder=2)
    ax.barh(ypos, [1.0, 1.0, 1.0], color="#E4DCCF", height=0.50, zorder=1)
    for y, t in zip(ypos, texts):
        ax.text(0.5, y, t, ha="center", va="center", fontsize=17,
                color="#FFFFFF", fontweight="bold", zorder=3)
    ax.set_yticks(ypos)
    ax.set_yticklabels(labels, fontsize=10.5, color=INK)
    ax.set_xlim(0, 1.18)
    ax.set_ylim(-0.6, 2.6)
    ax.set_xticks([])
    ax.tick_params(axis="y", length=0)
    ax.set_title("1 分钟涌入 200 个会话：全部出现持续 thrash", fontsize=13.2,
                 color=INK, loc="left", pad=12, fontweight="bold")
    ax.text(0.0, -0.17, "几乎到结束都没有缓存命中；TP4 32B 的 8 次中 5 次符合队列增长规则",
            transform=ax.transAxes, fontsize=9.6, color=GREY, va="top")
    clean(ax)

    ax2 = axes[1]
    rows = ["中位会话延迟", "未命中 prefill token"]
    lo = [20.8, 9.5]
    hi = [35.4, 25.9]
    ypos2 = [1, 0]
    ax2.barh(ypos2, [40, 40], color="#E4DCCF", height=0.42, zorder=1)
    for y, a, b, col in zip(ypos2, lo, hi, [RED, TEAL]):
        ax2.barh(y, b - a, left=a, color=col, height=0.42, zorder=2)
        ax2.text(a - 0.9, y, f"{a}×", ha="right", va="center", fontsize=14,
                 color=INK, fontweight="bold")
        ax2.text(b + 0.9, y, f"{b}×", ha="left", va="center", fontsize=14,
                 color=INK, fontweight="bold")
    ax2.set_yticks(ypos2)
    ax2.set_yticklabels(rows, fontsize=11, color=INK)
    ax2.set_xlim(0, 42)
    ax2.set_ylim(-0.65, 1.65)
    ax2.set_xlabel("相对加并发上限（session cap）对照组的放大倍数", fontsize=10, color=GREY)
    ax2.tick_params(axis="x", colors=GREY, labelsize=9)
    ax2.tick_params(axis="y", length=0)
    ax2.set_title("延迟与重算量都被放大数十倍", fontsize=13.2, color=INK,
                  loc="left", pad=12, fontweight="bold")
    ax2.text(0.0, -0.19, "范围来自达到统计的运行；延迟为会话中位数，不是每个请求的倍数",
             transform=ax2.transAxes, fontsize=9.6, color=GREY, va="top")
    clean(ax2)

    save(f, "01-surge-collapse.png")


# ---------- 03 稳定阈值：all-miss 容量 + 细切边界 ----------
def chart_03():
    f, axes = plt.subplots(1, 2, figsize=(13.0, 5.4), facecolor=BG,
                           gridspec_kw={"width_ratios": [1.18, 1]})
    f.subplots_adjust(wspace=0.28)

    ax = axes[0]
    x = [0, 1.6]
    ax.set_xlim(0, 1.65)
    ax.set_ylim(0, 1.05)
    # 区域底色
    ax.add_patch(Rectangle((0, 0), 1.0055, 1.05, color=TEAL, alpha=0.10, zorder=0))
    ax.add_patch(Rectangle((1.0055, 0), 1.65 - 1.0055, 1.05, color=RED, alpha=0.09, zorder=0))
    # 示意命中率曲线（阈值附近塌落）
    xs = [0.30, 0.55, 0.80, 0.92, 0.97, 1.00, 1.03, 1.06, 1.20, 1.55]
    ys = [0.88, 0.88, 0.85, 0.78, 0.55, 0.28, 0.08, 0.03, 0.02, 0.02]
    ax.plot(xs, ys, color=INK, lw=2.4, zorder=4)
    ax.fill_between(xs, ys, color=INK, alpha=0.05, zorder=2)
    ax.axvline(1.0, color=GREY, lw=1.4, ls=(0, (5, 4)), zorder=3)
    ax.axvline(1.0055, color=RED, lw=2.2, zorder=5)
    ax.axvspan(0.9709, 1.0371, color=GOLD, alpha=0.20, zorder=1)
    ax.axvline(1.019, color=BLUE, lw=1.6, ls=(0, (2, 3)), zorder=4)
    ax.text(1.045, 0.74, "1.0055×\n细切边界", ha="left", va="center", fontsize=10.2,
            color=RED, fontweight="bold", linespacing=1.3)
    ax.text(1.045, 0.49, "1.019×\n深队列速度", ha="left", va="center", fontsize=9.4,
            color=BLUE, linespacing=1.25)
    ax.text(0.36, 0.95, "阈值以下：follow-up 命中，队列可排空", fontsize=10.0,
            color=TEAL, ha="center", va="top")
    ax.text(1.33, 0.94, "阈值以上：命中停止，\n队列持续线性增长", fontsize=10.2,
            color=RED, ha="center", va="top", linespacing=1.3)
    ax.set_xticks([0.5, 0.8, 1.0, 1.2, 1.5])
    ax.set_xticklabels(["0.5×", "0.8×", "1.0×", "1.2×", "1.5×"], fontsize=9.5)
    ax.set_yticks([])
    ax.set_xlabel("接入速率（相对 all-miss 容量）", fontsize=10, color=GREY)
    ax.set_title("稳定阈值 = all-miss 容量，与命中成本无关", fontsize=13.2,
                 color=INK, loc="left", pad=12, fontweight="bold")
    clean(ax)
    ax.text(0.0, -0.18, "图为示意；黄色带为 1.0055× 的 95% 置信区间 [0.9709, 1.0371]，跨过 1.0",
            transform=ax.transAxes, fontsize=9.4, color=GREY, va="top")

    ax2 = axes[1]
    ax2.set_xlim(0, 1)
    ax2.set_ylim(0, 1)
    ax2.set_xticks([])
    ax2.set_yticks([])
    ax2.set_title("超载时未完成请求数的增长", fontsize=13.2, color=INK,
                  loc="left", pad=12, fontweight="bold")
    ax2.set_xlabel("时间", fontsize=10, color=GREY)
    ax2.set_ylabel("未完成请求数 out(t)", fontsize=10, color=GREY)
    clean(ax2)
    # 低于阈值：锯齿排空
    t1 = [0.02, 0.10, 0.18, 0.26, 0.34, 0.42]
    q1 = [0.18, 0.38, 0.20, 0.42, 0.22, 0.46]
    ax2.plot([0.02, 0.42], [0.20, 0.20], color=TEAL, lw=2.4, zorder=3)
    ax2.plot(t1, q1, color=TEAL, lw=2.0, zorder=4)
    ax2.fill_between([0.02, 0.42], [0.20, 0.20], color=TEAL, alpha=0.10)
    ax2.text(0.22, 0.60, "λ < λ_c\n队列周而复始排空", color=TEAL, fontsize=10.2,
             ha="center", linespacing=1.35)
    # 高于阈值：线性增长
    ax2.plot([0.48, 0.94], [0.22, 0.84], color=RED, lw=2.4, zorder=4)
    ax2.fill_between([0.48, 0.94], [0.22, 0.22], [0.22, 0.84], color=RED, alpha=0.10)
    ax2.text(0.72, 0.95, "λ > λ_c\n队列线性增长", color=RED, fontsize=10.2,
             ha="center", va="top", linespacing=1.35)

    save(f, "03-all-miss-threshold.png")


# ---------- 05 边界地图 ----------
def chart_05():
    f, ax = plt.subplots(figsize=(13.0, 6.0), facecolor=BG)
    ax.set_facecolor(BG)
    ax.set_xlim(0, 1)
    ax.set_ylim(0, 1)
    ax.set_axis_off()
    ax.text(0.02, 0.965, "边界地图：这项研究能说到哪，不能说到哪",
            fontsize=15.5, color=INK, fontweight="bold", va="top")

    cols = [
        ("测了什么", TEAL, [
            "SGLang / vLLM 的 FCFS 调度",
            "7B/8B、48GB A40、4-GPU TP4 32B",
            "1 分钟涌入 200 会话；也摊到 10/30 分钟",
            "SGLang 细切边界 1.0055× all-miss\n95% CI [0.9709, 1.0371]",
            "限制并发会话 / 入口控制可防 thrash",
        ]),
        ("还没测什么", GOLD, [
            "多租户隔离、其他调度器",
            "不同缓存管理与替换策略",
            "真实生产流量是否完全复现",
            "更大模型、更高并发的外推",
            "论文为 v1 预印本，待第三方独立验证",
        ]),
        ("不能外推什么", RED, [
            "不能说“前缀缓存没用”",
            "20.8–35.4× 不是每个请求的延迟",
            "1.0055× 不是普适常数（CI 跨 1）",
            "9.5–25.9× 不是延迟倍数，\n是未命中 prefill token 的放大",
            "不能把模型收益与调度失效混为一谈",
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
                fontsize=13.5, color="#FFFFFF", fontweight="bold")
        y = 0.70
        for it in items:
            for j, ln in enumerate(it.split("\n")):
                ax.text(x + 0.022, y, "·" if j == 0 else " ", fontsize=12,
                        color=col, va="top")
                ax.text(x + 0.050, y, ln, fontsize=9.7, color=INK, va="top")
                y -= 0.041
            y -= 0.040

    ax.text(0.03, 0.035,
            "结论只在论文覆盖的引擎、调度与负载形态里成立：先看承载底线，再谈缓存策略。",
            fontsize=11.2, color=INK)
    save(f, "05-boundary-map.png")


if __name__ == "__main__":
    import os
    os.chdir(os.path.dirname(os.path.abspath(__file__)))
    chart_01()
    chart_03()
    chart_05()
    print("done")
