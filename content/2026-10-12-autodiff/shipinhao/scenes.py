#!/usr/bin/env python3
"""《训练一步要算几千亿个导数，自动微分如何加速几千倍？》视频号 Manim 动画（竖屏 1080×1920）

6 个场景 S1-S6，与 storyboard.md 一一对应（AI中的数学 · 矩阵微分与自动微分第 1 篇）。
- 配音：DeepSeek TTS 男声 tide（逐句合成 + 精确拼接句级时间轴 tts/sentence-boundaries.json）
- 时间轴：at_clip("S1-c01") 挂 sentence-boundaries.json 的 clip 起点（先声音后动画门禁）
- 布局：整页规划（page_stack + layout_page / page_auto），上下留白各 ≤ 10%
- 动画降噪：v2 动效 0 处；emphasize 5 次（S1 5520亿 / S1 撞墙 / S2 全进不去 / S2 全都能求导 / S3 反向一次就够）
- 数字台词配动效：5520 亿 / 3765.5 ms / 2.0 ms / 2000 倍 用 counter_value

用法（shipinhao 目录内执行）：
  MANIM_STRICT_TIMELINE=1 MANIM_STRICT_WIDTH=1 /usr/bin/python3 -m manim render -ql --disable_caching scenes.py S1 S2 S3 S4 S5 S6
  MANIM_STRICT_TIMELINE=1 MANIM_STRICT_WIDTH=1 /usr/bin/python3 -m manim render -qm --disable_caching scenes.py S1 S2 S3 S4 S5 S6
"""
from __future__ import annotations

import pathlib
import sys

import numpy as np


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

VOICE_DUR = {"S1": 27.681, "S2": 48.655, "S3": 32.295, "S4": 36.625, "S5": 40.272, "S6": 35.278}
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


# ---------------- S1 开场钩子：5520 亿个导数 ----------------
class S1(_Base):
    def construct(self):
        self.bg()
        f = _footer(self)

        # 页1：5520 亿参数，一步要算 5520 亿个导数（c01-c03）
        head1 = t("5520 亿个参数，训练一步", 36, YELL, "BOLD")
        sub1 = t("就要给每一个参数算出一个导数", 30, WHITE, "BOLD")
        note = t("以 DeepSeek V4.1-Flash 为例", 22, MUTED)
        lbl1 = t("一步要算", 30, WHITE, "BOLD")
        slot1 = dynamic_slot(3.0, 1.2)
        row1 = stable_row(lbl1, slot1, buff=0.40)
        page1 = page_stack(head1, sub1, note, row1, buff=1.65)
        layout_page(page1)

        self.at_clip("S1-c01")
        self.play(type_in(head1, run_time=0.9), type_in(sub1, run_time=0.9),
                  type_in(note, run_time=0.8), run_time=1.1)                          # 0.00 -> 1.10
        self.at_clip("S1-c02")
        n1 = self.counter_value(0, 5520, suffix=" 亿个导数", size=54, color=YELL, run_time=1.6,
                                anchor=slot1, extra_anims=[type_in(lbl1, run_time=0.7)])  # 3.24 -> 4.84
        self.at_clip("S1-c03")
        self.emphasize(n1, run_time=0.8)                                           # 6.12 -> 6.92 (1/5)
        # c04：教科书推一整页纸
        l1 = t("教科书里，算一个导数", 54, WHITE, "BOLD")
        l2 = t("要推一整页纸", 68, YELL, "BOLD")
        page_auto(l1, l2)

        self.at_clip("S1-c04")
        self.play(FadeOut(head1), FadeOut(sub1), FadeOut(note), FadeOut(row1), FadeOut(n1),
                  type_in(l1, run_time=1.0), type_in(l2, run_time=1.0), run_time=1.2)  # 8.12 -> 9.32
        # c05：那不是慢几千亿倍？
        q1 = t("5520 亿个导数，每个都单独算一遍", 42, WHITE, "BOLD")
        q2 = t("那不是慢几千亿倍？", 54, YELL, "BOLD")
        page_auto(q1, q2)

        self.at_clip("S1-c05")
        self.play(FadeOut(l1), FadeOut(l2), type_in(q1, run_time=1.0),
                  type_in(q2, run_time=1.0), run_time=1.2)                             # 12.51 -> 13.71
        # c06-c07：2026 年 9 月开源的 DeepSeek V4.1-Flash，总参数 5520 亿
        h2 = t("这个数不是虚的", 36, YELL, "BOLD")
        name = t("DeepSeek V4.1-Flash", 34, CYAN, "BOLD")
        l3 = t("2026 年 9 月开源", 26, MUTED)
        lbl2 = t("总参数", 30, WHITE, "BOLD")
        slot2 = dynamic_slot(2.2, 1.2)
        row2 = stable_row(lbl2, slot2, buff=0.40)
        page4 = page_stack(h2, name, l3, row2, buff=1.6)
        layout_page(page4)

        self.at_clip("S1-c06")
        self.play(FadeOut(q1), FadeOut(q2), type_in(h2, run_time=0.9),
                  type_in(name, run_time=0.9), type_in(l3, run_time=0.7), run_time=1.2)  # 16.71 -> 17.91
        self.at_clip("S1-c07")
        n2 = self.counter_value(0, 5520, suffix=" 亿", size=56, color=YELL, run_time=1.5,
                                anchor=slot2, extra_anims=[type_in(lbl2, run_time=0.7)])  # 21.76 -> 23.26
        # c08：求导有三条路，两条撞墙
        t1 = t("求导有三条路", 54, WHITE, "BOLD")
        t2 = t("其中两条，撞墙", 62, RED, "BOLD")
        page_auto(t1, t2)

        self.at_clip("S1-c08")
        self.play(FadeOut(h2), FadeOut(name), FadeOut(l3), FadeOut(row2), FadeOut(n2),
                  type_in(t1, run_time=0.9), type_in(t2, run_time=0.9), run_time=1.2)  # 24.31 -> 25.51
        self.emphasize(t2, run_time=0.8)                                           # 25.51 -> 26.31 (2/5)
        _align_end(self, 0.6)                                                       # -> 27.081
        self.transition_out(t1, t2, f, run_time=0.6)                               # -> 27.681
        self.pad_to_voice()


