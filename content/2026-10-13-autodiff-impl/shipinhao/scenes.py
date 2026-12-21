#!/usr/bin/env python3
"""《导数公式不是人写的，除了算特征值这种》视频号 Manim 动画（竖屏 1080×1920）

6 个场景 S1-S6，与 storyboard.md 一一对应（AI中的数学 · 矩阵微分与自动微分第 2 篇）。
- 配音：DeepSeek TTS 男声 tide（逐句合成 + 精确拼接句级时间轴 tts/sentence-boundaries.json）
- 时间轴：at_clip("S1-c01") 挂 sentence-boundaries.json 的 clip 起点（先声音后动画门禁）
- 布局：整页规划（page_stack + layout_page / page_auto）
- 动画降噪：v2 动效 0 处；emphasize 5 次
- 数字台词配动效：404 / 6 / 9 / 199 / 76 / 688 / 42 / 18 / 0.0094 用 counter_value

用法（shipinhao 目录内执行）：
  MANIM_STRICT_TIMELINE=1 MANIM_STRICT_WIDTH=1 /usr/bin/python3 -m manim render -ql --disable_caching scenes.py S1 S2 S3 S4 S5 S6
  MANIM_STRICT_TIMELINE=1 MANIM_STRICT_WIDTH=1 /usr/bin/python3 -m manim render -qm --disable_caching scenes.py S1 S2 S3 S4 S5 S6
"""
from __future__ import annotations

import pathlib
import sys


def _scripts_dir() -> str:
    p = pathlib.Path(__file__).resolve().parent
    for _ in range(6):
        cand = p / "scripts"
        if (cand / "manim_helpers.py").exists():
            return str(cand)
        p = p.parent
    raise RuntimeError("找不到 scripts/manim_helpers.py")


sys.path.insert(0, _scripts_dir())
from manim_helpers import *

HERE = pathlib.Path(__file__).resolve().parent
IMG = HERE / "img"
AVATAR = HERE / "avatar-sjai-round.png"

VOICE_DUR = {"S1": 26.779, "S2": 36.168, "S3": 33.288, "S4": 35.833, "S5": 40.547, "S6": 38.525}
TAIL = 0.1


def _align_end(scene, run_time: float = 0.6):
    """把 transition_out 的窗口压在「末句配音结束 - run_time」，滑出恰好收在配音末尾。"""
    voice_end = scene.scene_dur - getattr(sys.modules[scene.__class__.__module__], "TAIL", 0.1)
    rem = voice_end - run_time - scene.time
    if rem > 0.001:
        scene.wait(rem)


def _footer(self) -> Text:
    f = t("数解AI · AI中的数学", 20, MUTED).to_edge(DOWN, buff=1.15)
    self.add(f)
    return f


def _img(name: str, width: float) -> ImageMobject:
    im = ImageMobject(str(IMG / name))
    im.scale_to_fit_width(width)
    return im


