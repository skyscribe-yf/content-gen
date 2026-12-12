#!/usr/bin/env python3
"""本篇脚本图 4 张（数字只走脚本轨，AI 图不承载数字）。

- 01-three-tier.png            三档验真：档①/②/③ 逐案例标 Lean 与数学家态度
- 02-benchmark-saturation.png  miniF2F 饱和：88.9 / 92.2 / 99.6 挤在高位，区分度消失
- 03-endtoend-gap.png          TCSExam 端到端：GPT-6 Astra 70.0 vs 国产 5.0–38.3
- 04-two-lanes.png             两条赛道：模型自主批量 vs 科学家带着模型

数字来源（全部来自 .grill/<slug>-research.md 已核项）：
- §三 事件时间线与验证状态（黎曼 1700 万行 / VP≠VNP 7.3 万行 / 格密码 README 限定 / 群玉四维球 PR 未跑）
- §五 国产差距（DeepSeek-Prover-V2 88.9 / Kimina 92.2 / Seed 99.6 / TCSExam 5.0、6.7、38.3、70.0 / Ghys 55 万行）
"""
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib import font_manager
from matplotlib.patches import FancyArrowPatch, FancyBboxPatch

for c in ("/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc",
          "/usr/share/fonts/opentype/noto/NotoSansCJK-Bold.ttc"):
    try:
        font_manager.fontManager.addfont(c)
    except Exception:
        pass
plt.rcParams["font.family"] = font_manager.FontProperties(
    fname="/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc").get_name()
plt.rcParams["axes.unicode_minus"] = False
# Noto Sans CJK 缺 ő(U+0151)，用 DejaVu Sans 兜底该字符
plt.rcParams["font.sans-serif"] = ["DejaVu Sans"] + plt.rcParams["font.sans-serif"]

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


def fig(w=10, h=5.8):
    f, ax = plt.subplots(figsize=(w, h), facecolor=BG)
    return f, ax


# ---------- 01 三档验真 ----------
def chart_01():
    tiers = [
        ("档①  Lean 通过 + 数学家接受", TEAL, [
            ("Erdos 单位距离（2026-05）", "九位数学家背书，Gowers 称够得上 Annals"),
            ("AlphaProof Nexus（2026-10）", "Science 同行评审，解出 9/353 个 Erdos 问题"),
        ]),
        ("机器验证过，人还没读懂", "#5B5BD6", [
            ("黎曼猜想 Lean（2026-11）", "两独立内核复核；Sernau 可读版已出；无论文"),
        ]),
        ("档②  部分成立，未整体形式化", GOLD, [
            ("OpenAI 700+ 手稿（2026-10）", "42% 顶层结果带 Lean，无整体复核"),
            ("格密码 4 篇（2026-11）", "仅渐近成立，碰不到实际参数"),
        ]),
        ("档③  自称 / 未复核", RED, [
            ("VP≠VNP（2026-11）", "仓库自述“无人复核”"),
            ("奇异四维球（2026-12）", "PR 直言 Lean 未运行"),
        ]),
    ]
    f, ax = fig(14.6, 5.6)
    ax.set_axis_off()
    ax.set_xlim(0, 14.6)
    ax.set_ylim(0, 6.2)

    col_w = 3.4
    for i, (head, color, items) in enumerate(tiers):
        x = 0.15 + i * (col_w + 0.22)
        ax.add_patch(FancyBboxPatch((x, 0.35), col_w, 4.7,
                                    boxstyle="round,pad=0.1,rounding_size=0.14",
                                    facecolor="white", edgecolor=color, linewidth=2.0))
        ax.add_patch(FancyBboxPatch((x, 4.35), col_w, 0.72,
                                    boxstyle="round,pad=0.06,rounding_size=0.1",
                                    facecolor=color, edgecolor="none"))
        ax.text(x + col_w / 2, 4.71, head, ha="center", va="center",
                fontsize=10.2, color="white", fontweight="bold")
        y = 3.72
        for name, note in items:
            ax.text(x + 0.26, y, name, ha="left", va="center",
                    fontsize=9.4, color=INK, fontweight="bold")
            ax.text(x + 0.26, y - 0.42, note, ha="left", va="center",
                    fontsize=8.3, color=GREY)
            y -= 1.18

    ax.text(0.15, 0.04, "判定标准：Lean 编译通过且数学家接受 / 机器验证但无人类理解 / 部分成立未形式化 / 模型自称或未复核",
            fontsize=8.8, color=GREY, ha="left")
    ax.text(0.15, 5.55, "同一批“攻破数学难题”的声明，验证强度差得比想象中远",
            fontsize=14.5, color=INK, fontweight="bold", ha="left")
    f.tight_layout()
    f.savefig("01-three-tier.png", dpi=170, facecolor=BG)
    plt.close(f)


