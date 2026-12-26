#!/usr/bin/env python3
"""本篇脚本图（数字全部来自 arXiv:2612.15118v2 / 2612.28565v1，2026-12-26 抓 arXiv HTML/PDF 复核）。

- 01-controlled-showdown.png  受控对决：encoder-based vs native 五组主指标（Table 8）
- 02-reading-interventions.png 读法干预：四种改法都补不上差距（Table 8 + Fig 6）
- 03-depth-budget.png          深度预算：编码层位 7/14/20/24/28 的 PPL + 截断/注入层位（Fig 8 + Table 2）
- 05-boundary-map.png          适用边界：测了什么 / 还没测什么 / 不能外推什么
- 06-arch-compare.png          三种架构：encoder-based / native 带预缓冲 / native 无预缓冲（Fig 1 重绘）
- 07-distill-gap.png           蒸馏前后 native vs encoder-based（Table 8；PPL 由 NLL 换算 exp）
- 08-public-encoding-reading.png 公开模型编码深度 vs 读图深度（Table 4）
- 09-pilot-1p7b.png            1.7B pilot：CLIP vs native 的 POPE / MMVP（Table 5）
"""
import math
import os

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

INK = "#1F2328"
GREY = "#666A73"
RED = "#B83A2D"
TEAL = "#0B7A6E"
GOLD = "#C4870B"
BLUE = "#345EBB"
GRID = "#D8D2C6"
BG = "#F7F4ED"
PINK = "#E0B3AC"


def clean(ax):
    for s in ("top", "right"):
        ax.spines[s].set_visible(False)
    ax.spines["left"].set_color(GRID)
    ax.spines["bottom"].set_color(GRID)


def save(f, name):
    f.savefig(name, dpi=200, bbox_inches="tight", facecolor=BG, pad_inches=0.18)
    plt.close(f)


# ---------- 01 受控对决：五组主指标 ----------
def chart_01():
    metrics = [
        ("CAPEval\ncoverage", 45.2, 41.2, (39.5, 47.0)),
        ("CAPEval\nprecision", 47.2, 40.3, (38.5, 49.5)),
        ("PPL ↓", 76.2, 107.1, (60, 118)),
        ("POPE\nAUROC", 72.2, 70.3, (69.0, 73.5)),
        ("SugarCrepe\naccuracy", 75.2, 72.1, (70.5, 76.6)),
    ]
    f, axes = plt.subplots(1, 5, figsize=(14.4, 5.2), facecolor=BG)
    f.subplots_adjust(wspace=0.34, top=0.80, bottom=0.16)
    for i, (name, enc, nat, ylim) in enumerate(metrics):
        ax = axes[i]
        ax.set_facecolor(BG)
        xs = [0, 1]
        vals = [nat, enc]
        cols = [RED, TEAL]
        ax.bar(xs, vals, width=0.56, color=cols, zorder=2)
        for x, v in zip(xs, vals):
            ax.text(x, v + (ylim[1] - ylim[0]) * 0.035, f"{v}", ha="center",
                    va="bottom", fontsize=12.5, color=INK, fontweight="bold")
        ax.set_ylim(*ylim)
        ax.set_xlim(-0.62, 1.62)
        ax.set_xticks(xs)
        ax.set_xticklabels(["native", "encoder"], fontsize=10, color=GREY)
        ax.tick_params(axis="y", colors=GREY, labelsize=8.6)
        ax.set_title(name, fontsize=12.0, color=INK, pad=10)
        clean(ax)
    axes[0].set_ylabel("指标值（PPL 越低越好，其余越高越好）", fontsize=9.0, color=GREY)
    f.text(0.02, 0.975, "同一套视觉层、同一批图文、同样 28 层：五项指标 encoder-based 全面领先",
           fontsize=14.6, color=INK, fontweight="bold", va="top")
    f.text(0.02, 0.01,
           "红=native（把同一套视觉层留在 LM 内）  青=encoder-based（放在 LM 前）  "
           "数据：论文 Table 8（蒸馏后，Qwen3-0.6B，~1.3M 长 caption 对，仅 caption loss）",
           fontsize=8.4, color=GREY)
    save(f, "01-controlled-showdown.png")