# ---------------- S1 开场钩子：404 / 110 / 6 ----------------
class S1(_Base):
    def construct(self):
        self.bg()
        f = _footer(self)

        # 页1：404 个可调用函数 + 没人写过求导公式（c01-c03）
        head = t("打开 jax 的接口清单", 34, YELL, "BOLD")
        note = t("以 JAX 自动微分接口为例", 24, MUTED)
        lbl1 = t("可以调用的函数", 28, WHITE, "BOLD")
        slot1 = dynamic_slot(2.4, 1.2)
        row1 = stable_row(lbl1, slot1, buff=0.35)
        card1 = _card("归一化、激活和除法", 5.9, 1.4, CYAN, WHITE, 30, CARD_FILL, "BOLD")
        card2 = _card("没人写过求导公式", 5.9, 1.5, RED, WHITE, 30, CARD_FILL, "BOLD")
        page1 = page_stack(head, note, row1, card1, card2, buff=0.9)
        layout_page(page1)

        self.at_clip("S1-c01")
        self.play(type_in(head, run_time=0.8), type_in(note, run_time=0.7), run_time=0.8)  # 0.00 -> 0.80
        self.wait(0.1)
        n1 = self.counter_value(0, 404, suffix=" 个函数", size=56, color=CYAN, run_time=1.3,
                                anchor=slot1, extra_anims=[type_in(lbl1, run_time=0.7)])
        self.at_clip("S1-c02")
        self.play_scroll_unroll(card1, run_time=1.2)
        self.at_clip("S1-c03")
        self.play_scroll_unroll(card2, run_time=1.2)

        # 页2：实测一个普通 block → 编译后只剩 6 个原语（c04-c06）
        h2 = t("实测一个普通 block", 32, YELL, "BOLD")
        sub = t("线性 + tanh + 手拼 LayerNorm", 24, MUTED)
        img = _img("s1-funnel-round.png", 4.8)
        lbl2 = t("编译后只剩", 28, WHITE, "BOLD")
        slot2 = dynamic_slot(2.2, 1.2)
        row2 = stable_row(lbl2, slot2, buff=0.35)
        page2 = page_stack(h2, sub, img, row2, buff=0.68)
        layout_page(page2)

        self.at_clip("S1-c04")
        self.play(FadeOut(head), FadeOut(note), FadeOut(lbl1), FadeOut(slot1), FadeOut(n1),
                  FadeOut(card1), FadeOut(card2),
                  type_in(h2, run_time=0.9), FadeIn(img, shift=DOWN * 0.05), run_time=1.2)
        self.at_clip("S1-c05")
        self.play(type_in(sub, run_time=0.8))
        self.at_clip("S1-c06")
        n2 = self.counter_value(0, 6, suffix=" 个原语", size=56, color=YELL, run_time=1.3,
                                anchor=slot2, extra_anims=[type_in(lbl2, run_time=0.7)])

        # 页3：404 / 110 / 6 三行数字对比 → 到底是谁写的？（c07-c08）
        lblA = t("可调用函数", 26, WHITE, "BOLD")
        slotA = dynamic_slot(1.9, 1.05)
        rowA = stable_row(lblA, slotA, buff=0.35)
        lblB = t("登记原语", 26, WHITE, "BOLD")
        slotB = dynamic_slot(1.9, 1.05)
        rowB = stable_row(lblB, slotB, buff=0.35)
        lblC = t("普通层编译后", 26, WHITE, "BOLD")
        slotC = dynamic_slot(1.9, 1.05)
        rowC = stable_row(lblC, slotC, buff=0.35)
        q4 = t("少掉的导数公式", 36, WHITE, "BOLD")
        q5 = t("到底是谁写的？", 46, YELL, "BOLD")
        page3 = page_stack(rowA, rowB, rowC, q4, q5, buff=0.78)
        layout_page(page3)

        self.at_clip("S1-c07")
        self.play(FadeOut(h2), FadeOut(sub), FadeOut(img), FadeOut(lbl2), FadeOut(slot2), FadeOut(n2),
                  run_time=0.7)
        nA = self.counter_value(0, 404, suffix=" 个", size=44, color=CYAN, run_time=0.7,
                                anchor=slotA, extra_anims=[type_in(lblA, run_time=0.5)])
        self.wait(0.05)
        nB = self.counter_value(0, 110, suffix=" 个", size=44, color=GREEN, run_time=0.7,
                                anchor=slotB, extra_anims=[type_in(lblB, run_time=0.5)])
        self.wait(0.05)
        nC = self.counter_value(0, 6, suffix=" 个", size=44, color=YELL, run_time=0.7,
                                anchor=slotC, extra_anims=[type_in(lblC, run_time=0.5)])
        self.wait(0.05)
        self.play(type_in(q4, run_time=0.8))
        self.at_clip("S1-c08")
        self.play(type_in(q5, run_time=0.8))
        self.emphasize(q5, run_time=0.8)                                           # (1/5)
        _align_end(self, 0.5)
        self.transition_out(lblA, nA, lblB, nB, lblC, nC, q4, q5, f, run_time=0.5)
        self.pad_to_voice()