# ---------- 02 miniF2F 饱和 ----------
def chart_02():
    names = ["Qwen3-8B\n（通用裸跑）", "DeepSeek-Prover-V2\n(671B)",
             "Kimina-Prover\n(72B)", "Seed-Prover\n(agent 框架)"]
    vals = [6.8, 88.9, 92.2, 99.6]
    colors = [GREY, TEAL, TEAL, TEAL]
    f, ax = fig(10, 5.8)
    bars = ax.bar(names, vals, color=colors, width=0.58, alpha=0.9)
    for b, v in zip(bars, vals):
        ax.text(b.get_x() + b.get_width() / 2, v + 1.6, f"{v}%",
                ha="center", fontsize=13, color=INK, fontweight="bold")
    ax.axhline(95, color=RED, linestyle="--", linewidth=1.6)
    ax.text(0.45, 96.4, "区分度消失", color=RED, fontsize=11, ha="left")
    ax.set_ylim(0, 112)
    ax.set_ylabel("miniF2F-test 通过率（%）", fontsize=11, color=GREY)
    _style(ax)
    ax.set_title("国产把 miniF2F 刷到 92–99.6%，这条赛道已经饱和",
                 fontsize=15, color=INK, fontweight="bold", pad=14, loc="left")
    ax.text(0, -0.19, "数据：DeepSeek-Prover-V2 arXiv:2504.21801；Kimina-Prover arXiv:2504.11354；Seed-Prover arXiv:2507.23726",
            transform=ax.transAxes, fontsize=9, color=GREY, ha="left")
    f.tight_layout()
    f.savefig("02-benchmark-saturation.png", dpi=170, facecolor=BG)
    plt.close(f)


# ---------- 03 端到端差距 ----------
def chart_03():
    names = ["GLM-5.3", "DeepSeek\nV4.1 Flash", "Kimi\nK3.1 Pro", "GPT-6\nAstra"]
    vals = [5.0, 6.7, 38.3, 70.0]
    colors = [RED, RED, "#C98A2E", TEAL]
    f, ax = fig(10, 5.8)
    bars = ax.bar(names, vals, color=colors, width=0.55, alpha=0.9)
    for b, v in zip(bars, vals):
        ax.text(b.get_x() + b.get_width() / 2, v + 1.8, f"{v}%",
                ha="center", fontsize=13, color=INK, fontweight="bold")
    ax.set_ylim(0, 82)
    ax.set_ylabel("TCSExam 端到端定理证明（%）", fontsize=11, color=GREY)
    _style(ax)
    ax.set_title("端到端定理证明：两家国产个位数，最好的 Kimi 38.3%",
                 fontsize=15, color=INK, fontweight="bold", pad=14, loc="left")
    ax.text(0, -0.19, "数据：TCSExam arXiv:2611.07962（2026-11）",
            transform=ax.transAxes, fontsize=9, color=GREY, ha="left")
    f.tight_layout()
    f.savefig("03-endtoend-gap.png", dpi=170, facecolor=BG)
    plt.close(f)


# ---------- 04 两条赛道 ----------
def chart_04():
    f, ax = fig(11.2, 6.4)
    ax.set_axis_off()
    ax.set_xlim(0, 10)
    ax.set_ylim(0, 6.4)

    def lane(x, title, sub, steps, color):
        ax.add_patch(FancyBboxPatch((x, 0.55), 4.1, 5.0,
                                    boxstyle="round,pad=0.12,rounding_size=0.18",
                                    facecolor="white", edgecolor=color, linewidth=2.2))
        ax.text(x + 2.05, 5.12, title, ha="center", fontsize=13.5,
                color=color, fontweight="bold")
        ax.text(x + 2.05, 4.62, sub, ha="center", fontsize=10, color=GREY)
        y = 3.95
        for s in steps:
            ax.add_patch(FancyBboxPatch((x + 0.35, y - 0.34), 3.4, 0.6,
                                        boxstyle="round,pad=0.06,rounding_size=0.1",
                                        facecolor=color, alpha=0.13, edgecolor="none"))
            ax.text(x + 0.55, y - 0.04, s, va="center", fontsize=10.2, color=INK)
            y -= 0.92

    lane(0.35, "海外：模型自主批量", "一条流水线跑几百个问题", [
        "模型自选开放问题",
        "自动形式化成 Lean",
        "搜索 + 编译器筛选",
        "批量产出可核验结果",
    ], TEAL)

    lane(5.55, "国产：科学家带着模型", "一个猜想，专家拆主线", [
        "数学家定方向、拆引理",
        "模型承接繁重推导",
        "SHEAF 逐行验证",
        "5 天 / 55 万行 Lean（Ghys）",
    ], GOLD)

    ax.add_patch(FancyArrowPatch((4.6, 3.0), (5.45, 3.0),
                                 arrowstyle="<->", mutation_scale=20,
                                 color=GREY, linewidth=1.8))
    ax.text(5.02, 3.3, "差的\n是这层", ha="center", fontsize=10, color=GREY)
    ax.text(0.35, 0.12, "两种模式各有价值；差距在“自动化程度”，不在“有没有做”。",
            fontsize=10.5, color=INK, ha="left")
    f.tight_layout()
    f.savefig("04-two-lanes.png", dpi=170, facecolor=BG)
    plt.close(f)




