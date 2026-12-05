#!/usr/bin/env python3
"""本篇脚本图 3 张（数字只走脚本轨，AI 图不承载数字）。

- 01-pruning-ledger.png   按域剪 vs 随机剪 25% 的困惑度涨幅（7.4/14.5 vs 51.6/52.9）
- 02-routing-geometry.png 同一题不同解法 → 激活专家重合 60%（Jaccard, top-p=0.8）
- 03-ppl-vs-acc.png       25% 剪枝下困惑度只涨 7~15%，准确率掉 6.9~12.8 点

数字来源：
- Laying Off Experts, arXiv:2612.01722v1 §4.4 + Fig 4（PPL）、Fig 3（准确率）、Table 2（显存）
- The Myth of Expert Specialization, arXiv:2604.09780v1 Fig 6 + §5.1（overlap 60%）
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
    ax.tick_params(colors=INK, labelsize=12)
    ax.grid(axis="y", color=GRID, lw=0.9, zorder=0)
    ax.set_axisbelow(True)


def fig_pruning_ledger(out="01-pruning-ledger.png"):
    fig, ax = plt.subplots(figsize=(9.6, 4.8), dpi=200, facecolor=BG)
    _style(ax)

    groups = ["生物医学", "法律"]
    domain = [7.4, 14.5]
    random = [51.6, 52.9]

    x = [0, 1]
    w = 0.32
    b1 = ax.bar([i - w / 2 - 0.02 for i in x], domain, w, color=TEAL,
                label="按领域剪 25%", zorder=3)
    b2 = ax.bar([i + w / 2 + 0.02 for i in x], random, w, color=RED,
                label="随机剪 25%", zorder=3)

    for bars, vals in ((b1, domain), (b2, random)):
        for b, v in zip(bars, vals):
            ax.text(b.get_x() + b.get_width() / 2, v + 1.4, f"+{v}%" if v < 20 else f"+{v}%",
                    ha="center", va="bottom", fontsize=15, weight="bold", color=INK)

    ax.set_xticks(x)
    ax.set_xticklabels(groups, fontsize=14)
    ax.set_ylabel("域内困惑度涨幅", fontsize=13, color=INK)
    ax.set_ylim(0, 62)
    ax.legend(frameon=False, fontsize=13, loc="upper left")
    ax.set_title("同样剪掉四分之一专家，域内困惑度涨了多少", fontsize=16,
                 color=INK, pad=14, weight="bold")
    fig.text(0.99, 0.012, "OLMoE-1B-7B · 64 专家 top-8 · arXiv:2612.01722 §4.4 / Fig 4",
             ha="right", fontsize=9.5, color=GREY)
    fig.tight_layout(rect=[0, 0.035, 1, 1])
    fig.savefig(out, facecolor=BG)
    plt.close(fig)


def fig_routing_geometry(out="02-routing-geometry.png"):
    fig, ax = plt.subplots(figsize=(9.6, 4.4), dpi=200, facecolor=BG)
    _style(ax)

    labels = ["同一模型\n解不同题", "不同模型\n解同一题"]
    vals = [60, 60]
    bars = ax.bar(labels, vals, width=0.34, color=[GREY, GOLD], zorder=3)
    for b, v in zip(bars, vals):
        ax.text(b.get_x() + b.get_width() / 2, v + 1.8, "约 60%",
                ha="center", va="bottom", fontsize=17, weight="bold", color=INK)

    ax.set_ylim(0, 100)
    ax.set_ylabel("激活专家重合度（Jaccard）", fontsize=13, color=INK)
    ax.set_title("同一道题换个解法，激活的专家只重合六成", fontsize=16,
                 color=INK, pad=14, weight="bold")
    fig.text(0.99, 0.012,
             "同一被分析 MoE 内 · top-p=0.8 · 30 题 × 4 seeds × 3 个 MoE · arXiv:2604.09780 Fig 6 / §5.1",
             ha="right", fontsize=9.5, color=GREY)
    fig.tight_layout(rect=[0, 0.035, 1, 1])
    fig.savefig(out, facecolor=BG)
    plt.close(fig)


def fig_ppl_vs_acc(out="03-ppl-vs-acc.png"):
    fig, ax = plt.subplots(figsize=(9.6, 4.8), dpi=200, facecolor=BG)
    _style(ax)

    labels = ["生物医学", "法律"]
    ppl = [7.4, 14.5]
    acc = [-9.6, -7.7]

    x = [0, 1]
    w = 0.32
    b1 = ax.bar([i - w / 2 - 0.02 for i in x], ppl, w, color=TEAL,
                label="困惑度变化（越低越好，涨为正）", zorder=3)
    b2 = ax.bar([i + w / 2 + 0.02 for i in x], acc, w, color=RED,
                label="准确率变化（掉为负）", zorder=3)

    for b, v in zip(b1, ppl):
        ax.text(b.get_x() + b.get_width() / 2, v + 1.0, f"+{v:.1f}%",
                ha="center", va="bottom", fontsize=14, weight="bold", color=INK)
    for b, v in zip(b2, acc):
        ax.text(b.get_x() + b.get_width() / 2, v - 1.0, f"{v:.1f} 点",
                ha="center", va="top", fontsize=14, weight="bold", color=INK)

    ax.axhline(0, color=INK, lw=1.1, zorder=4)
    ax.set_xticks(x)
    ax.set_xticklabels(labels, fontsize=14)
    ax.set_ylim(-15, 20)
    ax.set_ylabel("变化幅度", fontsize=13, color=INK)
    ax.legend(frameon=False, fontsize=12, loc="upper left")
    ax.set_title("困惑度只涨 7~15%，准确率却掉了 7~10 点", fontsize=16,
                 color=INK, pad=14, weight="bold")
    fig.text(0.99, 0.012,
             "同一 25% 剪枝设置 · activation rate · arXiv:2612.01722 Fig 3 / Fig 4",
             ha="right", fontsize=9.5, color=GREY)
    fig.tight_layout(rect=[0, 0.035, 1, 1])
    fig.savefig(out, facecolor=BG)
    plt.close(fig)


if __name__ == "__main__":
    fig_pruning_ledger()
    fig_routing_geometry()
    fig_ppl_vs_acc()
    print("✅ 3 张脚本图已生成")


def fig_config_table(out="04-config-table.png"):
    rows = [
        ("DeepSeek-V4-Pro", "384", "6 + 1 共享", "noaux_tc", "sqrtsoftplus"),
        ("Kimi K3", "896", "16 + 2 共享", "noaux_tc", "sigmoid"),
        ("GLM-5.3-Flash", "288", "8 + 1 共享", "noaux_tc", "sigmoid"),
        ("Qwen3.8-Flash-Next", "512", "10 + 1 共享", "aux loss 0.001", "—"),
    ]
    cols = ["模型", "路由专家数", "每 token 激活", "均衡方式", "打分函数"]
    fig, ax = plt.subplots(figsize=(10.2, 3.9), dpi=200, facecolor=BG)
    ax.set_facecolor(BG)
    ax.axis("off")
    ax.set_title("四家旗舰的路由配置：只有 Qwen 还在用辅助损失", fontsize=15,
                 color=INK, pad=16, weight="bold", loc="left")

    widths = [0.30, 0.16, 0.20, 0.20, 0.20]
    xs = [0.0]
    for w in widths[:-1]:
        xs.append(xs[-1] + w)

    y0 = 0.80
    dy = 0.175
    for j, c in enumerate(cols):
        ax.text(xs[j] + 0.012, y0 + 0.075, c, fontsize=12.5, weight="bold",
                color=INK, transform=ax.transAxes, va="center")
    ax.plot([0.0, 1.0], [y0 + 0.028, y0 + 0.028], color=INK, lw=1.2,
            transform=ax.transAxes, clip_on=False)

    for i, row in enumerate(rows):
        y = y0 - dy * (i + 1) + 0.02
        for j, cell in enumerate(row):
            color = GOLD if (j == 3 and "aux" in cell) else INK
            weight = "bold" if (j == 3 and "aux" in cell) else "normal"
            ax.text(xs[j] + 0.012, y, cell, fontsize=12, color=color, weight=weight,
                    transform=ax.transAxes, va="center")
        if i < len(rows) - 1:
            ax.plot([0.0, 1.0], [y - 0.055, y - 0.055], color=GRID, lw=0.9,
                    transform=ax.transAxes, clip_on=False)

    fig.text(0.995, 0.015,
             "字段取自各家公开 config.json（2026-12-04 检索）· config 只证专家数与路由方式，不证专家语义",
             ha="right", fontsize=9.5, color=GREY)
    fig.tight_layout(rect=[0.005, 0.045, 1, 1])
    fig.savefig(out, facecolor=BG)
    plt.close(fig)


if __name__ == "__main__":
    fig_config_table()
    print("✅ 04-config-table.png 已生成")
