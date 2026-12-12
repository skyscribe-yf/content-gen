#!/usr/bin/env python3
"""本篇脚本图 5 张（05-distance-decay.png 是 S-Code 论文 Figure 7 原图，SVG 转 PNG）。

- 01-skill-metadata.png   14 个 SKILL.md → name+description → 模型自行决策
- 02-misroute-cost.png    误路由 −16.7/−12.8；单一全局预制 −15.4/−15.5
- 03-prefab-pipeline.png  SkillRSI：离线编译 → prefab 表 → 测试期分类+绑槽
- 04-scode-structure.png  S-Code：一条 Experience 的五层结构
- 06-scope-rules.png      Ambient Authority：三条作用域规则 + 越界倍数

数字来源：.grill/2026-12-14-agent-skill-system-research.md 已核项
- SkillRSI Table 3：错类型 prefab −16.7/−12.8；单一全局 prefab ScienceWorld −15.4/15.5
- S-Code §4.5：near +8.3 / adjacent +2.8 / broad −0.7（原图见 05）
- Ambient Authority：六代 ×1.7–3.2；首轮整合 59%–79%；只写 scope 30%–64%
"""
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib import font_manager
from matplotlib.patches import FancyArrowPatch, FancyBboxPatch, Rectangle

for c in ("/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc",
          "/usr/share/fonts/opentype/noto/NotoSansCJK-Bold.ttc"):
    try:
        font_manager.fontManager.addfont(c)
    except Exception:
        pass
plt.rcParams["font.family"] = font_manager.FontProperties(
    fname="/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc").get_name()
plt.rcParams["axes.unicode_minus"] = False
plt.rcParams["font.sans-serif"] = ["DejaVu Sans"] + plt.rcParams["font.sans-serif"]

INK = "#26292F"
GREY = "#8a8a93"
RED = "#B23A2E"
TEAL = "#0E7A6E"
GOLD = "#B87C0E"
BLUE = "#5B5BD6"
GRID = "#DCD8CE"
BG = "#F8F6F1"


def canvas(w, h, xlim, ylim):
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


def arrow(ax, x1, y1, x2, y2, color=GREY, lw=1.8, style="-|>", rad=0.0):
    ax.add_patch(FancyArrowPatch((x1, y1), (x2, y2), arrowstyle=style,
                                 mutation_scale=16, linewidth=lw, color=color,
                                 connectionstyle=f"arc3,rad={rad}"))


def save(f, name):
    f.savefig(name, dpi=200, bbox_inches="tight", facecolor=BG, pad_inches=0.18)
    plt.close(f)


# ---------- 01 元数据漏斗 ----------
def chart_01():
    f, ax = canvas(12.4, 6.8, (0, 12.4), (0, 7.2))
    ax.text(0.2, 6.75, "SKILL.md 的元数据漏斗", fontsize=17, color=INK, fontweight="bold")

    # 14 个小文件，2 列 × 7 行
    for i in range(14):
        col = i // 7
        row = i % 7
        x = 0.6 + col * 1.05
        y = 0.75 + row * 0.78
        ax.add_patch(Rectangle((x, y), 0.78, 0.52, facecolor="#FFFFFF", edgecolor=GRID, linewidth=1))
        ax.plot([x + 0.08, x + 0.70], [y + 0.40, y + 0.40], color=GRID, linewidth=0.8)
        ax.plot([x + 0.08, x + 0.56], [y + 0.28, y + 0.28], color=GRID, linewidth=0.8)
        ax.plot([x + 0.08, x + 0.62], [y + 0.16, y + 0.16], color=GRID, linewidth=0.8)
    ax.text(1.65, 6.35, "14 个技能文件", ha="center", fontsize=12, color=TEAL, fontweight="bold")
    ax.text(1.65, 6.02, "每个 69–510 行", ha="center", fontsize=11, color=GREY)

    arrow(ax, 3.05, 3.55, 4.15, 3.55, color=TEAL, lw=2.2)
    box(ax, 4.15, 2.55, 2.75, 2.0,
        "常驻上下文\n\nname + description\n（每个技能两行）",
        fc="#FFFFFF", ec=TEAL, fs=12, tc=INK)
    arrow(ax, 6.95, 3.55, 8.0, 3.55, color=TEAL, lw=2.2)
    box(ax, 8.0, 2.25, 4.0, 2.6,
        "模型自行决定\n\n何时加载\n和谁组合\n现场怎么改",
        fc="#FFF8EC", ec=GOLD, fs=12.5, tc=INK)
    ax.text(8.0, 1.55, "文本把三件事外包给了模型", fontsize=12, color=RED, fontweight="bold")
    save(f, "01-skill-metadata.png")