# ---------- 05 验证与生成的成本差 ----------
def chart_05():
    labels = ["Lean 编译器\n验证一段证明", "人类数学家\n同行评议", "模型生成\n一个候选证明"]
    vals = [1, 2.6e6, 60]
    colors = [TEAL, RED, GOLD]
    disp = ["秒级", "数月（~10^6 秒）", "~1 分钟"]
    f, ax = fig(10.6, 5.4)
    bars = ax.barh(labels[::-1], [v for v in vals[::-1]], color=colors[::-1],
                   height=0.5, alpha=0.9)
    ax.set_xscale("log")
    ax.set_xlim(0.5, 2e7)
    for b, d in zip(bars, disp[::-1]):
        ax.text(b.get_width() * 1.35, b.get_y() + b.get_height() / 2, d,
                va="center", fontsize=12, color=INK, fontweight="bold")
    ax.set_xlabel("耗时（秒，对数轴）", fontsize=11, color=GREY)
    _style(ax)
    ax.set_title("验证是秒级，生成是分钟级，同行评议是数月级",
                 fontsize=14.5, color=INK, fontweight="bold", pad=14, loc="left")
    ax.text(0, -0.22, "量级为示意：Lean 核验秒级；同行评议以月计；模型单次采样以分钟计。数字非实测均值。",
            transform=ax.transAxes, fontsize=8.8, color=GREY, ha="left")
    f.tight_layout()
    f.savefig("06-cost-gap.png", dpi=170, facecolor=BG)
    plt.close(f)


# ---------- 07 声明裁决漏斗 ----------
def chart_07():
    stages = [
        ("224 个公开声明", 224, TEAL),
        ("有明确结论", 19, GOLD),
        ("获确认", 14, RED),
    ]
    f, ax = fig(11.0, 4.6)
    ax.set_axis_off()
    ax.set_xlim(0, 11)
    ax.set_ylim(0, 4.6)
    ax.text(0.2, 4.15, "224 个声明，最后只有一成多被真的确认",
            fontsize=14.5, color=INK, fontweight="bold")
    y = 3.0
    for name, n, color in stages:
        w = 2.0 + n / 224 * 7.4
        ax.add_patch(FancyBboxPatch((0.3, y - 0.3), w, 0.62,
                                    boxstyle="round,pad=0.04,rounding_size=0.1",
                                    facecolor=color, alpha=0.85, edgecolor="none"))
        pct = n / 224 * 100
        ax.text(0.55, y, f"{name}  {n}  ({pct:.1f}%)", va="center",
                fontsize=11.5, color="white", fontweight="bold")
        y -= 1.05
    ax.text(0.3, 0.25, "另有 82% 在 60 天后仍无裁决；带 Lean 的裁决率 17%，未带 Lean 为 20%。",
            fontsize=9.5, color=GREY)
    ax.text(0.3, 0.02, "数据：《Faster Than They Can Be Checked》声明裁决统计（2026）",
            fontsize=8.8, color=GREY)
    f.tight_layout()
    f.savefig("07-claim-funnel.png", dpi=170, facecolor=BG)
    plt.close(f)