# ---------- 02 读法干预：四种改法都补不上差距 ----------
def chart_02():
    rows = [
        ("native（基线）", 41.2, 40.3, 107.1),
        ("+ 额外输出投影", 44.6, 42.6, 104.2),
        ("+ separate softmax", 42.8, 44.7, 98.9),
        ("+ 同投影联合 softmax", 42.1, 44.5, 102.3),
        ("+ learned reading depth", 40.6, 40.5, 105.4),
    ]
    panels = [("CAPEval coverage", 0, (39, 48.5), 45.2),
              ("CAPEval precision", 1, (38.5, 49.5), 47.2),
              ("PPL ↓", 2, (70, 112), 76.2)]
    f, axes = plt.subplots(1, 3, figsize=(14.6, 5.6), facecolor=BG,
                           gridspec_kw={"width_ratios": [1.35, 1.25, 1.15]})
    f.subplots_adjust(wspace=0.14, top=0.80, bottom=0.16)
    ypos = list(range(len(rows)))[::-1]
    for j, (title, k, xlim, enc_v) in enumerate(panels):
        ax = axes[j]
        ax.set_facecolor(BG)
        ax.set_xlim(*xlim)
        ax.set_ylim(-0.65, len(rows) - 0.35)
        ax.axvline(enc_v, color=TEAL, lw=1.6, ls=(0, (5, 4)), zorder=3)
        for i, row in enumerate(rows):
            y = ypos[i]
            v = row[k + 1]
            ax.hlines(y, min(enc_v, v), max(enc_v, v), color=GRID, lw=3, zorder=1)
            ax.scatter([v], [y], s=58, color=RED if i else "#7A2F26", zorder=5)
            off = (xlim[1] - xlim[0]) * 0.035
            ha = "left" if v >= enc_v else "right"
            ax.text(v + (off if ha == "left" else -off), y, f"{v}", va="center",
                    ha=ha, fontsize=10.4, color=INK, fontweight="bold")
        ax.set_title(f"{title}（虚线 = encoder-based {enc_v}）", fontsize=11.6,
                     color=INK, pad=10)
        ax.tick_params(axis="x", colors=GREY, labelsize=8.8)
        ax.set_yticks(ypos)
        if j == 0:
            ax.set_yticklabels([r[0] for r in rows], fontsize=10.2, color=INK)
        else:
            ax.set_yticklabels([])
        ax.tick_params(axis="y", length=0)
        clean(ax)
    f.text(0.02, 0.975, "改读法补不上差距：四种干预都不顶用",
           fontsize=14.8, color=INK, fontweight="bold", va="top")
    f.text(0.02, 0.01,
           "separate softmax 把图像贡献衰减从 7.9 倍压到 1.5 倍（1.46 倍），PPL 仍 98.9（离 76.2 很远）"
           "  ·  数据：论文 Table 8 + Fig 6",
           fontsize=8.6, color=GREY)
    save(f, "02-reading-interventions.png")


