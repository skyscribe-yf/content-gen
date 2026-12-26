#!/usr/bin/env python3
"""01-trajectory-budget.png
训练轨迹预算 vs 一个会话聊到 80 轮。数字来源（检索 2026-12-26）：
Search-R1 arXiv:2503.09516（训练 max_turns=4）；RAGEN arXiv:2504.20073（训练+评测 5 turns/10 actions）；
GiGPO arXiv:2505.10978（训练：Search-Aug QA 4 turns、WebShop 15 steps、ALFWorld 50 steps）；
SWE RL arXiv:2610.12598（训练 50→40 步，评测仍 50 步）。
"""
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib import font_manager
from matplotlib.patches import Rectangle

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
GRID = "#DCD8CE"
BG = "#F8F6F1"
MUTED = "#C8C2B6"


def clean(ax):
    for s in ("top", "right"):
        ax.spines[s].set_visible(False)
    ax.spines["left"].set_color(GRID)
    ax.spines["bottom"].set_color(GRID)


f, axes = plt.subplots(1, 2, figsize=(13.8, 5.8), facecolor=BG,
                       gridspec_kw={"width_ratios": [1.55, 1]})
f.subplots_adjust(wspace=0.26)

# -------- left: training/eval budgets --------
ax = axes[0]
rows = [
    ("Search-R1（训练 · turn）", 4, TEAL),
    ("RAGEN / StarPO（训练+评测 · turn）", 5, GOLD),
    ("GiGPO Search-Aug QA（训练 · turn）", 4, TEAL),
    ("GiGPO WebShop（训练 · step）", 15, TEAL),
    ("SWE RL（训练 · step）", 40, TEAL),
    ("GiGPO ALFWorld（训练 · step）", 50, TEAL),
    ("SWE RL（评测 · step）", 50, MUTED),
]
ypos = list(range(len(rows)))[::-1]
for y, (lab, v, col) in zip(ypos, rows):
    ax.barh(y, v, color=col, height=0.52, zorder=2)
    ax.text(v + 0.9, y, f"{v}", va="center", fontsize=13.5,
            color=INK if col != MUTED else GREY, fontweight="bold")
ax.set_yticks(ypos)
ax.set_yticklabels([r[0] for r in rows], fontsize=10.2, color=INK)
ax.set_xlim(0, 62)
ax.set_ylim(-0.75, len(rows) - 0.25)
ax.set_xlabel("训练/评测单条轨迹预算（turn 或 step）", fontsize=10, color=GREY)
ax.tick_params(axis="x", colors=GREY, labelsize=9)
ax.tick_params(axis="y", length=0)
ax.set_title("训练时单条轨迹只给 4–50 轮/步", fontsize=13.5, color=INK,
             loc="left", pad=12, fontweight="bold")
clean(ax)
ax.text(0.0, -0.22, "turn = 交互轮次，step = 环境步数；不同论文任务不同，只看量级，不横向比大小",
        transform=ax.transAxes, fontsize=9.1, color=GREY, va="top")

# -------- right: 80-turn single session vs coverage zone --------
ax2 = axes[1]
ax2.set_xlim(0, 90)
ax2.set_ylim(0, 1.0)
ax2.add_patch(Rectangle((0, 0.15), 50, 0.70, color=TEAL, alpha=0.13, zorder=0))
ax2.add_patch(Rectangle((50, 0.15), 40, 0.70, color=RED, alpha=0.10, zorder=0))
ax2.barh(0.52, 80, color=RED, height=0.30, zorder=2)
ax2.axvline(50, color=TEAL, lw=1.6, ls=(0, (4, 3)), zorder=3)
ax2.text(25, 0.92, "训练覆盖区（≤ 50 轮/步）", ha="center", fontsize=10.5,
         color=TEAL, fontweight="bold")
ax2.text(70, 0.92, "分布外区域", ha="center", fontsize=10.5,
         color=RED, fontweight="bold")
ax2.text(40, 0.52, "会话一直拖", va="center", ha="center", fontsize=13,
         color="#FFFFFF", fontweight="bold", zorder=4)
ax2.set_yticks([])
ax2.set_xlabel("会话轮次（示意）", fontsize=10, color=GREY)
ax2.tick_params(axis="x", colors=GREY, labelsize=9)
ax2.set_title("示意：一个会话拖到训练覆盖之外", fontsize=13.5, color=INK,
              loc="left", pad=12, fontweight="bold")
clean(ax2)
ax2.text(0.0, -0.22, "训练常见上限 4–50 轮/步；会话继续拉长 = 主动走出训练覆盖",
         transform=ax2.transAxes, fontsize=9.1, color=GREY, va="top")

f.savefig("01-trajectory-budget.png", dpi=200, bbox_inches="tight",
          facecolor=BG, pad_inches=0.18)
plt.close(f)
print("saved 01-trajectory-budget.png")
