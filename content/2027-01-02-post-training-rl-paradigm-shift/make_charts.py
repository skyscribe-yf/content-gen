#!/usr/bin/env python3
"""本篇脚本图（数字全部来自 raw.md 及其溯源：讲座口径 / 论文口径 / SemiAnalysis 估算 / HF 检索日 2026-12-26）。

- 01-three-recipes.png        三代配方演进时间线（RLHF → RLVR → MOPD/OPD）
- 02-compute-flip.png         算力占比倒转 + 典型案例的 RL vs 预训练算力
- 03-async-causal-chain.png   同步空转 → 长尾 → 异步 → TIM → 修补工具箱
- 04-domestic-timeline.png    国产 RL 范式时间线 + HF 最新公开权重表
"""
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


def clean(ax):
    for s in ("top", "right"):
        ax.spines[s].set_visible(False)
    ax.spines["left"].set_color(GRID)
    ax.spines["bottom"].set_color(GRID)


def save(f, name):
    f.savefig(name, dpi=200, bbox_inches="tight", facecolor=BG, pad_inches=0.18)
    plt.close(f)


# ---------- 01 三代配方时间线 ----------
def chart_01():
    f, ax = plt.subplots(figsize=(14.4, 5.6), facecolor=BG)
    f.subplots_adjust(top=0.80, bottom=0.14, left=0.04, right=0.97)
    ax.set_facecolor(BG)
    ax.set_xlim(0, 12)
    ax.set_ylim(0, 8.8)
    ax.axis("off")

    stages = [
        (2.0, "第一代  RLHF", "2022–2023", RED,
         ["代表：InstructGPT / 早期 ChatGPT",
          "奖励来自人类偏好比较 → 训奖励模型",
          "再用 PPO 围绕奖励模型优化策略",
          "上限卡在人类标注带宽与 RM 幻觉"]),
        (6.0, "第二代  RLVR", "2024–2025", GOLD,
         ["命名：Tülu 3（2024-11）",
          "规模化：DeepSeek-R1（2025）",
          "奖励来自可验证规则（数学答案 / 代码单测）",
          "配合 GRPO 家族做大 RL"]),
        (10.0, "第三代  MOPD / OPD", "2026", TEAL,
         ["MiMo-V2-Flash（2026-01）引入 MOPD 命名",
          "学生自己 rollout，教师逐 token 打分",
          "反馈基于 reverse-KL 散度",
          "多领域教师 → 合并进一个学生"]),
    ]
    for x, title, year, col, lines in stages:
        ax.add_patch(FancyBboxPatch((x - 1.85, 0.9), 3.7, 5.6,
                                    boxstyle="round,pad=0.06,rounding_size=0.22",
                                    linewidth=0, facecolor="#FFFFFF", zorder=1))
        ax.add_patch(FancyBboxPatch((x - 1.85, 5.35), 3.7, 1.15,
                                    boxstyle="round,pad=0.06,rounding_size=0.22",
                                    linewidth=0, facecolor=col, zorder=2))
        ax.text(x, 6.35, f"{title} · {year}", ha="center", va="center",
                fontsize=13.2, color="#FFFFFF", fontweight="bold", zorder=3)
        for i, ln in enumerate(lines):
            ax.text(x - 1.62, 4.65 - i * 0.95, ln, ha="left", va="center",
                    fontsize=11.2, color=INK, zorder=3)
    for x0, x1 in ((3.85, 4.15), (7.85, 8.15)):
        ax.add_patch(FancyArrowPatch((x0, 3.7), (x1, 3.7), arrowstyle="-|>",
                                     mutation_scale=26, linewidth=3.2,
                                     color=INK, zorder=4))

    labels = ["奖励从哪来：人类偏好比较", "奖励从哪来：机器可验证的规则",
              "奖励从哪来：多领域教师逐 token 打分"]
    for (x, *_), lab in zip(stages, labels):
        ax.text(x, 0.30, lab, ha="center", va="center", fontsize=10.4, color=GREY)

    f.text(0.02, 0.965, "公式几乎没改，换的是奖励来源与驱动方式：RLHF → RLVR → MOPD / OPD",
           fontsize=14.6, color=INK, fontweight="bold", va="top")
    f.text(0.02, 0.01,
           "口径：讲座转述与论文公开报告 · Tülu 3（arXiv:2411.15124）· DeepSeek-R1（2025）· "
           "MiMo-V2-Flash（arXiv:2601.02780）",
           fontsize=8.6, color=GREY)
    save(f, "01-three-recipes.png")