# ---------- 03 深度预算 ----------
def chart_03():
    f, axes = plt.subplots(1, 2, figsize=(14.6, 5.8), facecolor=BG,
                           gridspec_kw={"width_ratios": [1.12, 1], "wspace": 0.62})
    f.subplots_adjust(top=0.82, bottom=0.17)

    ax = axes[0]
    ax.set_facecolor(BG)
    layers = [7, 14, 20, 24, 28]
    ppl = [115.7, 86.9, 76.8, 72.7, 77.7]
    ax.axhline(107.1, color=RED, lw=1.5, ls=(0, (5, 4)), zorder=2)
    ax.axhline(77.7, color=TEAL, lw=1.5, ls=(0, (5, 4)), zorder=2)
    ax.text(29.3, 108.8, "native 107.1", color=RED, fontsize=9.0, va="bottom", ha="right")
    ax.text(6.2, 79.2, "encoder-based 77.7", color=TEAL, fontsize=9.0, va="bottom")
    ax.plot(layers, ppl, color=INK, lw=2.4, marker="o", markersize=7, zorder=5)
    for x, y in zip(layers, ppl):
        ax.text(x, y + 2.6, f"{y}", ha="center", va="bottom", fontsize=11,
                color=INK, fontweight="bold")
    ax.axvspan(20, 28, color=TEAL, alpha=0.08, zorder=0)
    ax.set_xlim(4, 30)
    ax.set_ylim(66, 126)
    ax.set_xticks(layers)
    ax.set_xticklabels(["7", "14", "20", "24", "28（末层）"], fontsize=9.6)
    ax.set_xlabel("语言层拿到哪一层的图像 token（encoder 层号）", fontsize=10, color=GREY)
    ax.set_ylabel("caption PPL ↓", fontsize=10, color=GREY)
    ax.set_title("编码要深：到第 20 层才追平末层，24 层甚至略好", fontsize=12.4,
                 color=INK, loc="left", pad=12, fontweight="bold")
    ax.text(0.0, -0.21, "视觉编码大约占掉 28 层中的 20 层；数据：论文 Fig 8",
            transform=ax.transAxes, fontsize=8.6, color=GREY, va="top")
    clean(ax)

    ax2 = axes[1]
    ax2.set_facecolor(BG)
    rows = [
        ("encoder-based 基线", 77.7, TEAL),
        ("前 14 层不读图", 89.5, RED),
        ("图像第 15 层才进语言层", 100.5, RED),
        ("native 基线", 107.1, "#7A2F26"),
        ("native 第 15 层才切换", 114.5, "#7A2F26"),
    ]
    ypos = list(range(len(rows)))[::-1]
    for y, (name, v, col) in zip(ypos, rows):
        ax2.barh(y, v, height=0.52, color=col, alpha=0.85, zorder=2)
        ax2.text(v + 1.4, y, f"{v}", va="center", ha="left", fontsize=10.4,
                 color=INK, fontweight="bold")
    ax2.set_yticks(ypos)
    ax2.set_yticklabels([r[0] for r in rows], fontsize=9.4, color=INK)
    ax2.set_xlim(0, 132)
    ax2.set_ylim(-0.7, len(rows) - 0.3)
    ax2.tick_params(axis="y", length=0)
    ax2.tick_params(axis="x", colors=GREY, labelsize=8.8)
    ax2.set_xlabel("caption PPL ↓", fontsize=10, color=GREY)
    ax2.set_title("截断编码、语言处理、读图任一步都掉分", fontsize=12.4,
                  color=INK, loc="left", pad=12, fontweight="bold")
    ax2.text(0.0, -0.21, "数据：论文 Table 2（共享权重 encoder-based 模型与 native 对照）",
             transform=ax2.transAxes, fontsize=8.6, color=GREY, va="top")
    clean(ax2)

    f.text(0.02, 0.975, "28 层里的深度预算：编码、语言处理、读图互相挤占",
           fontsize=14.8, color=INK, fontweight="bold", va="top")
    save(f, "03-depth-budget.png")