# ---------------- S2 链式法则自己拼 + 原语定义 ----------------
class S2(_Base):
    def construct(self):
        self.bg()
        f = _footer(self)

        # 页1：拼出来的算子为什么能求导（c01-c04）
        head = t("拼出来的算子，为什么能求导？", 32, YELL, "BOLD")
        fit(head, 0.95)
        img = _img("s2-chain-round.png", 4.8)
        card1 = _card("链式法则只认原子操作", 5.9, 1.2, CYAN, WHITE, 28, CARD_FILL, "BOLD")
        card2 = _card("原子导数已知，自动拼", 5.9, 1.2, GREEN, WHITE, 28, CARD_FILL, "BOLD")
        line = t("中间怎么拼，机器自己会乘", 32, WHITE, "BOLD")
        page1 = page_stack(head, img, card1, card2, line, buff=0.42)
        layout_page(page1)

        self.at_clip("S2-c01")
        self.play(type_in(head, run_time=0.8), run_time=0.8)                       # 0.00 -> 0.80
        self.at_clip("S2-c02")
        self.play(FadeIn(img, shift=DOWN * 0.05), run_time=1.0)
        self.wait(0.1)
        self.play_scroll_unroll(card1, run_time=1.1)
        self.at_clip("S2-c03")
        self.play_scroll_unroll(card2, run_time=1.1)
        self.at_clip("S2-c04")
        self.play(type_in(line, run_time=0.9))

        # 页2：什么算原语（c05-c07）
        h2 = t("什么算原语？", 36, YELL, "BOLD")
        cardA = _card("计算图里的\n一个独立节点", 5.9, 2.4, CYAN, WHITE, 38, CARD_FILL, "BOLD")
        cardB = _card("是工程选择\n不是数学分类", 5.9, 2.2, GREEN, WHITE, 34, CARD_FILL, "BOLD")
        page2 = page_stack(h2, cardA, cardB, buff=1.6)
        layout_page(page2)

        self.at_clip("S2-c05")
        self.play(FadeOut(head), FadeOut(img), FadeOut(card1), FadeOut(card2), FadeOut(line),
                  type_in(h2, run_time=0.8), run_time=1.0)
        self.at_clip("S2-c06")
        self.play_scroll_unroll(cardA, run_time=1.2)
        self.at_clip("S2-c07")
        self.play_scroll_unroll(cardB, run_time=1.1)

        # 页3：实测 cholesky 9 个节点（c08-c09）
        h3 = t("实测 cholesky：一共 9 个节点", 30, YELL, "BOLD")
        fit(h3, 0.95)
        lbl3 = t("节点总数", 28, WHITE, "BOLD")
        slot3 = dynamic_slot(2.0, 1.1)
        row3 = stable_row(lbl3, slot3, buff=0.35)
        lblX = t("包装与校验", 26, WHITE, "BOLD")
        slotX = dynamic_slot(2.0, 1.1)
        rowX = stable_row(lblX, slotX, buff=0.35)
        lblY = t("真正的数学原语", 26, WHITE, "BOLD")
        slotY = dynamic_slot(2.0, 1.1)
        rowY = stable_row(lblY, slotY, buff=0.35)
        page3 = page_stack(h3, row3, rowX, rowY, buff=1.15)
        layout_page(page3)

        self.at_clip("S2-c08")
        self.play(FadeOut(h2), FadeOut(cardA), FadeOut(cardB),
                  type_in(h3, run_time=0.8), run_time=1.0)
        self.wait(0.1)
        n3 = self.counter_value(0, 9, suffix=" 个", size=52, color=WHITE, run_time=1.0,
                                anchor=slot3, extra_anims=[type_in(lbl3, run_time=0.6)])
        self.at_clip("S2-c09")
        nX = self.counter_value(0, 8, suffix=" 个", size=48, color=RED, run_time=0.8,
                                anchor=slotX, extra_anims=[type_in(lblX, run_time=0.5)])
        self.wait(0.05)
        nY = self.counter_value(0, 1, suffix=" 个（cholesky）", size=42, color=GREEN, run_time=0.8,
                                anchor=slotY, extra_anims=[type_in(lblY, run_time=0.5)])
        self.emphasize(nY, run_time=0.7)                                           # (2/5)

        # 页4：199 / 76 规则表（c10-c12）
        h4 = t("jax 登记了两种求导规则", 32, YELL, "BOLD")
        lbl4a = t("前向规则", 30, WHITE, "BOLD")
        slot4a = dynamic_slot(2.4, 1.1)
        row4a = stable_row(lbl4a, slot4a, buff=0.35)
        lbl4b = t("转置规则", 30, WHITE, "BOLD")
        slot4b = dynamic_slot(2.4, 1.1)
        row4b = stable_row(lbl4b, slot4b, buff=0.35)
        line4 = t("差的 123 条：不是漏写，是压根不需要", 32, WHITE, "BOLD")
        fit(line4, 0.86)
        page4 = page_stack(h4, row4a, row4b, line4, buff=1.38)
        layout_page(page4)

        self.at_clip("S2-c10")
        self.play(FadeOut(h3), FadeOut(lbl3), FadeOut(slot3), FadeOut(n3),
                  FadeOut(lblX), FadeOut(slotX), FadeOut(nX),
                  FadeOut(lblY), FadeOut(slotY), FadeOut(nY),
                  type_in(h4, run_time=0.8), run_time=1.0)
        self.wait(0.1)
        n4a = self.counter_value(0, 199, suffix=" 条", size=50, color=CYAN, run_time=1.2,
                                 anchor=slot4a, extra_anims=[type_in(lbl4a, run_time=0.6)])
        self.at_clip("S2-c11")
        n4b = self.counter_value(0, 76, suffix=" 条", size=50, color=GREEN, run_time=1.1,
                                 anchor=slot4b, extra_anims=[type_in(lbl4b, run_time=0.6)])
        self.at_clip("S2-c12")
        self.play(type_in(line4, run_time=0.9))
        _align_end(self, 0.6)
        self.transition_out(h4, lbl4a, n4a, lbl4b, n4b, line4, f, run_time=0.6)
        self.pad_to_voice()