# ---------- 02 算力占比倒转 ----------
def chart_02():
    f, axes = plt.subplots(1, 2, figsize=(15.0, 5.8), facecolor=BG,
                           gridspec_kw={"width_ratios": [1.0, 1.25], "wspace": 0.22})
    f.subplots_adjust(top=0.80, bottom=0.20)

    # 左：SemiAnalysis 估算（Anthropic + OpenAI 算力结构），柱内直接标数，不用图例
    ax = axes[0]
    ax.set_facecolor(BG)
    xs = [0, 1]
    pre = [67, 7]
    rl = [4.5, 55]
    infer = [0, 38]
    ax.bar(xs, pre, width=0.5, color=TEAL, zorder=2)
    ax.bar(xs, rl, width=0.5, bottom=pre, color=RED, zorder=2)
    ax.bar(xs, infer, width=0.5, bottom=[a + b for a, b in zip(pre, rl)],
           color=BLUE, zorder=2)
    for x, a, b, c in zip(xs, pre, rl, infer):
        ax.text(x, a / 2, f"{a}%", ha="center", va="center", fontsize=12.5,
                color="#FFFFFF", fontweight="bold")
        if x == 0:
            ax.text(x + 0.3, a + b / 2, "4–5%", ha="left", va="center",
                    fontsize=10.2, color=RED, fontweight="bold")
        else:
            ax.text(x, a + b / 2, f"{b}%", ha="center", va="center", fontsize=12.5,
                    color="#FFFFFF", fontweight="bold")
            ax.text(x, a + b + c / 2, f"约 {c}%", ha="center", va="center",
                    fontsize=11.5, color="#FFFFFF", fontweight="bold")
    ax.set_xticks(xs)
    ax.set_xticklabels(["1Q24", "4Q26"], fontsize=12, color=INK)
    ax.set_ylim(0, 106)
    ax.set_ylabel("占总算力比重（%）", fontsize=10, color=GREY)
    ax.set_title("SemiAnalysis 估算：Anthropic + OpenAI 算力结构", fontsize=12.2,
                 color=INK, loc="left", pad=12, fontweight="bold")
    ax.text(0.0, -0.19, "估算口径，非实测统计 · 青=预训练 红=后训练/RL 蓝=线上推理  · 1Q24 余约 28.5% 未列",
            transform=ax.transAxes, fontsize=8.0, color=GREY, va="top")
    clean(ax)

    # 右：3 组模型，每组「预训练 = 1」与「RL 倍率」两条横柱
    ax2 = axes[1]
    ax2.set_facecolor(BG)
    groups = [
        (6.6, "DeepSeek-R1（2025）",
         "预训练 2.66M GPU-h", "RL 0.14M H800 GPU-h（≈5%）", 0.14 / 2.66),
        (4.0, "Reflection AI Beam",
         "预训练 <4.1M GB300 GPU-h", "RL 约 7.1M GB300 GPU-h（>1.7×）", 7.1 / 4.1),
        (1.4, "Thinking Machines Inkling 2 Small",
         "预训练约 0.11M*", "RL 约 0.44M*（≈4×）", 0.44 / 0.11),
    ]
    for y, name, pre_txt, rl_txt, ratio in groups:
        ax2.barh(y + 0.36, 1.0, height=0.42, color=TEAL, zorder=2)
        ax2.barh(y - 0.36, ratio, height=0.42, color=RED, zorder=2)
        ax2.text(1.06, y + 0.36, pre_txt, va="center", ha="left", fontsize=9.4, color=TEAL)
        ax2.text(ratio + 0.08, y - 0.36, rl_txt, va="center", ha="left",
                 fontsize=9.4, color=RED)
        ax2.text(-0.08, y + 1.02, name, va="bottom", ha="left", fontsize=10.4,
                 color=INK, fontweight="bold")
    ax2.set_yticks([])
    ax2.set_xlim(0, 8.4)
    ax2.set_ylim(0.2, 9.0)
    ax2.set_xlabel("相对倍率（预训练 = 1）", fontsize=10, color=GREY)
    ax2.set_title("RL 投入追平甚至反超预训练", fontsize=12.2, color=INK,
                  loc="left", pad=12, fontweight="bold")
    ax2.text(0.0, -0.19,
             "AI2 2024 后训练约 5%（讲座口径）· Lambert：2026 前沿 RL 55–60%（估算）· *预训练为估算值",
             transform=ax2.transAxes, fontsize=8.0, color=GREY, va="top")
    clean(ax2)

    f.text(0.02, 0.965, "后训练从“拿剩饭”变成主战场：占比倒转 + RL 投入反超",
           fontsize=14.6, color=INK, fontweight="bold", va="top")
    save(f, "02-compute-flip.png")