# ---------- 05 边界地图 ----------
def chart_05():
    f, ax = plt.subplots(figsize=(13.0, 6.2), facecolor=BG)
    ax.set_facecolor(BG)
    ax.set_xlim(0, 1)
    ax.set_ylim(0, 1)
    ax.set_axis_off()
    ax.text(0.02, 0.975, "边界地图：这项研究能说到哪，不能说到哪",
            fontsize=15.0, color=INK, fontweight="bold", va="top")

    cols = [
        ("测了什么", TEAL, [
            "同一 Qwen3-0.6B（28 层）+ 同一套视觉层",
            "~1.3M 长 caption 对、仅 caption loss",
            "encoder-based vs native 五组指标",
            "四种读法干预 + 深度截断/注入",
            "公开 native 模型逐层探针",
            "1.7B pilot：CLIP 1k step vs native 20k",
        ]),
        ("还没测什么", GOLD, [
            "只有 0.6B 受控 + 1.7B 小规模 pilot",
            "论文无代码，数字自报未复现",
            "没有跨规模的 scaling law",
            "图像 token 用 image-specific 参数",
            "SightLine 补充材料未公开，仅旁证",
            "更多任务与更大模型未覆盖",
        ]),
        ("不能外推什么", RED, [
            "不能得出“native 路线已死”",
            "不能得出“encoder-based 永远更强”",
            "1.7B pilot 的 84.5 vs 53.4、\n61.7 vs 53.0 不是主表五组指标",
            "不能把 0.6B 玩具模型的受控结果\n直接和生产多模态模型对比",
            "PPL 越低越好：76.2 优于 107.1",
            "结论不能替所有多模态架构下定论",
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
                ax.text(x + 0.050, y, ln, fontsize=9.3, color=INK, va="top")
                y -= 0.040
            y -= 0.040

    ax.text(0.03, 0.035,
            "结论只在这组受控对照与公开模型探针的范围内成立：同一份 28 层，先算清深度预算。",
            fontsize=11.0, color=INK)
    save(f, "05-boundary-map.png")


# ---------- 06 三种架构（Fig 1 重绘） ----------
def box(ax, x, y, w, h, text, fc, ec, fs=10.0, color=INK):
    ax.add_patch(FancyBboxPatch((x, y), w, h,
                                boxstyle="round,pad=0.006,rounding_size=0.02",
                                fc=fc, ec=ec, lw=1.4))
    ax.text(x + w / 2, y + h / 2, text, ha="center", va="center",
            fontsize=fs, color=color)


def arrow(ax, x1, y1, x2, y2):
    ax.add_patch(FancyArrowPatch((x1, y1), (x2, y2), arrowstyle="-|>",
                                 mutation_scale=12, color=GREY, lw=1.6))


def chart_06():
    f, ax = plt.subplots(figsize=(13.6, 5.6), facecolor=BG)
    ax.set_facecolor(BG)
    ax.set_xlim(0, 1)
    ax.set_ylim(0, 1)
    ax.set_axis_off()
    f.subplots_adjust(left=0.02, right=0.98, top=0.82, bottom=0.02)

    cols = [(0.02, "encoder-based（编码器在 LM 前）"),
            (0.36, "native + pre-buffer（先编码再进 LM）"),
            (0.70, "native 无 pre-buffer（同一叠层全干）")]

    for x, title in cols:
        ax.text(x + 0.14, 0.95, title, ha="center", va="top", fontsize=10.6,
                color=INK, fontweight="bold")
        # 顶部语言模型
        box(ax, x, 0.80, 0.28, 0.10, "语言模型", "#DCE7F5", BLUE, fs=11.0)

    # (a) encoder-based：图像 → 视觉编码器 → 连接器 → LM；文本 → LM
    x = 0.02
    box(ax, x + 0.08, 0.56, 0.12, 0.10, "连接器", "#FAF3E8", GOLD, fs=9.6)
    box(ax, x + 0.05, 0.30, 0.18, 0.12, "视觉编码器", PINK, RED, fs=9.8)
    arrow(ax, x + 0.14, 0.42, x + 0.14, 0.56)
    arrow(ax, x + 0.14, 0.66, x + 0.14, 0.80)
    ax.text(x + 0.14, 0.25, "图像", ha="center", va="top", fontsize=9.6, color=GREY)
    arrow(ax, x + 0.14, 0.265, x + 0.14, 0.30)
    arrow(ax, x + 0.24, 0.36, x + 0.24, 0.80)
    ax.text(x + 0.265, 0.52, "文本", fontsize=9.8, color=GREY, ha="left")
    ax.text(x + 0.14, 0.12, "图像先过独立视觉编码器 → 连接器 → 语言模型",
            ha="center", va="bottom", fontsize=8.4, color=GREY)

    # (b) native + pre-buffer
    x = 0.36
    ax.add_patch(FancyBboxPatch((x + 0.015, 0.30), 0.25, 0.40,
                                boxstyle="round,pad=0.008,rounding_size=0.02",
                                fc="none", ec=GREY, lw=1.2, ls=(0, (4, 3))))
    ax.text(x + 0.03, 0.645, "pre-buffer", fontsize=8.6, color=GREY)
    box(ax, x + 0.05, 0.315, 0.18, 0.075, "视觉编码器", PINK, RED, fs=9.4)
    box(ax, x + 0.05, 0.42, 0.18, 0.075, "连接器", "#FAF3E8", GOLD, fs=9.2)
    box(ax, x + 0.05, 0.525, 0.18, 0.075, "语言层", "#DCE7F5", BLUE, fs=9.2)
    arrow(ax, x + 0.14, 0.265, x + 0.14, 0.315)
    arrow(ax, x + 0.14, 0.39, x + 0.14, 0.42)
    arrow(ax, x + 0.14, 0.495, x + 0.14, 0.525)
    arrow(ax, x + 0.14, 0.60, x + 0.14, 0.80)
    ax.text(x + 0.14, 0.245, "图像", ha="center", va="top", fontsize=9.6, color=GREY)
    arrow(ax, x + 0.285, 0.36, x + 0.285, 0.80)
    ax.text(x + 0.30, 0.52, "文本", fontsize=9.8, color=GREY, ha="left")
    ax.text(x + 0.14, 0.12, "图像先在预缓冲层编码完，再进语言模型",
            ha="center", va="bottom", fontsize=8.4, color=GREY)

    # (c) native 无 pre-buffer：图像与文本进同一叠共享层
    x = 0.70
    ax.add_patch(FancyBboxPatch((x + 0.02, 0.30), 0.24, 0.42,
                                boxstyle="round,pad=0.008,rounding_size=0.02",
                                fc="#FFF6EC", ec=RED, lw=1.3))
    ax.text(x + 0.14, 0.63, "同一叠层（共享）", ha="center", va="center",
            fontsize=9.4, color=INK, fontweight="bold")
    ax.text(x + 0.14, 0.53, "视觉编码", ha="center", va="center",
            fontsize=9.2, color=RED)
    ax.text(x + 0.14, 0.44, "语言处理", ha="center", va="center",
            fontsize=9.2, color=BLUE)
    ax.text(x + 0.14, 0.35, "文本读图", ha="center", va="center",
            fontsize=9.2, color=INK)
    arrow(ax, x + 0.14, 0.72, x + 0.14, 0.80)
    ax.text(x + 0.14, 0.25, "图像 + 文本", ha="center", va="top", fontsize=9.6,
            color=GREY)
    arrow(ax, x + 0.14, 0.265, x + 0.14, 0.30)
    ax.text(x + 0.14, 0.12, "同一叠 28 层里，编码、语言处理、读图互相抢层",
            ha="center", va="bottom", fontsize=8.4, color=GREY)

    f.text(0.02, 0.985, "三种组织方式：视觉编码放在语言模型前面，还是塞进语言模型里面（论文 Fig 1 重绘）",
           fontsize=13.4, color=INK, fontweight="bold", va="top")
    save(f, "06-arch-compare.png")


# ---------- 07 蒸馏前后 ----------
def chart_07():
    f, axes = plt.subplots(1, 3, figsize=(13.6, 5.2), facecolor=BG)
    f.subplots_adjust(wspace=0.30, top=0.80, bottom=0.17)

    panels = [
        ("CAPEval coverage", (35.2, 41.2), (32.1, 45.2), (28, 49)),
        ("CAPEval precision", (26.9, 40.3), (26.6, 47.2), (20, 52)),
    ]
    for j, (title, nat, enc, ylim) in enumerate(panels):
        ax = axes[j]
        ax.set_facecolor(BG)
        xs = [0, 1]
        ax.plot(xs, nat, color=RED, lw=2.2, marker="o", markersize=7, label="native")
        ax.plot(xs, enc, color=TEAL, lw=2.2, marker="o", markersize=7,
                label="encoder-based")
        for x, v in zip(xs, nat):
            ax.text(x, v - 2.2, f"{v}", ha="center", va="top", fontsize=10.5,
                    color=RED, fontweight="bold")
        for x, v in zip(xs, enc):
            ax.text(x, v + 2.0, f"{v}", ha="center", va="bottom", fontsize=10.5,
                    color=TEAL, fontweight="bold")
        ax.set_xlim(-0.35, 1.35)
        ax.set_ylim(*ylim)
        ax.set_xticks(xs)
        ax.set_xticklabels(["蒸馏前", "蒸馏后"], fontsize=9.8)
        ax.set_title(title, fontsize=12.2, color=INK, pad=10)
        ax.tick_params(axis="y", colors=GREY, labelsize=8.6)
        if j == 0:
            ax.set_ylabel("分数（越高越好）", fontsize=9.2, color=GREY)
            ax.legend(fontsize=8.8, frameon=False, loc="lower right")
        clean(ax)

    ax = axes[2]
    ax.set_facecolor(BG)
    nat_none = math.exp(4.833)
    enc_none = math.exp(4.860)
    xs = [0, 1]
    ax.plot(xs, [nat_none, math.exp(4.674)], color=RED, lw=2.2, marker="o",
            markersize=7, label="native")
    ax.plot(xs, [enc_none, math.exp(4.334)], color=TEAL, lw=2.2, marker="o",
            markersize=7, label="encoder-based")
    ax.text(1, math.exp(4.674) + 4, "107.1", ha="center", va="bottom", fontsize=10.5,
            color=RED, fontweight="bold")
    ax.text(1, math.exp(4.334) - 1.6, "76.2", ha="center", va="top", fontsize=10.5,
            color=TEAL, fontweight="bold")
    ax.text(0, nat_none - 3.5, "125.6", ha="center", va="top", fontsize=9.2, color=RED)
    ax.text(0, enc_none + 3.5, "129.0", ha="center", va="bottom", fontsize=9.2, color=TEAL)
    ax.set_xlim(-0.35, 1.35)
    ax.set_ylim(60, 148)
    ax.set_xticks(xs)
    ax.set_xticklabels(["蒸馏前", "蒸馏后"], fontsize=9.8)
    ax.set_title("caption PPL ↓", fontsize=12.2, color=INK, pad=10)
    ax.tick_params(axis="y", colors=GREY, labelsize=8.6)
    clean(ax)

    f.text(0.02, 0.975, "蒸馏前后：同一套视觉层，放在 LM 前 vs LM 内",
           fontsize=14.6, color=INK, fontweight="bold", va="top")
    f.text(0.02, 0.01,
           "数据：论文 Table 8；PPL 由 caption NLL 换算（exp），蒸馏前的 125.6 / 129.0 为换算值",
           fontsize=8.4, color=GREY)
    save(f, "07-distill-gap.png")


# ---------- 08 公开模型：编码深度 vs 读图深度 ----------
def chart_08():
    data = [
        ("NEO1.0-2B", 0.23, 0.60, 0.60),
        ("NEO1.0-9B", 0.12, 0.57, 0.60),
        ("NEO1.5-2B", 0.23, 0.60, 0.63),
        ("NEO1.5-9B", 0.12, 0.57, 0.60),
        ("SAIL-7B", 0.53, 0.59, 0.59),
        ("Gemma-4-12B", 0.15, 0.48, 0.50),
        ("Mono-InternVL-2B", 0.46, 0.46, 0.54),
        ("EVEv2-7B", 0.61, 0.71, 0.64),
        ("Fuyu-8B", 0.50, None, None),
    ]
    f, ax = plt.subplots(figsize=(13.2, 5.8), facecolor=BG)
    f.subplots_adjust(left=0.16, top=0.84, bottom=0.16)
    ax.set_facecolor(BG)
    ypos = list(range(len(data)))[::-1]
    ax.axvspan(0.46, 0.71, color=GOLD, alpha=0.12, zorder=0)
    ax.text(0.585, len(data) - 0.25, "全部公开模型读图集中带 0.46–0.71", ha="center",
            va="bottom", fontsize=9.4, color=GOLD, fontweight="bold")
    for y, (name, enc, suf, pre) in zip(ypos, data):
        ax.scatter([enc], [y], s=64, marker="o", color=BLUE, zorder=5)
        if suf is not None:
            ax.plot([suf], [y], marker="|", markersize=15, color=RED, zorder=5)
        if pre is not None:
            ax.plot([pre], [y], marker="|", markersize=15, color=TEAL, zorder=5)
        if suf is not None and pre is not None:
            ax.hlines(y, min(suf, pre), max(suf, pre), color=GRID, lw=2.4, zorder=1)
    ax.set_yticks(ypos)
    ax.set_yticklabels([d[0] for d in data], fontsize=9.8)
    ax.set_xlim(0, 1.0)
    ax.set_ylim(-0.7, len(data) - 0.3)
    ax.tick_params(axis="y", length=0)
    ax.tick_params(axis="x", colors=GREY, labelsize=8.8)
    ax.set_xlabel("归一化层深 ℓ/L（0=最浅，1=末层）", fontsize=10, color=GREY)
    ax.set_title("公开 native 模型：视觉特征形成得早，文本却到中层才读图",
                 fontsize=13.2, color=INK, loc="left", pad=16, fontweight="bold")
    ax.scatter([], [], s=56, color=BLUE, label="编码深度（探针达 90% 峰值）")
    ax.plot([], [], marker="|", markersize=14, color=RED, ls="none",
            label="读图深度（suffix cut 最陡）")
    ax.plot([], [], marker="|", markersize=14, color=TEAL, ls="none",
            label="读图深度（prefix cut 最陡）")
    ax.legend(fontsize=8.8, frameon=False, loc="center right",
              bbox_to_anchor=(1.0, 0.12))
    ax.text(0.0, -0.18, "数据：论文 Table 4；Fuyu-8B 无遮挡实验，故缺读图深度；NEO 带 pre-buffer",
            transform=ax.transAxes, fontsize=8.8, color=GREY, va="top")
    clean(ax)
    save(f, "08-public-encoding-reading.png")


# ---------- 09 1.7B pilot ----------
def chart_09():
    steps = [1, 3, 20]
    pope_clip = [80.2, 82.6, 84.5]
    pope_nat = [49.8, 53.2, 53.4]
    mmvp_clip = [57.7, 56.7, 61.7]
    mmvp_nat = [50.0, 50.0, 53.0]
    f, axes = plt.subplots(1, 2, figsize=(13.0, 5.4), facecolor=BG)
    f.subplots_adjust(wspace=0.24, top=0.80, bottom=0.17)
    for ax, clip, nat, title, ylim, fmt in [
        (axes[0], pope_clip, pope_nat, "POPE（0–100）", (42, 95), "{:.1f}"),
        (axes[1], mmvp_clip, mmvp_nat, "MMVP（0–100）", (44, 66), "{:.1f}"),
    ]:
        ax.set_facecolor(BG)
        ax.plot(steps, clip, color=TEAL, lw=2.4, marker="o", markersize=8,
                label="encoder-based（CLIP）")
        ax.plot(steps, nat, color=RED, lw=2.4, marker="o", markersize=8,
                label="native")
        for x, v in zip(steps, clip):
            ax.text(x, v + (ylim[1] - ylim[0]) * 0.035, fmt.format(v), ha="center",
                    va="bottom", fontsize=10.4, color=TEAL, fontweight="bold")
        for x, v in zip(steps, nat):
            ax.text(x, v - (ylim[1] - ylim[0]) * 0.035, fmt.format(v), ha="center",
                    va="top", fontsize=10.4, color=RED, fontweight="bold")
        ax.set_xticks(steps)
        ax.set_xticklabels(["1k", "3k", "20k"], fontsize=9.8)
        ax.set_xlim(0, 21.5)
        ax.set_ylim(*ylim)
        ax.set_title(title, fontsize=12.4, color=INK, pad=10)
        ax.set_xlabel("训练步数（step）", fontsize=9.6, color=GREY)
        ax.tick_params(axis="y", colors=GREY, labelsize=8.6)
        clean(ax)
    axes[0].legend(fontsize=9.2, frameon=False, loc="lower right")
    f.text(0.02, 0.975, "1.7B pilot：CLIP 编码器 1k step 已超过 native 20k step",
           fontsize=14.6, color=INK, fontweight="bold", va="top")
    f.text(0.02, 0.01,
           "同为 Qwen3-1.7B、同一批数据与训练 schedule  ·  数据：论文 Table 5 / Fig 4",
           fontsize=8.6, color=GREY)
    save(f, "09-pilot-1p7b.png")


if __name__ == "__main__":
    os.chdir(os.path.dirname(os.path.abspath(__file__)))
    chart_01()
    chart_02()
    chart_03()
    chart_05()
    chart_06()
    chart_07()
    chart_08()
    chart_09()
    print("done")