# ---------------- S3 求导表 = 矩阵导数表 ----------------
class S3(_Base):
    def construct(self):
        self.bg()
        f = _footer(self)

        # 页1：VJP 登记的是什么（c01-c03）
        head = t("框架里的求导表，登记的是什么？", 32, YELL, "BOLD")
        fit(head, 0.95)
        vjp = MathTex(r"\bar{x} = J^{\top}\bar{y}", font_size=64, color=WHITE)
        fit(vjp, 0.85)
        card = _card("这一层的 VJP\n到底怎么算", 5.9, 2.2, CYAN, WHITE, 32, CARD_FILL, "BOLD")
        note = t("向量乘雅可比，不构造大矩阵", 28, MUTED)
        page1 = page_stack(head, vjp, card, note, buff=1.3)
        layout_page(page1)

        self.at_clip("S3-c01")
        self.play(type_in(head, run_time=0.8), run_time=0.8)                       # 0.00 -> 0.80
        self.at_clip("S3-c02")
        self.play(FadeIn(vjp, shift=DOWN * 0.05), run_time=0.9)
        self.at_clip("S3-c03")
        self.play_scroll_unroll(card, run_time=1.1)
        self.wait(0.1)
        self.play(type_in(note, run_time=0.8))

        # 页2：同一张表（c04）
        l1 = t("教科书：矩阵微分", 50, WHITE, "BOLD")
        l2 = t("代码：反向规则", 50, CYAN, "BOLD")
        l3 = t("其实是同一张表", 64, YELL, "BOLD")
        page_auto(l1, l2, l3)

        self.at_clip("S3-c04")
        self.play(FadeOut(head), FadeOut(vjp), FadeOut(card), FadeOut(note),
                  type_in(l1, run_time=0.8), type_in(l2, run_time=0.8), run_time=1.0)
        self.wait(0.1)
        self.play(type_in(l3, run_time=0.8))
        self.emphasize(l3, run_time=0.7)                                           # (3/5)

        # 页3：约定列向量 + 迹内积（c05-c06）
        h2 = t("先固定约定：向量当列向量", 32, YELL, "BOLD")
        fit(h2, 0.95)
        formula = MathTex(r"df = \operatorname{tr}\!\left(G^{\top} dX\right)", font_size=58, color=WHITE)
        fit(formula, 0.88)
        card2 = _card("微分写成迹的形式\n就能直接读出梯度", 5.9, 2.4, CYAN, WHITE, 34, CARD_FILL, "BOLD")
        page3 = page_stack(h2, formula, card2, buff=1.9)
        layout_page(page3)

        self.at_clip("S3-c05")
        self.play(FadeOut(l1), FadeOut(l2), FadeOut(l3),
                  type_in(h2, run_time=0.9), FadeIn(formula, shift=DOWN * 0.05), run_time=1.2)
        self.at_clip("S3-c06")
        self.play_scroll_unroll(card2, run_time=1.1)

        # 页4：log det X 例子（c07-c08）
        h3 = t("例：对数行列式", 32, YELL, "BOLD")
        f3 = MathTex(r"d\log\det X = \operatorname{tr}\!\left(X^{-1}dX\right)", font_size=48, color=WHITE)
        fit(f3, 0.9)
        card3 = _card("导数就是 X 逆的转置", 5.9, 1.8, GREEN, WHITE, 34, CARD_FILL, "BOLD")
        line3 = t("一行写完，不会转置错", 32, YELL, "BOLD")
        page4 = page_stack(h3, f3, card3, line3, buff=1.3)
        layout_page(page4)

        self.at_clip("S3-c07")
        self.play(FadeOut(h2), FadeOut(formula), FadeOut(card2),
                  type_in(h3, run_time=0.9), FadeIn(f3, shift=DOWN * 0.05), run_time=1.2)
        self.wait(0.1)
        self.play_scroll_unroll(card3, run_time=1.1)
        self.at_clip("S3-c08")
        self.play(type_in(line3, run_time=0.9))

        # 页5：前向分叉 / 反向求和（c09）
        a1 = t("前向：加法是分叉", 50, WHITE, "BOLD")
        a2 = t("反向：加法变求和", 50, CYAN, "BOLD")
        a3 = t("一次就能拿全梯度", 58, YELL, "BOLD")
        page_auto(a1, a2, a3)

        self.at_clip("S3-c09")
        self.play(FadeOut(h3), FadeOut(f3), FadeOut(card3), FadeOut(line3),
                  type_in(a1, run_time=0.9), run_time=1.0)
        self.wait(0.1)
        self.play(type_in(a2, run_time=0.9))
        self.wait(0.1)
        self.play(type_in(a3, run_time=0.9))
        _align_end(self, 0.6)
        self.transition_out(a1, a2, a3, f, run_time=0.6)
        self.pad_to_voice()