# ---------- 03 异步化因果链 ----------
def chart_03():
    f, ax = plt.subplots(figsize=(14.6, 6.4), facecolor=BG)
    f.subplots_adjust(top=0.80, bottom=0.10, left=0.03, right=0.97)
    ax.set_xlim(0, 12)
    ax.set_ylim(0, 9.6)
    ax.axis("off")

    boxes = [
        (2.1, 7.2, "① 同步交替空转", RED,
         "推理端（vLLM / SGLang，低精度、\n高吞吐）与训练端（Megatron /\nTorchTitan，高精度、数值稳定）\n两套软件栈互相等"),
        (6.0, 7.2, "② 长尾 rollout 浪费", GOLD,
         "32K 上限、均值 14628：\n静态 batching 最多浪费 54%\n32B：推理 20 节点 vs 训练 8 节点\nlearner 75% 时间在等待"),
        (9.9, 7.2, "③ 拆 actor / learner", TEAL,
         "采样与梯度更新解耦，\n各自按节奏跑起来\n→ 异步 off-policy\none-step stale 也“真的能用”"),
        (9.9, 3.1, "④ in-flight updates", BLUE,
         "PipelineRL（arXiv:2509.19128）\n推理没停就推权重更新\n2949 tokens/s\nvs OLMo 2 基线 881"),
        (6.0, 3.1, "⑤ TIM 浮出水面", RED,
         "training-inference mismatch\n数值 / 精度差异 + 权重陈旧 →\ntoken log prob 偏离采样分布\non-policy 假设被打破"),
        (2.1, 3.1, "⑥ 修补工具箱", TEAL,
         "TIS：截断重要性采样比值\nscore centering（arXiv:2609.20807）\n路由重放 R3（arXiv:2510.11370）\nSampler Replay（2611.41862）"),
    ]
    for x, y, title, col, body in boxes:
        ax.add_patch(FancyBboxPatch((x - 1.75, y - 1.28), 3.5, 2.5,
                                    boxstyle="round,pad=0.05,rounding_size=0.2",
                                    linewidth=0, facecolor="#FFFFFF", zorder=1))
        ax.add_patch(FancyBboxPatch((x - 1.75, y + 0.78), 3.5, 0.52,
                                    boxstyle="round,pad=0.05,rounding_size=0.18",
                                    linewidth=0, facecolor=col, zorder=2))
        ax.text(x, y + 1.04, title, ha="center", va="center", fontsize=11.6,
                color="#FFFFFF", fontweight="bold", zorder=3)
        ax.text(x, y - 0.30, body, ha="center", va="center", fontsize=9.9,
                color=INK, zorder=3, linespacing=1.5)

    def arrow(x0, y0, x1, y1):
        ax.add_patch(FancyArrowPatch((x0, y0), (x1, y1), arrowstyle="-|>",
                                     mutation_scale=22, linewidth=2.8,
                                     color=INK, zorder=4))
    arrow(3.9, 7.2, 4.2, 7.2)
    arrow(7.8, 7.2, 8.1, 7.2)
    arrow(9.9, 5.85, 9.9, 4.55)
    arrow(8.1, 3.1, 7.8, 3.1)
    arrow(4.2, 3.1, 3.9, 3.1)

    f.text(0.02, 0.965, "为什么 RL 必然变成异步：从同步空转到 TIM 修补的一条因果链",
           fontsize=14.6, color=INK, fontweight="bold", va="top")
    f.text(0.02, 0.01,
           "口径：OLMo 3 论文 §4.4.3 与 Table 23（arXiv:2512.13961）· Lambert 两讲转述 · "
           "数字标论文 / 讲座口径",
           fontsize=8.6, color=GREY)
    save(f, "03-async-causal-chain.png")