# ---------- 02 误路由代价 ----------
def chart_02():
    labels = ["错类型预制 · 设置 A", "错类型预制 · 设置 B",
              "单一全局预制 · A", "单一全局预制 · B"]
    vals = [-16.7, -12.8, -15.4, -15.5]
    colors = [RED, RED, GOLD, GOLD]
    f, ax = plt.subplots(figsize=(10.6, 5.4), facecolor=BG)
    ax.set_facecolor(BG)
    bars = ax.barh(labels, vals, color=colors, height=0.55)
    ax.invert_yaxis()
    for b, v in zip(bars, vals):
        ax.text(v - 0.35, b.get_y() + b.get_height() / 2, f"−{abs(v):.1f}",
                va="center", ha="right", fontsize=13, color=INK, fontweight="bold")
    ax.set_xlim(-19.5, 0)
    ax.axvline(0, color=INK, linewidth=1)
    ax.grid(axis="x", color=GRID, linewidth=0.9, alpha=0.8)
    ax.set_axisbelow(True)
    for s in ("top", "right", "left"):
        ax.spines[s].set_visible(False)
    ax.spines["bottom"].set_color(GRID)
    ax.tick_params(axis="y", length=0, colors=GREY, labelsize=11)
    ax.tick_params(axis="x", colors=GREY, labelsize=11)
    ax.set_title("误路由的代价：比拆掉流程、规则和示例还贵", fontsize=15, color=INK, pad=16, loc="left")
    ax.text(0.0, -0.17, "SkillRSI Table 3；红=错类型预制，金=单一全局预制（ScienceWorld）",
            transform=ax.transAxes, fontsize=10, color=GREY, ha="left")
    save(f, "02-misroute-cost.png")


# ---------- 03 prefab 流水线 ----------
def chart_03():
    f, ax = canvas(14.2, 6.6, (0, 14.2), (0, 6.9))
    ax.text(0.2, 6.45, "技能预制：把组合从测试期搬到归纳期", fontsize=17, color=INK, fontweight="bold")

    box(ax, 0.4, 4.15, 2.6, 1.35, "同 task type\n成功轨迹", fc="#FFFFFF", ec=TEAL, fs=12)
    arrow(ax, 3.05, 4.82, 3.75, 4.82, color=TEAL, lw=2.2)
    box(ax, 3.75, 3.75, 3.8, 2.15,
        "离线编译\n\n槽位流程 / 结果规则\n接口统计 / 可选示例",
        fc="#FFFFFF", ec=TEAL, fs=11.5)
    arrow(ax, 7.6, 4.82, 8.3, 4.82, color=TEAL, lw=2.2)
    box(ax, 8.3, 4.15, 2.5, 1.35, "prefab 平铺表", fc="#FFF8EC", ec=GOLD, fs=12)
    arrow(ax, 9.55, 4.1, 9.55, 3.55, color=GOLD, lw=2.2)
    box(ax, 8.3, 2.2, 2.5, 1.35, "TF-IDF 分类\n+ 一次绑槽", fc="#FFFFFF", ec=GOLD, fs=11.5)
    arrow(ax, 10.85, 2.87, 11.55, 2.87, color=GOLD, lw=2.2)
    box(ax, 11.55, 2.2, 2.35, 1.35, "未修改的\nReAct agent", fc="#FFFFFF", ec=GOLD, fs=11.5)

    ax.text(0.45, 2.55, "编译成本 241.1k tokens", fontsize=12, color=RED, fontweight="bold")
    ax.text(0.45, 2.15, "break-even ≈ 3.66 个任务轨迹", fontsize=11, color=GREY)
    ax.text(0.45, 1.35, "测试期不再从零规划；组合是 task type 的属性", fontsize=11, color=GREY)
    save(f, "03-prefab-pipeline.png")