# ---------- 08 架构消融 ----------
def chart_08():
    labels = ["最简「模型 + Lean 循环」", "加入进化算法与复杂组件"]
    f, ax = fig(11.0, 4.4)
    ax.set_axis_off()
    ax.set_xlim(0, 11)
    ax.set_ylim(0, 4.4)
    ax.text(0.2, 3.95, "把复杂架构拆掉，9 道题照样全解出来",
            fontsize=14.5, color=INK, fontweight="bold")

    ax.add_patch(FancyBboxPatch((0.3, 1.5), 4.9, 1.9,
                                boxstyle="round,pad=0.12,rounding_size=0.14",
                                facecolor="white", edgecolor=TEAL, linewidth=2.2))
    ax.text(2.75, 2.85, "最简版", ha="center", fontsize=12.5, color=TEAL, fontweight="bold")
    ax.text(2.75, 2.25, "解出 9 / 9", ha="center", fontsize=17, color=INK, fontweight="bold")
    ax.text(2.75, 1.75, "成本基准 = 1×", ha="center", fontsize=10.5, color=GREY)

    ax.add_patch(FancyBboxPatch((5.8, 1.5), 4.9, 1.9,
                                boxstyle="round,pad=0.12,rounding_size=0.14",
                                facecolor="white", edgecolor=GOLD, linewidth=2.2))
    ax.text(8.25, 2.85, "复杂版", ha="center", fontsize=12.5, color=GOLD, fontweight="bold")
    ax.text(8.25, 2.25, "同样 9 / 9", ha="center", fontsize=17, color=INK, fontweight="bold")
    ax.text(8.25, 1.75, "难题上省 2–5× 成本", ha="center", fontsize=10.5, color=GREY)

    ax.annotate("", xy=(5.75, 2.45), xytext=(5.25, 2.45),
                arrowprops=dict(arrowstyle="<->", color=GREY, linewidth=1.8))
    ax.text(0.3, 1.0, "结论：决定成败的是底层模型 + 编译器反馈，不是工程外壳。",
            fontsize=10.5, color=INK)
    ax.text(0.3, 0.45, "数据：AlphaProof Nexus 消融（arXiv:2605.22763 §6 Discussion）",
            fontsize=8.8, color=GREY)
    f.tight_layout()
    f.savefig("08-ablation.png", dpi=170, facecolor=BG)
    plt.close(f)


# ---------- 09 两条能力曲线 ----------
def chart_09():
    import numpy as np
    f, ax = fig(10.8, 5.4)
    x = np.linspace(0, 10, 300)
    # 刷分：很快摸到天花板
    bench = 58 * (1 - np.exp(-x / 0.9))
    # 攻关：短期慢，但没有明确上限
    hard = 78 * (1 - np.exp(-x / 7.0))
    ax.plot(x, bench, color=TEAL, linewidth=3.0, label="刷 benchmark")
    ax.plot(x, hard, color=RED, linewidth=3.0, label="攻关开放问题")
    ax.axhline(58, color=TEAL, linestyle=":", linewidth=1.4, alpha=0.8)
    ax.axhline(78, color=RED, linestyle=":", linewidth=1.4, alpha=0.8)

    ax.annotate("天花板清楚可见\n数据、算力堆上去就能追平",
                xy=(4.6, 58), xytext=(3.1, 22),
                fontsize=10.5, color=TEAL,
                arrowprops=dict(arrowstyle="->", color=TEAL, linewidth=1.6))
    ax.annotate("短期更慢，但没有明确上限\n靠方法与工程闭环，没有捷径",
                xy=(8.6, 55), xytext=(4.3, 88),
                fontsize=10.5, color=RED,
                arrowprops=dict(arrowstyle="->", color=RED, linewidth=1.6))

    ax.set_xlabel("投入（数据 / 算力 / 时间）", fontsize=11, color=GREY)
    ax.set_ylabel("能力上限", fontsize=11, color=GREY)
    ax.set_xlim(0, 10); ax.set_ylim(0, 100)
    ax.set_xticks([]); ax.set_yticks([])
    _style(ax); ax.grid(False)
    ax.spines["left"].set_visible(False); ax.spines["bottom"].set_visible(False)
    ax.legend(loc="lower right", fontsize=10.5, frameon=False)
    ax.set_title("刷分会被追平，攻关那一层追不平",
                 fontsize=15, color=INK, fontweight="bold", pad=16, loc="left")
    ax.text(0, -0.12, "示意图：曲线形状为定性表达，不代表实测数值。",
            transform=ax.transAxes, fontsize=8.8, color=GREY)
    f.tight_layout()
    f.savefig("09-two-curves.png", dpi=170, facecolor=BG)
    plt.close(f)


if __name__ == "__main__":
    chart_01(); chart_02(); chart_03(); chart_04()
    chart_05(); chart_07(); chart_08(); chart_09()
    print("✅ 8 charts written")