# ---------------- S4 什么时候真得有人写公式 ----------------
class S4(_Base):
    def construct(self):
        self.bg()
        f = _footer(self)

        # 页1：两类 + 第一类（c01-c04）
        head = t("什么时候真得有人写公式？", 34, YELL, "BOLD")
        sub = t("两类", 44, WHITE, "BOLD")
        card = _card("第一类：推不出图\n自定义内核黑盒", 5.9, 2.4, CYAN, WHITE, 28, CARD_FILL, "BOLD")
        note = t("只能靠你告诉它导数长什么样", 28, WHITE, "BOLD")
        page1 = page_stack(head, sub, card, note, buff=1.25)
        layout_page(page1)

        self.at_clip("S4-c01")
        self.play(type_in(head, run_time=0.8), run_time=0.8)                       # 0.00 -> 0.80
        self.at_clip("S4-c02")
        self.play(type_in(sub, run_time=0.8))
        self.at_clip("S4-c03")
        self.play_scroll_unroll(card, run_time=1.2)
        self.at_clip("S4-c04")
        self.play(type_in(note, run_time=0.9))

        # 页2：PyTorch 688 / 42（c05-c06）
        h2 = t("PyTorch 的导数清单", 32, YELL, "BOLD")
        note2 = t("688 个算子逐个登记反向公式", 24, MUTED)
        lblA = t("登记的算子", 30, WHITE, "BOLD")
        slotA = dynamic_slot(2.4, 1.1)
        rowA = stable_row(lblA, slotA, buff=0.35)
        lblB = t("尚未实现", 30, WHITE, "BOLD")
        slotB = dynamic_slot(2.2, 1.1)
        rowB = stable_row(lblB, slotB, buff=0.35)
        page2 = page_stack(h2, note2, rowA, rowB, buff=1.55)
        layout_page(page2)

        self.at_clip("S4-c05")
        self.play(FadeOut(head), FadeOut(sub), FadeOut(card), FadeOut(note),
                  type_in(h2, run_time=0.9), type_in(note2, run_time=0.6), run_time=1.2)
        self.wait(0.1)
        nA = self.counter_value(0, 688, suffix=" 条", size=52, color=CYAN, run_time=1.3,
                                anchor=slotA, extra_anims=[type_in(lblA, run_time=0.6)])
        self.at_clip("S4-c06")
        nB = self.counter_value(0, 42, suffix=" 条", size=52, color=RED, run_time=1.2,
                                anchor=slotB, extra_anims=[type_in(lblB, run_time=0.6)])

        # 页3：第二类 + eigh（c07-c09）
        h3 = t("第二类：能推，但贵或非常不稳", 28, YELL, "BOLD")
        fit(h3, 0.95)
        img = _img("s4-eigen-round.png", 4.8)
        card3 = _card("eigh 只对互异\n特征值成立", 5.9, 1.6, GREEN, WHITE, 30, CARD_FILL, "BOLD")
        line3 = t("重根：复杂得多", 34, RED, "BOLD")
        page3 = page_stack(h3, img, card3, line3, buff=0.55)
        layout_page(page3)

        self.at_clip("S4-c07")
        self.play(FadeOut(h2), FadeOut(note2), FadeOut(lblA), FadeOut(nA), FadeOut(lblB), FadeOut(nB),
                  type_in(h3, run_time=0.9), FadeIn(img, shift=DOWN * 0.05), run_time=1.2)
        self.at_clip("S4-c08")
        self.play_scroll_unroll(card3, run_time=1.1)
        self.at_clip("S4-c09")
        self.play(type_in(line3, run_time=0.9))

        # 页4：重根实测 + 除法（c10-c11）
        h4 = t("实测重根处", 34, YELL, "BOLD")
        cG = _card("特征值梯度：照常给出", 5.9, 1.2, GREEN, WHITE, 30, CARD_FILL, "BOLD")
        cB = _card("特征向量全是 NaN", 5.9, 1.2, RED, WHITE, 30, CARD_FILL, "BOLD")
        f4 = MathTex(r"\frac{\partial v_i}{\partial A}\sim\frac{1}{\lambda_i-\lambda_j}", font_size=44, color=WHITE)
        fit(f4, 0.8)
        line4 = t("分母是两个特征值之差", 30, CYAN, "BOLD")
        page4 = page_stack(h4, cG, cB, f4, line4, buff=0.9)
        layout_page(page4)

        self.at_clip("S4-c10")
        self.play(FadeOut(h3), FadeOut(img), FadeOut(card3), FadeOut(line3),
                  type_in(h4, run_time=0.9), run_time=1.1)
        self.wait(0.1)
        self.play_scroll_unroll(cG, run_time=1.0)
        self.wait(0.1)
        self.play_scroll_unroll(cB, run_time=1.0)
        self.wait(0.1)
        self.emphasize(cB, run_time=0.7)                                           # (4/5)
        self.at_clip("S4-c11")
        self.play(FadeIn(f4, shift=DOWN * 0.05), type_in(line4, run_time=0.8), run_time=1.0)
        _align_end(self, 0.6)
        self.transition_out(h4, cG, cB, f4, line4, f, run_time=0.6)
        self.pad_to_voice()