# ---------------- S2 三条求导路，两条撞墙 ----------------
class S2(_Base):
    def construct(self):
        self.bg()
        f = _footer(self)

        # 页1：数值微分（c01-c03）
        head = t("第一条路：数值微分", 36, YELL, "BOLD")
        cardA = _card("挪参数一点点\n看输出变多少", 5.9, 1.8, CYAN, WHITE,
                      30, CARD_FILL, "BOLD")
        cardB = _card("对函数一无所知也能用\n代价：要挪 n + 1 次", 5.9, 1.7, GREEN, WHITE,
                      28, CARD_FILL, "BOLD")
        cardC = _card("精度会被浮点表示吃掉", 5.9, 1.2, RED, WHITE,
                      30, CARD_FILL, "BOLD")
        page1 = page_stack(head, cardA, cardB, cardC, buff=1.05)
        layout_page(page1)

        self.at_clip("S2-c01")
        self.play(type_in(head, run_time=0.8))                                     # 0.00 -> 0.80
        self.wait(0.1)                                                             # -> 0.90
        self.play_scroll_unroll(cardA, run_time=1.2)                               # 0.90 -> 2.10
        self.at_clip("S2-c02")
        self.play_scroll_unroll(cardB, run_time=1.2)                               # 4.94 -> 6.14
        self.at_clip("S2-c03")
        self.play_scroll_unroll(cardC, run_time=1.2)                               # 9.57 -> 10.77

        # 页2：本机实测差分误差表（c04-c06）
        h2 = t("本机实测：x = 10⁶，sin x 中心差分", 28, YELL, "BOLD")
        fit(h2, 0.92)
        r1 = _card("步长 1e-4  →  误差 5.4e-7", 5.9, 1.0, CYAN, WHITE, 28, CARD_FILL, "BOLD")
        r2 = _card("步长 1e-6  →  误差 7.6e-6", 5.9, 1.0, CYAN, WHITE, 28, CARD_FILL, "BOLD")
        r3 = _card("步长 1e-8  →  误差 1.2e-3", 5.9, 1.0, RED, WHITE, 28, CARD_FILL, "BOLD")
        lerr = t("步长越小，误差反而越大", 36, YELL, "BOLD")
        page2 = page_stack(h2, r1, r2, r3, lerr, buff=0.80)
        layout_page(page2)

        self.at_clip("S2-c04")
        self.play(FadeOut(head), FadeOut(cardA), FadeOut(cardB), FadeOut(cardC),
                  type_in(h2, run_time=1.0), run_time=1.1)                             # 12.28 -> 13.38
        self.play_scroll_unroll(r1, run_time=0.9)                                  # 13.38 -> 14.28
        self.wait(0.1)                                                             # -> 14.38
        self.play_scroll_unroll(r2, run_time=0.9)                                  # 14.38 -> 15.28
        self.at_clip("S2-c05")
        self.play_scroll_unroll(r3, run_time=1.1)                                  # 17.14 -> 18.24
        self.at_clip("S2-c06")
        self.play(type_in(lerr, run_time=1.0))                                     # 19.61 -> 20.61

        # 页3：符号微分（c07-c10）
        head3 = t("第二条路：符号微分", 36, YELL, "BOLD")
        c3a = _card("公式代进去硬推", 5.9, 1.8, GREEN, WHITE,
                    30, CARD_FILL, "BOLD")
        c3b = _card("但表达式规模指数爆炸", 5.9, 1.3, RED, WHITE,
                    30, CARD_FILL, "BOLD")
        c3c = _card("只接受数学公式\nif 循环进不去", 5.9, 1.8, RED, WHITE,
                    28, CARD_FILL, "BOLD")
        page3 = page_stack(head3, c3a, c3b, c3c, buff=0.95)
        layout_page(page3)

        self.at_clip("S2-c07")
        self.play(FadeOut(h2), FadeOut(r1), FadeOut(r2), FadeOut(r3), FadeOut(lerr),
                  type_in(head3, run_time=1.0), run_time=1.1)                          # 21.85 -> 22.95
        self.play_scroll_unroll(c3a, run_time=1.1)                                 # 22.95 -> 24.05
        self.at_clip("S2-c08")
        self.play_scroll_unroll(c3b, run_time=1.1)                                 # 25.24 -> 26.34
        self.at_clip("S2-c09")
        self.play_scroll_unroll(c3c, run_time=1.2)                                 # 28.96 -> 30.16
        self.at_clip("S2-c10")
        self.emphasize(c3c[1], run_time=0.7, scale_factor=1.0)                     # 32.75 -> 33.45 (3/5)

        # 页4：自动微分 + 三岔路概念图（c11-c12）
        head4 = t("第三条路：自动微分", 36, YELL, "BOLD")
        img = _img("s2-three-roads-round.png", 5.0)
        c4a = _card("对这次求值过程求导", 5.9, 1.4, CYAN, WHITE, 30, CARD_FILL, "BOLD")
        c4b = _card("不对数学表达式求导", 5.9, 1.4, GREEN, WHITE, 30, CARD_FILL, "BOLD")
        page4 = page_stack(head4, img, c4a, c4b, buff=0.55)
        layout_page(page4)

        self.at_clip("S2-c11")
        self.play(FadeOut(head3), FadeOut(c3a), FadeOut(c3b), FadeOut(c3c),
                  type_in(head4, run_time=1.0), FadeIn(img, shift=DOWN * 0.05), run_time=1.2)  # 36.13 -> 37.33
        self.play_scroll_unroll(c4a, run_time=1.1)                                 # 37.33 -> 38.43
        self.at_clip("S2-c12")
        self.play_scroll_unroll(c4b, run_time=1.1)                                 # 40.62 -> 41.72

        # 页5：关键词是程序（c13-c14）
        l4a = t("关键词是程序", 60, CYAN, "BOLD")
        l4b = t("if、循环、递归，全都能求导", 48, YELL, "BOLD")
        page_auto(l4a, l4b)

        self.at_clip("S2-c13")
        self.play(FadeOut(head4), FadeOut(img), FadeOut(c4a), FadeOut(c4b),
                  type_in(l4a, run_time=1.0), run_time=1.1)                          # 43.40 -> 44.50
        self.at_clip("S2-c14")
        self.play(type_in(l4b, run_time=1.1))                                      # 45.02 -> 46.12
        self.emphasize(l4b, run_time=0.8)                                          # 46.12 -> 46.92 (4/5)
        _align_end(self, 0.6)                                                       # -> 48.055
        self.transition_out(l4a, l4b, f, run_time=0.6)                             # -> 48.655
        self.pad_to_voice()