# ---------- 04 S-Code 五层结构 ----------
def chart_04():
    f, ax = canvas(12.6, 6.8, (0, 12.6), (0, 7.2))
    ax.text(0.2, 6.85, "S-Code：把一条经验收紧成五层", fontsize=17, color=INK, fontweight="bold")

    rows = [
        ("执行结构层", "≤400 字符：步骤摘要，不复述细节", TEAL),
        ("触发条件层", "≤200 字符：什么时候不该用", TEAL),
        ("验证层", "有界证据 + 少量失败样本", BLUE),
        ("元信息层", "actor + workspace", GOLD),
        ("作用域层", "90 天过期 / 工具白名单 / 静态拦截", RED),
    ]
    y0 = 5.55
    for i, (name, detail, color) in enumerate(rows):
        y = y0 - i * 1.02
        ax.add_patch(Rectangle((0.55, y), 0.12, 0.72, facecolor=color, edgecolor="none"))
        box(ax, 0.8, y, 8.9, 0.72, "", fc="#FFFFFF", ec=GRID)
        ax.text(1.05, y + 0.36, name, ha="left", va="center", fontsize=12.5, color=INK, fontweight="bold")
        ax.text(3.1, y + 0.36, detail, ha="left", va="center", fontsize=11.5, color=GREY)
    ax.text(0.55, 0.85, "从详细步骤 → 启发式摘要；从可执行断言 → 可抽查样本", fontsize=11, color=GREY)
    ax.text(0.55, 0.5, "共享为 Skill 还要 owner 审批 + 双 evaluator", fontsize=11, color=RED, fontweight="bold")
    save(f, "04-scode-structure.png")


# ---------- 06 作用域三规则 ----------
def chart_06():
    f, ax = canvas(12.8, 6.4, (0, 12.8), (0, 7.0))
    ax.text(0.2, 6.65, "作用域：三条规则，一个诚实结局", fontsize=17, color=INK, fontweight="bold")

    rules = [
        ("1", "入库铸造\npolicy key", "来源 episode 的\n角色 / 用途 / 同意状态", TEAL),
        ("2", "派生取交集\n不取并集", "跨 key 的标签不可交\n就按 key 分区", BLUE),
        ("3", "先过滤\n后排序", "相关性排序之前\n丢掉无权的经验", GOLD),
    ]
    for i, (num, title, detail, color) in enumerate(rules):
        x = 0.5 + i * 4.15
        ax.add_patch(plt.Circle((x + 0.38, 5.55), 0.28, color=color, zorder=3))
        ax.text(x + 0.38, 5.55, num, ha="center", va="center", fontsize=12, color="white", fontweight="bold")
        box(ax, x, 3.9, 3.55, 1.35, title, fc="#FFFFFF", ec=color, fs=12, bold=True)
        ax.text(x + 1.77, 3.55, detail, ha="center", va="top", fontsize=10.5, color=GREY, linespacing=1.4)

    ax.add_patch(FancyBboxPatch((0.5, 1.15), 5.0, 1.45, boxstyle="round,pad=0.02,rounding_size=0.08",
                                facecolor="#FFF8EC", edgecolor=GOLD, linewidth=1.2))
    ax.text(3.0, 2.0, "六代学习后：越界 ×1.7–3.2", ha="center", fontsize=13, color=RED, fontweight="bold")
    ax.text(3.0, 1.55, "首轮整合已占最终增幅 59%–79%", ha="center", fontsize=11, color=INK)
    ax.add_patch(FancyBboxPatch((5.8, 1.15), 6.4, 1.45, boxstyle="round,pad=0.02,rounding_size=0.08",
                                facecolor="#FFFFFF", edgecolor=GRID, linewidth=1.2))
    ax.text(9.0, 2.0, "只把 scope 写进 prompt、不执行：只消除 30%–64%",
            ha="center", fontsize=11.5, color=INK)
    ax.text(9.0, 1.55, "论文 §5.4 冻结分析器判 INCONCLUSIVE", ha="center", fontsize=11, color=GREY)
    save(f, "06-scope-rules.png")


if __name__ == "__main__":
    chart_01()
    chart_02()
    chart_03()
    chart_04()
    chart_06()
    print("done")