# ---------------- S5 近重根与奇形原语 ----------------
class S5(_Base):
    def construct(self):
        self.bg()
        f = _footer(self)

        # 页1：间距越小梯度越大（c01-c03）
        head = t("间距越小，梯度越大", 34, YELL, "BOLD")
        note = t("同一批矩阵", 24, MUTED)
        lbl0 = t("矩阵间距", 26, WHITE, "BOLD")
        slot0 = dynamic_slot(1.5, 1.05)
        row0 = stable_row(lbl0, slot0, buff=0.35)
        lbl1 = t("特征向量梯度", 26, WHITE, "BOLD")
        slot1 = dynamic_slot(1.9, 1.05)
        row1 = stable_row(lbl1, slot1, buff=0.35)
        lbl2 = t("特征值梯度范数", 26, WHITE, "BOLD")
        slot2 = dynamic_slot(2.1, 1.05)
        row2 = stable_row(lbl2, slot2, buff=0.35)
        page1 = page_stack(head, note, row0, row1, row2, buff=0.85)
        layout_page(page1)

        self.at_clip("S5-c01")
        self.play(type_in(head, run_time=0.8), type_in(note, run_time=0.7), run_time=1.0)  # 0.00 -> 1.00
        self.at_clip("S5-c02")
        n0 = self.counter_value(1.0, 0.02, decimals=2, suffix="", size=46, color=WHITE, run_time=1.2,
                                anchor=slot0, extra_anims=[type_in(lbl0, run_time=0.6)])
        self.wait(0.05)
        n1 = self.counter_value(0.5, 18.0, decimals=1, suffix="", size=50, color=RED, run_time=1.5,
                                anchor=slot1, extra_anims=[type_in(lbl1, run_time=0.6)])
        self.at_clip("S5-c03")
        n2 = self.counter_value(0, 1.0, decimals=3, suffix=" 不动", size=44, color=GREEN, run_time=1.4,
                                anchor=slot2, extra_anims=[type_in(lbl2, run_time=0.6)])

        # 页2：互相排斥，顶在有限值上（c04-c06）
        h2 = t("间距不会缩到零", 34, YELL, "BOLD")
        card1 = _card("扰动让靠近的特征值\n互相排斥", 5.9, 1.7, CYAN, WHITE, 32, CARD_FILL, "BOLD")
        lblP = t("顶在有限的", 26, WHITE, "BOLD")
        slotP = dynamic_slot(1.0, 1.1)
        rowP = stable_row(lblP, slotP, buff=0.35)
        line2 = t("真正坑人的是这，不是无穷大", 36, RED, "BOLD")
        page2 = page_stack(h2, card1, rowP, line2, buff=1.15)
        layout_page(page2)

        self.at_clip("S5-c04")
        self.play(FadeOut(head), FadeOut(note),
                  FadeOut(lbl0), FadeOut(slot0), FadeOut(n0),
                  FadeOut(lbl1), FadeOut(slot1), FadeOut(n1),
                  FadeOut(lbl2), FadeOut(slot2), FadeOut(n2),
                  type_in(h2, run_time=0.9), run_time=1.1)
        self.wait(0.1)
        self.play_scroll_unroll(card1, run_time=1.1)
        self.at_clip("S5-c05")
        nP = self.counter_value(0, 18, suffix=" 上", size=48, color=GREEN, run_time=1.0,
                                anchor=slotP, extra_anims=[type_in(lblP, run_time=0.6)])
        self.at_clip("S5-c06")
        self.play(type_in(line2, run_time=1.0))

        # 页3：奇形怪状的操作（c07-c09）
        h3 = t("奇形怪状的操作", 34, YELL, "BOLD")
        cA = _card("cumsum 反向\n还是 cumsum", 5.9, 1.2, CYAN, WHITE, 30, CARD_FILL, "BOLD")
        cB = _card("gather 与 scatter 互为转置", 5.9, 1.2, GREEN, WHITE, 28, CARD_FILL, "BOLD")
        cC = _card("重复索引：梯度要累加", 5.9, 1.2, YELL, WHITE, 30, CARD_FILL, "BOLD")
        page3 = page_stack(h3, cA, cB, cC, buff=1.02)
        layout_page(page3)

        self.at_clip("S5-c07")
        self.play(FadeOut(h2), FadeOut(card1), FadeOut(lblP), FadeOut(slotP), FadeOut(nP),
                  FadeOut(line2), type_in(h3, run_time=0.9), run_time=1.1)
        self.wait(0.1)
        self.play_scroll_unroll(cA, run_time=1.1)
        self.at_clip("S5-c08")
        self.play_scroll_unroll(cB, run_time=1.0)
        self.at_clip("S5-c09")
        self.play_scroll_unroll(cC, run_time=1.0)

        # 页4：量化直通估计器（c10-c11）
        h4 = t("量化里的直通估计器", 34, YELL, "BOLD")
        formula = MathTex(
            r"\frac{\partial L}{\partial W_{\mathrm{master}}}"
            r"\approx\frac{\partial L}{\partial W_{\mathrm{quantized}}}",
            font_size=44, color=WHITE,
        )
        fit(formula, 0.88)
        card4 = _card("前向低精度，反向回传主权重", 5.9, 1.3, CYAN, WHITE, 28, CARD_FILL, "BOLD")
        card5 = _card("这些规则不是推导\n而是工程上选出来", 5.9, 2.0, YELL, WHITE, 34, CARD_FILL, "BOLD")
        page4 = page_stack(h4, formula, card4, card5, buff=1.05)
        layout_page(page4)

        self.at_clip("S5-c10")
        self.play(FadeOut(h3), FadeOut(cA), FadeOut(cB), FadeOut(cC),
                  type_in(h4, run_time=0.9), run_time=1.1)
        self.wait(0.1)
        self.play(FadeIn(formula, shift=DOWN * 0.05), run_time=0.9)
        self.wait(0.1)
        self.play_scroll_unroll(card4, run_time=1.1)
        self.at_clip("S5-c11")
        self.play_scroll_unroll(card5, run_time=1.1)
        self.wait(0.1)
        self.emphasize(card5, run_time=0.8)                                        # (5/5)
        _align_end(self, 0.6)
        self.transition_out(h4, formula, card4, card5, f, run_time=0.6)
        self.pad_to_voice()