# ---------------- S3 雅可比：要行还是要列 ----------------
class S3(_Base):
    def construct(self):
        self.bg()
        f = _footer(self)

        # 页1：雅可比矩阵（c01-c03）
        head = t("为什么反向一次就能拿全梯度？", 34, YELL, "BOLD")
        fit(head, 0.95)
        jac = MathTex(
            r"J = \begin{bmatrix}"
            r"\frac{\partial y_1}{\partial x_1} & \cdots & \frac{\partial y_1}{\partial x_n} \\"
            r"\vdots & \ddots & \vdots \\"
            r"\frac{\partial y_m}{\partial x_1} & \cdots & \frac{\partial y_m}{\partial x_n}"
            r"\end{bmatrix}",
            font_size=44, color=WHITE,
        )
        fit(jac, 0.87)
        cap = t("输入动一点，输出动多少", 32, WHITE, "BOLD")
        page1 = page_stack(head, jac, cap, buff=2.0)
        layout_page(page1)

        self.at_clip("S3-c01")
        self.play(type_in(head, run_time=0.9))                                     # 0.00 -> 0.90
        self.at_clip("S3-c02")
        self.play(FadeIn(jac, shift=DOWN * 0.05), run_time=1.1)                    # 3.26 -> 4.36
        self.at_clip("S3-c03")
        self.play(type_in(cap, run_time=1.0))                                      # 8.34 -> 9.34

        # 页2：多层连乘 + 两个方向（c04-c05）
        h2 = t("多层拼起来：各层雅可比连乘", 32, YELL, "BOLD")
        f2 = MathTex(r"J_{f \circ g} = J_f \cdot J_g", font_size=64, color=WHITE)
        card = _card("矩阵乘法不能交换\n所以乘进去有两个方向", 5.9, 2.6, CYAN, WHITE,
                     30, CARD_FILL, "BOLD")
        page2 = page_stack(h2, f2, card, buff=2.0)
        layout_page(page2)

        self.at_clip("S3-c04")
        self.play(FadeOut(head), FadeOut(jac), FadeOut(cap), type_in(h2, run_time=1.0),
                  run_time=1.1)                                                     # 9.80 -> 10.90
        self.play(FadeIn(f2, shift=DOWN * 0.05), run_time=0.9)                     # 10.90 -> 11.80
        self.at_clip("S3-c05")
        self.play_scroll_unroll(card, run_time=1.2)                                # 13.54 -> 14.74

        # 页3：右乘一列 / 左乘一行（c06-c07）
        h3 = t("乘进去有两个方向", 36, YELL, "BOLD")
        cardR = _card("从右边乘向量\n一次给你一列", 5.9, 1.8, CYAN, WHITE,
                      30, CARD_FILL, "BOLD")
        cardL = _card("从左边乘向量\n一次给你一行", 5.9, 1.8, GREEN, WHITE,
                      30, CARD_FILL, "BOLD")
        page3 = page_stack(h3, cardR, cardL, buff=1.45)
        layout_page(page3)

        self.at_clip("S3-c06")
        self.play(FadeOut(h2), FadeOut(f2), FadeOut(card), type_in(h3, run_time=1.0),
                  run_time=1.1)                                                     # 17.22 -> 18.32
        self.play_scroll_unroll(cardR, run_time=1.2)                               # 18.32 -> 19.52
        self.at_clip("S3-c07")
        self.play_scroll_unroll(cardL, run_time=1.2)                               # 20.21 -> 21.41

        # 页4：训练时损失只有一行（c08-c09）
        h4 = t("训练时，输出是一个损失", 32, YELL, "BOLD")
        grad = MathTex(
            r"\nabla L = \left[\frac{\partial L}{\partial x_1},\ \cdots,\ "
            r"\frac{\partial L}{\partial x_n}\right]",
            font_size=38, color=WHITE,
        )
        fit(grad, 0.85)
        card4 = _card("输出只有一行\n这行就是梯度", 5.9, 1.8, YELL, WHITE,
                      30, CARD_FILL, "BOLD")
        page4 = page_stack(h4, grad, card4, buff=1.95)
        layout_page(page4)

        self.at_clip("S3-c08")
        self.play(FadeOut(h3), FadeOut(cardR), FadeOut(cardL), type_in(h4, run_time=1.0),
                  run_time=1.1)                                                     # 23.54 -> 24.64
        self.play(FadeIn(grad, shift=DOWN * 0.05), run_time=0.9)                   # 24.64 -> 25.54
        self.at_clip("S3-c09")
        self.play_scroll_unroll(card4, run_time=1.2)                               # 26.72 -> 27.92

        # 页5：正向 n 次，反向一次（c10）
        g1 = t("正向要 n 次才凑齐", 52, WHITE, "BOLD")
        g2 = t("反向一次就够", 62, YELL, "BOLD")
        page_auto(g1, g2, buff=0.8)

        self.at_clip("S3-c10")
        self.play(FadeOut(h4), FadeOut(grad), FadeOut(card4),
                  type_in(g1, run_time=1.0), type_in(g2, run_time=1.0), run_time=1.2)  # 28.71 -> 29.91
        self.emphasize(g2, run_time=0.8, scale_factor=1.05)                        # 29.91 -> 30.71 (5/5)
        _align_end(self, 0.6)                                                       # -> 31.695
        self.transition_out(g1, g2, f, run_time=0.6)                               # -> 32.295
        self.pad_to_voice()