# ---------- 04 国产时间线与最新权重表 ----------
def chart_04():
    f, (ax, axt) = plt.subplots(2, 1, figsize=(14.8, 9.2), facecolor=BG,
                                gridspec_kw={"height_ratios": [1.25, 1], "hspace": 0.16})
    f.subplots_adjust(top=0.88, bottom=0.07, left=0.04, right=0.97)

    ax.set_facecolor(BG)
    ax.set_xlim(0, 12)
    ax.set_ylim(0, 10)
    ax.axis("off")
    ax.plot([0.8, 11.2], [5.0, 5.0], color=GRID, lw=4, zorder=1, solid_capstyle="round")
    pts = [
        (1.6, True, "2026-01", "MiMo-V2-Flash · arXiv:2601.02780 · 309B / 15B",
         "较早明确提出 MOPD 命名", TEAL),
        (4.6, False, "2026-02", "GLM-5 · arXiv:2602.15763 · §3.5",
         "一手：On-Policy Cross-Stage Distillation\n（教师=自身前序 checkpoint）", GOLD),
        (7.6, True, "2026-04", "DeepSeek-V4 · arXiv:2606.19348 · V4-Pro 1.6T/49B",
         "§5.1：用 OPD 替代 V3.2 Mixed RL", BLUE),
        (10.6, False, "2026-07", "Kimi K3 · arXiv:2607.24653 · 2.8T/104B",
         "多教师 + MOPD 路线", RED),
    ]
    for x, top, date, name, desc, col in pts:
        y_end = 6.4 if top else 3.6
        ax.plot([x, x], [5.0, y_end], color=col, lw=2.2, zorder=2)
        ax.scatter([x], [5.0], s=110, color=col, zorder=5)
        va = "bottom" if top else "top"
        sign = 1 if top else -1
        ax.text(x, y_end + sign * 0.18, date, ha="center", va=va,
                fontsize=10.4, color=col, fontweight="bold")
        ax.text(x, y_end + sign * 0.70, name, ha="center", va=va,
                fontsize=10.6, color=INK, fontweight="bold")
        ax.text(x, y_end + sign * 1.30, desc, ha="center", va=va,
                fontsize=9.6, color=GREY, linespacing=1.5)
    ax.set_title("国产 RL 范式的公开时间线：配方切换反应很快", fontsize=12.6,
                 color=INK, loc="left", pad=10, fontweight="bold")

    axt.set_facecolor(BG)
    axt.axis("off")
    cols = ["模型（HF 官方组织）", "上线日期", "层数", "路由 / 共享专家", "top-k"]
    rows = [
        ["DeepSeek-V4.1-Flash-1214", "2026-12-12", "40", "384 / 1", "top6"],
        ["GLM-5.4", "2026-12-01", "78", "256 / 1", "top8"],
        ["Qwen4-35B-A3B", "2026-12-03", "40", "256 专家", "top8"],
        ["Kimi-K3.1-Pro", "2026-11-02", "93", "896 / 2", "top16"],
    ]
    cell = axt.table(cellText=rows, colLabels=cols, cellLoc="center",
                     loc="upper center", bbox=[0.0, 0.12, 1.0, 0.80])
    cell.auto_set_font_size(False)
    cell.set_fontsize(10.2)
    for (r, c), cellobj in cell.get_celld().items():
        cellobj.set_edgecolor(GRID)
        cellobj.set_linewidth(0.8)
        if r == 0:
            cellobj.set_facecolor("#E8E1D4")
            cellobj.set_text_props(color=INK, fontweight="bold")
        else:
            cellobj.set_facecolor("#FFFFFF" if r % 2 else "#FBF8F1")
            cellobj.set_text_props(color=INK)
    axt.set_title("最新公开权重时效表（HF 官方组织 createdAt + config.json，检索日 2026-12-26）",
                  fontsize=12.2, color=INK, loc="left", pad=8, fontweight="bold")

    f.text(0.02, 0.975, "配方跟上了，infra 差距未收敛：国产 RL 范式事件与最新公开权重",
           fontsize=14.6, color=INK, fontweight="bold", va="top")
    f.text(0.02, 0.01,
           "口径：各篇官方报告 / arXiv 摘要页 · GLM-5 一手为跨阶段蒸馏，二手论文 arXiv:2610.04272 将其列为 MOPD 采用者 · "
           "引用须带 model id + 仓库 + 检索日 + config 字段",
           fontsize=8.4, color=GREY)
    save(f, "04-domestic-timeline.png")


if __name__ == "__main__":
    os.chdir(os.path.dirname(os.path.abspath(__file__)))
    chart_01()
    chart_02()
    chart_03()
    chart_04()
    print("done: 01-04 png")