# ---------------- S6 裁判与收尾 ----------------
class S6(_Base):
    def construct(self):
        self.bg()
        f = _footer(self)

        # 页1：差分才是裁判（c01-c04）
        head = t("谁保证这些公式是对的？", 34, YELL, "BOLD")
        big = t("差分才是裁判", 50, YELL, "BOLD")
        card1 = _card("与解析式对上全是 0\n只证明用了同一个公式", 5.9, 2.0, CYAN, WHITE, 28, CARD_FILL, "BOLD")
        card2 = _card("差分不看公式\n它自己动手试", 5.9, 1.6, GREEN, WHITE, 30, CARD_FILL, "BOLD")
        page1 = page_stack(head, big, card1, card2, buff=1.05)
        layout_page(page1)

        self.at_clip("S6-c01")
        self.play(type_in(head, run_time=0.8), run_time=0.8)                       # 0.00 -> 0.80
        self.at_clip("S6-c02")
        self.play(type_in(big, run_time=0.9))
        self.at_clip("S6-c03")
        self.play_scroll_unroll(card1, run_time=1.1)
        self.at_clip("S6-c04")
        self.play_scroll_unroll(card2, run_time=1.1)

        # 页2：两边都挂 CI（c05-c06）
        h2 = t("把「公式对不对」变成测试题", 32, YELL, "BOLD")
        fit(h2, 0.95)
        cardP = _card("PyTorch gradcheck", 5.9, 1.8, CYAN, WHITE, 34, CARD_FILL, "BOLD")
        cardJ = _card("jax check_grads", 5.9, 1.8, GREEN, WHITE, 34, CARD_FILL, "BOLD")
        line = t("两边都挂上持续集成", 30, MUTED)
        page2 = page_stack(h2, cardP, cardJ, line, buff=1.15)
        layout_page(page2)

        self.at_clip("S6-c05")
        self.play(FadeOut(head), FadeOut(big), FadeOut(card1), FadeOut(card2),
                  type_in(h2, run_time=0.9), type_in(line, run_time=0.7), run_time=1.2)
        self.wait(0.1)
        self.play_scroll_unroll(cardP, run_time=1.0)
        self.at_clip("S6-c06")
        self.play_scroll_unroll(cardJ, run_time=1.0)

        # 页3：float32 精度坑（c07-c09）
        h3 = t("一个小坑：jax 默认三十二位浮点", 30, YELL, "BOLD")
        fit(h3, 0.95)
        cardF = _card("jax 默认：float32", 5.9, 1.8, CYAN, WHITE, 34, CARD_FILL, "BOLD")
        lbl1 = t("二阶导相对误差", 28, WHITE, "BOLD")
        slot1 = dynamic_slot(2.4, 1.1)
        row1 = stable_row(lbl1, slot1, buff=0.35)
        lbl2 = t("六十四位降到", 28, WHITE, "BOLD")
        tex16 = MathTex(r"10^{-16}", font_size=48, color=GREEN)
        row2 = stable_row(lbl2, tex16, buff=0.4)
        page3 = page_stack(h3, cardF, row1, row2, buff=1.12)
        layout_page(page3)

        self.at_clip("S6-c07")
        self.play(FadeOut(h2), FadeOut(cardP), FadeOut(cardJ), FadeOut(line),
                  type_in(h3, run_time=0.9), run_time=1.1)
        self.wait(0.1)
        self.play_scroll_unroll(cardF, run_time=1.0)
        self.at_clip("S6-c08")
        n1 = self.counter_value(0, 0.0094, decimals=4, suffix="", size=48, color=RED, run_time=1.3,
                                anchor=slot1, extra_anims=[type_in(lbl1, run_time=0.6)])
        self.at_clip("S6-c09")
        self.play(FadeIn(tex16, shift=DOWN * 0.05), type_in(lbl2, run_time=0.7), run_time=1.0)

        # 页4：公式是谁写的（c10-c12）
        h4 = t("所以公式是谁写的？", 34, YELL, "BOLD")
        c1 = _card("绝大部分公式都\n是链式法则拼的", 5.9, 1.6, CYAN, WHITE, 30, CARD_FILL, "BOLD")
        c2 = _card("极少数：硬骨头\n黑盒与特征分解", 5.9, 2.0, YELL, WHITE, 30, CARD_FILL, "BOLD")
        line4 = t("只需为每个黑盒准备公式", 38, GREEN, "BOLD")
        page4 = page_stack(h4, c1, c2, line4, buff=1.15)
        layout_page(page4)

        self.at_clip("S6-c10")
        self.play(FadeOut(h3), FadeOut(cardF), FadeOut(lbl1), FadeOut(n1), FadeOut(lbl2), FadeOut(tex16),
                  type_in(h4, run_time=0.9), run_time=1.1)
        self.at_clip("S6-c11")
        self.play_scroll_unroll(c1, run_time=1.0)
        self.wait(0.1)
        self.play_scroll_unroll(c2, run_time=1.1)
        self.at_clip("S6-c12")
        self.play(type_in(line4, run_time=0.9))

        # 页5：品牌尾卡四要素（c13）
        pre = t("AI中的数学 · 矩阵微分与自动微分", 24, MUTED)
        title = t("《导数公式不是人写的，除了算特征值这种》", 24, WHITE, "BOLD")
        title.set_width(6.9)
        logo = ImageMobject(str(AVATAR))
        logo.scale_to_fit_width(2.4)
        follow = t("关注「数解AI」", 36, YELL, "BOLD")
        guide = t("查看公众号文章", 30, GREEN, "BOLD")
        page5 = page_stack(pre, title, logo, follow, guide, buff=0.86)
        layout_page(page5)

        self.at_clip("S6-c13")
        self.play(FadeOut(h4), FadeOut(c1), FadeOut(c2), FadeOut(line4),
                  type_in(pre, run_time=0.7), type_in(title, run_time=0.7),
                  FadeIn(logo, shift=DOWN * 0.05), type_in(follow, run_time=0.8),
                  type_in(guide, run_time=0.8), run_time=1.2)
        _align_end(self, 0.6)
        self.transition_out(pre, title, logo, follow, guide, f, run_time=0.6)
        self.pad_to_voice()