# ---------------- S4 代价在内存：记账本 + 真实踩坑 ----------------
class S4(_Base):
    def construct(self):
        self.bg()
        f = _footer(self)

        # 页1：计算图 / 记账（c01-c03）
        head = t("代价落到了内存上", 36, YELL, "BOLD")
        img = _img("s4-tape-round.png", 5.2)
        cardA = _card("正向：中间值用完就丢", 5.9, 1.2, GREEN, WHITE, 30, CARD_FILL, "BOLD")
        cardB = _card("反向：每一层的中间值都先留着", 5.9, 1.2, CYAN, WHITE, 28, CARD_FILL, "BOLD")
        page1 = page_stack(head, img, cardA, cardB, buff=0.62)
        layout_page(page1)

        self.at_clip("S4-c01")
        self.play(type_in(head, run_time=0.9), FadeIn(img, shift=DOWN * 0.05), run_time=1.1)  # 0.00 -> 1.10
        self.at_clip("S4-c02")
        self.play_scroll_unroll(cardA, run_time=1.1)                               # 2.00 -> 3.10
        self.at_clip("S4-c03")
        self.play_scroll_unroll(cardB, run_time=1.2)                               # 4.71 -> 5.91

        # 页2：这就是计算图，或者叫记账（c04）
        g1 = t("这就是计算图", 56, WHITE, "BOLD")
        g2 = t("或者叫记账", 64, YELL, "BOLD")
        page_auto(g1, g2, buff=1.3)

        self.at_clip("S4-c04")
        self.play(FadeOut(head), FadeOut(img), FadeOut(cardA), FadeOut(cardB),
                  type_in(g1, run_time=1.0), type_in(g2, run_time=1.0), run_time=1.2)  # 9.45 -> 10.65

        # 页3：另一个坑——fanout 梯度要累加（c05-c07）
        h5 = t("还有个坑：同一个结果被几条路用到", 30, YELL, "BOLD")
        fit(h5, 0.95)
        cardX = _card("同一个中间结果，被几条路用到", 5.9, 1.4, CYAN, WHITE,
                      28, CARD_FILL, "BOLD")
        cardY = _card("梯度要加起来\n不能直接覆盖", 5.9, 1.7, GREEN, WHITE,
                      30, CARD_FILL, "BOLD")
        cardZ = _card("写错不会报错\n只会静默地给你错梯度", 5.9, 1.8, RED, WHITE,
                      28, CARD_FILL, "BOLD")
        page5 = page_stack(h5, cardX, cardY, cardZ, buff=0.62)
        layout_page(page5)

        self.at_clip("S4-c05")
        self.play(FadeOut(g1), FadeOut(g2), type_in(h5, run_time=1.0), run_time=1.1)  # 12.24 -> 13.34
        self.play_scroll_unroll(cardX, run_time=1.1)                               # 13.34 -> 14.44
        self.at_clip("S4-c06")
        self.play_scroll_unroll(cardY, run_time=1.1)                               # 15.67 -> 16.77
        self.at_clip("S4-c07")
        self.play_scroll_unroll(cardZ, run_time=1.2)                               # 18.62 -> 19.82

        # 页4：真实踩坑——softmax 对称放过（c08-c09）
        h6 = t("我第一版把雅可比的行列写反了", 32, YELL, "BOLD")
        fit(h6, 0.95)
        cardP = _card("softmax 检查，居然通过了", 5.9, 1.8, GREEN, WHITE,
                      30, CARD_FILL, "BOLD")
        cardQ = _card("因为它是对称矩阵", 5.9, 1.8, GREEN, WHITE,
                      30, CARD_FILL, "BOLD")
        page6 = page_stack(h6, cardP, cardQ, buff=1.50)
        layout_page(page6)

        self.at_clip("S4-c08")
        self.play(FadeOut(h5), FadeOut(cardX), FadeOut(cardY), FadeOut(cardZ),
                  type_in(h6, run_time=1.0), run_time=1.1)                              # 22.20 -> 23.30
        self.play_scroll_unroll(cardP, run_time=1.2)                               # 23.30 -> 24.50
        self.at_clip("S4-c09")
        self.play_scroll_unroll(cardQ, run_time=1.1)                               # 27.13 -> 28.23

        # 页5：y = A x 把错误抓住 + 教训（c10-c11）
        m = MathTex(r"y = Ax", font_size=58, color=CYAN)
        cap = t("最后是它把错误抓住了", 32, WHITE, "BOLD")
        cardL = _card("教训：形状检查\n要挑非对称函数", 5.9, 2.6, YELL, WHITE,
                      30, CARD_FILL, "BOLD")
        page7 = page_stack(m, cap, cardL, buff=1.75)
        layout_page(page7)

        self.at_clip("S4-c10")
        self.play(FadeOut(h6), FadeOut(cardP), FadeOut(cardQ), FadeIn(m, shift=DOWN * 0.05),
                  type_in(cap, run_time=1.0), run_time=1.1)                              # 29.10 -> 30.20
        self.at_clip("S4-c11")
        self.play_scroll_unroll(cardL, run_time=1.2)                               # 32.32 -> 33.52
        _align_end(self, 0.6)                                                       # -> 36.025
        self.transition_out(m, cap, cardL, f, run_time=0.6)                        # -> 36.625
        self.pad_to_voice()


# ---------------- S5 两千倍差距 + 伴随算子 ----------------
class S5(_Base):
    def construct(self):
        self.bg()
        f = _footer(self)

        # 页1：4096 维实测对比（c01-c04）
        head = t("同一道题，差距有多大？", 34, YELL, "BOLD")
        l1 = t("4096 维函数，求一次梯度", 26, MUTED)
        lblf = t("正向逐列", 28, WHITE, "BOLD")
        slotf = dynamic_slot(2.9, 1.0)
        rowf = stable_row(lblf, slotf, buff=0.35)
        lblb = t("反向一次", 28, WHITE, "BOLD")
        slotb = dynamic_slot(2.9, 1.0)
        rowb = stable_row(lblb, slotb, buff=0.35)
        lblx = t("快了近", 30, WHITE, "BOLD")
        slotx = dynamic_slot(2.0, 1.2)
        rowx = stable_row(lblx, slotx, buff=0.35)
        note = t("而且和参数有多少个几乎无关", 28, CYAN, "BOLD")
        page1 = page_stack(head, l1, rowf, rowb, rowx, note, buff=0.55)
        layout_page(page1)

        self.at_clip("S5-c01")
        self.play(type_in(head, run_time=0.8))                                     # 0.00 -> 0.80
        self.at_clip("S5-c02")
        self.play(type_in(l1, run_time=0.8))                                       # 2.53 -> 3.33
        self.wait(0.1)                                                             # -> 3.43
        nf = self.counter_value(0, 3765.5, decimals=1, suffix=" ms", size=48, color=WHITE,
                                run_time=1.6, anchor=slotf,
                                extra_anims=[type_in(lblf, run_time=0.6)])          # 3.33 -> 4.93
        self.at_clip("S5-c03")
        nb = self.counter_value(0, 2.0, decimals=1, suffix=" ms", size=48, color=CYAN,
                                run_time=1.2, anchor=slotb,
                                extra_anims=[type_in(lblb, run_time=0.6)])          # 8.44 -> 9.64
        self.wait(0.1)                                                             # -> 9.74
        nx = self.counter_value(0, 2000, suffix=" 倍", size=56, color=YELL, run_time=1.3,
                                anchor=slotx,
                                extra_anims=[type_in(lblx, run_time=0.5)])          # 9.64 -> 10.94
        self.at_clip("S5-c04")
        self.play(type_in(note, run_time=1.0))                                     # 11.97 -> 12.97

        # 页2：vjp / jvp 单次 3 倍，差别只在叫几次（c05-c07）
        head2 = t("提醒一句：单次调用开销", 32, YELL, "BOLD")
        card1 = _card("vjp 约 3 倍开销", 5.9, 1.5, CYAN, WHITE,
                      30, CARD_FILL, "BOLD")
        card2 = _card("jvp：也是 3 倍", 5.9, 1.5, GREEN, WHITE,
                      30, CARD_FILL, "BOLD")
        line2 = t("差别只在叫几次", 42, YELL, "BOLD")
        page2 = page_stack(head2, card1, card2, line2, buff=1.0)
        layout_page(page2)

        self.at_clip("S5-c05")
        self.play(FadeOut(head), FadeOut(l1), FadeOut(rowf), FadeOut(nf),
                  FadeOut(rowb), FadeOut(nb), FadeOut(rowx), FadeOut(nx), FadeOut(note),
                  type_in(head2, run_time=1.0), run_time=1.1)                              # 15.64 -> 16.74
        self.play_scroll_unroll(card1, run_time=1.1)                               # 16.74 -> 17.84
        self.at_clip("S5-c06")
        self.play_scroll_unroll(card2, run_time=1.1)                               # 19.97 -> 21.07
        self.at_clip("S5-c07")
        self.play(type_in(line2, run_time=1.0))                                    # 21.55 -> 22.55

        # 页3：省下算力换显存，重算（c08-c09）
        head3 = t("省下的算力，换到了显存上", 32, YELL, "BOLD")
        img = _img("s5-collapse-round.png", 5.2)
        card3 = _card("大模型训练要重算\n把中间值扔掉，反向之前再跑前向", 5.9, 2.2, CYAN, WHITE,
                      28, CARD_FILL, "BOLD")
        page3 = page_stack(head3, img, card3, buff=0.9)
        layout_page(page3)

        self.at_clip("S5-c08")
        self.play(FadeOut(head2), FadeOut(card1), FadeOut(card2), FadeOut(line2),
                  type_in(head3, run_time=1.0), FadeIn(img, shift=DOWN * 0.05), run_time=1.2)  # 23.29 -> 24.49
        self.at_clip("S5-c09")
        self.play_scroll_unroll(card3, run_time=1.2)                               # 28.40 -> 29.60

        # 页4：分布式通信算子的伴随（c10-c11）
        head4 = t("分布式里：通信算子也要有自己的伴随", 28, YELL, "BOLD")
        fit(head4, 0.95)
        card4 = _card("all-gather 的伴随是 reduce-scatter", 5.9, 2.0, GREEN, WHITE,
                      28, CARD_FILL, "BOLD")
        line4 = t("不是 all-reduce", 36, RED, "BOLD")
        page4 = page_stack(head4, card4, line4, buff=2.15)
        layout_page(page4)

        self.at_clip("S5-c10")
        self.play(FadeOut(head3), FadeOut(img), FadeOut(card3),
                  type_in(head4, run_time=1.0), run_time=1.1)                              # 32.16 -> 33.26
        self.play_scroll_unroll(card4, run_time=1.2)                               # 33.26 -> 34.46
        self.at_clip("S5-c11")
        self.play(type_in(line4, run_time=0.6))                                    # 38.87 -> 39.47
        _align_end(self, 0.5)                                                       # -> 39.772
        self.transition_out(head4, card4, line4, f, run_time=0.5)                  # -> 40.272
        self.pad_to_voice()


# ---------------- S6 收尾：要行还是要列 + 互动 + 尾卡 ----------------
class S6(_Base):
    def construct(self):
        self.bg()
        f = _footer(self)

        # 页1：它凭什么快（c01-c03）
        head = t("所以它凭什么快？", 36, YELL, "BOLD")
        l1 = t("5520 亿个导数，不是一个个算的", 28, WHITE, "BOLD")
        l2 = t("是一次前向加一次反向", 40, YELL, "BOLD")
        l3 = t("乘出来的", 36, CYAN, "BOLD")
        page1 = page_stack(head, l1, l2, l3, buff=1.75)
        layout_page(page1)

        self.at_clip("S6-c01")
        self.play(type_in(head, run_time=0.8))                                     # 0.00 -> 0.80
        self.at_clip("S6-c02")
        self.play(type_in(l1, run_time=1.0))                                       # 1.63 -> 2.63
        self.at_clip("S6-c03")
        self.play(type_in(l2, run_time=1.0), type_in(l3, run_time=0.8), run_time=1.2)  # 5.41 -> 6.61

        # 页2：判断标准：要行还是要列（c04-c06）
        h1 = t("判断标准只有一条", 34, YELL, "BOLD")
        h2 = t("你要的是行，还是列？", 44, WHITE, "BOLD")
        c1 = _card("输入多、输出一个数\n那是训练，用反向", 5.9, 1.7, CYAN, WHITE,
                   30, CARD_FILL, "BOLD")
        c2 = _card("输入少、输出多\n那就直接用正向", 5.9, 1.4, GREEN, WHITE,
                   30, CARD_FILL, "BOLD")
        page2 = page_stack(h1, h2, c1, c2, buff=0.95)
        layout_page(page2)

        self.at_clip("S6-c04")
        self.play(FadeOut(head), FadeOut(l1), FadeOut(l2), FadeOut(l3),
                  type_in(h1, run_time=0.9), type_in(h2, run_time=1.0), run_time=1.2)  # 8.50 -> 9.70
        self.at_clip("S6-c05")
        self.play_scroll_unroll(c1, run_time=1.2)                                  # 12.77 -> 13.97
        self.at_clip("S6-c06")
        self.play_scroll_unroll(c2, run_time=1.1)                                  # 17.22 -> 18.32

        # 页3：互动提问（c07-c08）
        q1 = t("那些看着晦涩的导数公式", 46, WHITE, "BOLD")
        q2 = t("到底是谁写的？", 56, YELL, "BOLD")
        cta = t("评论区聊聊", 54, CYAN, "BOLD")
        page_auto(q1, q2, cta)

        self.at_clip("S6-c07")
        self.play(FadeOut(h1), FadeOut(h2), FadeOut(c1), FadeOut(c2),
                  type_in(q1, run_time=1.0), type_in(q2, run_time=1.0), run_time=1.2)  # 19.88 -> 21.08
        self.at_clip("S6-c08")
        self.play(type_in(cta, run_time=0.9))                                      # 24.23 -> 25.13

        # 页4：预告 + 品牌尾卡四要素（c09-c11）
        pre = t("下一篇：导数公式不是人写的", 28, WHITE, "BOLD")
        title = t("《训练一步要算几千亿个导数，自动微分如何加速几千倍》", 24, WHITE, "BOLD")
        title.set_width(6.9)
        logo = ImageMobject(str(AVATAR))
        logo.scale_to_fit_width(2.4)
        follow = t("关注「数解AI」", 36, YELL, "BOLD")
        guide = t("查看公众号文章", 30, GREEN, "BOLD")
        page4 = page_stack(pre, title, logo, follow, guide, buff=0.9)
        layout_page(page4)

        self.at_clip("S6-c09")
        self.play(FadeOut(q1), FadeOut(q2), FadeOut(cta),
                  type_in(pre, run_time=0.9), type_in(title, run_time=1.0), run_time=1.2)  # 25.43 -> 26.63
        self.at_clip("S6-c10")
        self.play(FadeIn(logo, shift=DOWN * 0.05), type_in(follow, run_time=0.9), run_time=1.0)  # 28.92 -> 29.92
        self.at_clip("S6-c11")
        self.play(type_in(guide, run_time=0.7), run_time=0.7)                      # 31.59 -> 32.29
        self.wait(2.988)                                                            # -> 35.278
        self.pad_to_voice()
