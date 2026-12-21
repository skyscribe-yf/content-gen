#!/usr/bin/env python3
"""《流形假设：15 万像素的图片，AI 凭什么只用 43 个数就认得？》视频号 Manim 动画（竖屏 1080×1920）

6 个场景 S1-S6，与 storyboard.md 一一对应（数学直觉 / AI中的数学 系列）。
- 配音：DeepSeek TTS 男声 tide（逐句合成 + 精确拼接句级时间轴 tts/sentence-boundaries.json）
- 时间轴：at_clip("S1-c01") 挂 sentence-boundaries.json 的 clip 起点（先声音后动画门禁）
- 布局：整页规划（page_stack + layout_page / page_auto），上下留白各 ≤ 10%
- 动画降噪（决策 #51）：v2 动效 3 处（S4 trace_dot 沿驼峰滑行 / S4 breathe 补丁 / S5 breathe 文本维度条）；
  emphasize 5 次（S1 悬念 / S2 纸面金句 / S3 拼起来的 / S4 训练挣来的 / S6 没住在荒野里）
- 数字台词配动效：150528 / 43 / 200 / 90% / 0.026% 用 counter_value；比值三条 & 文本维度三条用 grow_bar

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

VOICE_DUR = {"S1": 26.437, "S2": 29.245, "S3": 39.936, "S4": 43.889, "S5": 33.696, "S6": 35.235}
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


def _head(text: str, size: float = 36) -> Text:
    return t(text, size, YELL, "BOLD")


def _img(name: str, width: float) -> ImageMobject:
    im = ImageMobject(str(IMG / name))
    im.scale_to_fit_width(width)
    return im


def _grow_bars(self, specs, run_time: float = 0.9, **kw):
    """多根条同一拍生长（预检器 serial-safe：单次 self.play 多动画）。
    specs: 每项 (bar, target_width, anchor[, extra_anims])，grow_bar 的多条版。"""
    trackers = []
    anims = []
    for spec in specs:
        bar, target, anchor = spec[0], spec[1], spec[2]
        extras = spec[3] if len(spec) > 3 else None
        tr = ValueTracker(0)
        left_bottom = bar.get_corner(DL)
        center_x = bar.get_center()[0]
        self.add(bar)

        def upd(m, bar=bar, tr=tr, anchor=anchor, lb=left_bottom, cx=center_x):
            w = tr.get_value()
            new = Rectangle(width=w, height=bar.height,
                            color=bar.get_stroke_color(),
                            fill_color=bar.get_fill_color(),
                            fill_opacity=bar.get_fill_opacity())
            if anchor == "center":
                new.move_to(np.array([cx, lb[1] + bar.height / 2, 0]))
            else:
                new.move_to(lb + RIGHT * w / 2, aligned_edge=DOWN)
            m.become(new)

        bar.add_updater(upd)
        trackers.append((bar, tr, target))
        anims.append(tr.animate.set_value(target))
        if extras:
            anims.extend(extras)
    self.play(*anims, run_time=run_time, **kw)
    for bar, tr, target in trackers:
        bar.clear_updaters()
        tr.set_value(target)
    return [b for b, _, _ in trackers]


def _bar_row(lab: str, val_text: str, color: str, ratio: float,
             track_w: float = 2.9, lab_size: int = 24, val_size: int = 24,
             track_h: float = 0.58) -> VGroup:
    """对比条行：左标签 + 底轨 + 目标宽度条 + 右端数值（稳定 box 按最终几何入页）。"""
    track = Rectangle(width=track_w, height=track_h, color=MUTED, stroke_width=1.5, fill_opacity=0)
    bar = Rectangle(width=track_w * ratio, height=track_h, color=color,
                    fill_color=color, fill_opacity=0.85)
    bar.move_to(track.get_center())
    bar.align_to(track, LEFT)
    label = t(lab, lab_size, WHITE, "BOLD")
    label.next_to(track, LEFT, buff=0.30)
    val = t(val_text, val_size, color, "BOLD")
    val.next_to(track, RIGHT, buff=0.30)
    val.align_to(track, DOWN)
    return VGroup(label, track, bar, val)


# ---------------- S1 开场钩子：15 万像素只剩 43 个数 ----------------
class S1(_Base):
    def construct(self):
        self.bg()
        f = _footer(self)

        # 页1：224×224×3 = 150,528 像素 → 描述它只要 26–43 个数（c01-c04）
        head1 = t("流形假设：15 万像素，", 38, YELL, "BOLD")
        head2 = t("凭什么只用 43 个数？", 38, YELL, "BOLD")
        note = t("以 ImageNet 图像为例", 24, MUTED)
        lbl1 = t("一张图", 30, WHITE, "BOLD")
        slot1 = dynamic_slot(3.4, 1.1)
        row1 = stable_row(lbl1, slot1, buff=0.35)
        lbl2 = t("描述它只要", 30, WHITE, "BOLD")
        slot2 = dynamic_slot(2.2, 1.1)
        row2 = stable_row(lbl2, slot2, buff=0.35)
        page1 = page_stack(head1, head2, note, row1, row2, buff=0.9)
        layout_page(page1)

        self.at_clip("S1-c01")
        self.play(type_in(head1, run_time=1.0), type_in(head2, run_time=1.0),
                  type_in(note, run_time=0.7), run_time=1.1)                     # 0.00 -> 1.10
        self.at_clip("S1-c02")
        n1 = self.counter_value(0, 150528, suffix=" 个像素", size=46, color=CYAN, run_time=1.5,
                                anchor=slot1,
                                extra_anims=[type_in(lbl1, run_time=0.6)])        # 3.19 -> 4.69
        self.wait(0.7)                                                            # -> 5.99
        self.at_clip("S1-c03")
        self.play(type_in(lbl2, run_time=0.9))                                    # 6.39 -> 7.29
        self.wait(2.3)                                                            # -> 10.19
        self.at_clip("S1-c04")
        n2 = self.counter_value(0, 43, suffix=" 个数", size=56, color=YELL, run_time=1.3,
                                anchor=slot2)                                      # 10.51 -> 11.81
        self.wait(0.8)                                                            # -> 12.81

        # 页2：悬念——中间那 15 万个像素去哪了（c05）
        q1 = t("15 万像素 → 43 个数", 44, WHITE, "BOLD")
        q2 = t("中间 15 万个像素，去哪了？", 44, YELL, "BOLD")
        page_auto(q1, q2)

        self.at_clip("S1-c05")
        self.play(FadeOut(head1), FadeOut(head2), FadeOut(note), FadeOut(row1), FadeOut(row2),
                  FadeOut(n1), FadeOut(n2),
                  type_in(q1, run_time=1.0), type_in(q2, run_time=1.0), run_time=1.2)  # 13.09 -> 14.29
        self.emphasize(q2, run_time=0.8)                                           # 14.29 -> 15.09 (1/5)
        self.wait(1.8)                                                             # -> 17.09

        # 页3：柏拉图洞穴（c06-c07）
        img = _img("s1-cave-round.png", 5.2)
        cap = t("柏拉图洞穴：囚徒把墙上的影子当成真实", 26, WHITE, "BOLD")
        fit(cap, 0.82)
        note2 = t("今天图像模型见到的，也只是这个影子", 32, YELL, "BOLD")
        fit(note2, 0.84)
        page3 = page_stack(img, cap, note2, buff=1.45)
        layout_page(page3)

        self.at_clip("S1-c06")
        self.play(FadeOut(q1), FadeOut(q2),
                  FadeIn(img, shift=DOWN * 0.05), type_in(cap, run_time=0.9),
                  run_time=1.2)                                                    # 17.67 -> 18.87
        self.wait(0.6)                                                             # -> 20.07
        self.at_clip("S1-c07")
        self.play(type_in(note2, run_time=1.0))                                    # 22.93 -> 23.93
        _align_end(self, 0.6)                                                            # -> 25.83
        self.transition_out(img, cap, note2, f, run_time=0.6)                      # 25.83 -> 26.43
        self.pad_to_voice()


# ---------------- S2 维度诅咒：AI 没被这堵墙拍死 ----------------
class S2(_Base):
    def construct(self):
        self.bg()
        f = _footer(self)

        # 页1：高维有多凶（c01-c04）
        head = _head("先把反面说清楚：高维有多凶？", 34)
        row_l = t("摸清一个 d 维立方体", 30, WHITE, "BOLD")
        row_r = stable_row(t("光把顶点采一遍就要", 27, WHITE), sup("2", "d", 46, 24, YELL),
                           t("次测量", 27, WHITE), buff=0.14)
        cardV = _card("d = 150,528 时\n比宇宙原子还多无数个数量级", 5.9, 2.2, RED, WHITE,
                      28, CARD_FILL, "BOLD")
        vc = t("维度诅咒", 58, RED, "BOLD")
        page1 = page_stack(head, row_l, row_r, cardV, vc, buff=0.62)
        layout_page(page1)

        self.at_clip("S2-c01")
        self.play(type_in(head, run_time=1.0))                                     # 0.00 -> 1.00
        self.at_clip("S2-c02")
        self.play(type_in(row_l, run_time=0.8), type_in(row_r[0], run_time=0.8),
                  FadeIn(row_r[1]), type_in(row_r[2], run_time=0.8), run_time=1.2)  # 3.40 -> 4.60
        self.wait(2.4)                                                             # -> 7.60
        self.at_clip("S2-c03")
        self.play_scroll_unroll(cardV, run_time=1.3)                               # 8.77 -> 10.07
        self.wait(2.4)                                                             # -> 13.07
        self.at_clip("S2-c04")
        self.play(type_in(vc, run_time=0.9))                                       # 14.39 -> 15.29
        self.wait(0.76)                                                            # -> 16.25

        # 页2：内在维度 vs 环境维度（c05-c07）
        head2 = _head("AI 凭什么没被这堵墙拍死？", 36)
        img = _img("s2-paper-round.png", 5.2)
        cardA = _card("学习流形需要的样本数，只随内在维度指数上涨", 5.9, 1.7, GREEN, WHITE,
                      27, CARD_FILL, "BOLD")
        cardB = _card("这些学习界里，根本不含环境维度", 5.9, 1.4, CYAN, WHITE, 28, CARD_FILL, "BOLD")
        page2 = page_stack(head2, img, cardA, cardB, buff=0.7)
        layout_page(page2)

        self.at_clip("S2-c05")
        self.play(FadeOut(head), FadeOut(row_l), FadeOut(row_r), FadeOut(cardV), FadeOut(vc),
                  type_in(head2, run_time=1.0), FadeIn(img, shift=DOWN * 0.05),
                  run_time=1.2)                                                    # 16.25 -> 17.45
        self.wait(0.8)                                                             # -> 18.85
        self.at_clip("S2-c06")
        self.play_scroll_unroll(cardA, run_time=1.3)                               # 18.85 -> 20.15
        self.wait(2.44)                                                            # -> 23.19
        self.at_clip("S2-c07")
        self.play_scroll_unroll(cardB, run_time=1.2)                               # 23.19 -> 24.39
        self.wait(1.2)                                                            # -> 25.79

        # 页3：金句（c08）
        q1 = t("房间多大不重要，", 60, WHITE, "BOLD")
        q2 = t("纸面多宽才重要", 76, YELL, "BOLD")
        page_auto(q1, q2)

        self.at_clip("S2-c08")
        self.play(FadeOut(head2), FadeOut(img), FadeOut(cardA), FadeOut(cardB),
                  type_in(q1, run_time=1.0), type_in(q2, run_time=1.0), run_time=1.2)  # 25.79 -> 26.99
        self.emphasize(q2, run_time=0.8)                                           # 26.99 -> 27.79 (2/5)
        _align_end(self, 0.6)                                                           # -> 28.645
        self.transition_out(q1, q2, f, run_time=0.6)                               # 28.645 -> 29.245
        self.pad_to_voice()


# ---------------- S3 把纸面量出来：邻居距离比 ----------------
class S3(_Base):
    def construct(self):
        self.bg()
        f = _footer(self)

        # 页1：距离比——一维 2 / 二维 1.41 / 高维趋近 1（c01-c05）
        head = _head("这张纸面怎么量？", 38)
        sub = t("拿每个点最近的两个邻居，算距离比", 28, WHITE, "BOLD")
        r1 = _bar_row("一维直线", "2", CYAN, 1.0)
        r2 = _bar_row("二维平面", "≈ 1.41", YELL, 0.705)
        r3 = _bar_row("维度越高", "→ 1", GREEN, 0.5)
        rows = VGroup(r1, r2, r3).arrange(DOWN, buff=0.9)
        page1 = page_stack(head, sub, rows, buff=1.5)
        layout_page(page1)

        self.at_clip("S3-c01")
        self.play(type_in(head, run_time=1.0))                                     # 0.00 -> 1.00
        self.at_clip("S3-c02")
        self.play(type_in(sub, run_time=0.9))                                      # 1.83 -> 2.73
        self.wait(2.0)                                                             # -> 5.33
        self.at_clip("S3-c03")
        _grow_bars(self, [(r1[2], 2.9, "left",
                           [type_in(r1[0], run_time=0.5), Create(r1[1]),
                            type_in(r1[3], run_time=0.5)])], run_time=1.0)          # 5.33 -> 6.33
        self.wait(0.84)                                                            # -> 7.77
        self.at_clip("S3-c04")
        _grow_bars(self, [(r2[2], 2.9 * 0.705, "left",
                           [type_in(r2[0], run_time=0.5), Create(r2[1]),
                            type_in(r2[3], run_time=0.5)])], run_time=1.0)          # 7.77 -> 8.77
        self.wait(2.28)                                                            # -> 11.65
        self.at_clip("S3-c05")
        _grow_bars(self, [(r3[2], 2.9 * 0.5, "left",
                           [type_in(r3[0], run_time=0.5), Create(r3[1]),
                            type_in(r3[3], run_time=0.5)])], run_time=1.0)          # 11.65 -> 12.65
        self.wait(1.29)                                                            # -> 14.14

        # 页2：三个数据集实测（c06-c08）
        head2 = _head("换几个 k 交叉验证：三个数据集", 32)
        lblM = t("MNIST", 30, WHITE, "BOLD")
        lblC = t("CIFAR-10", 30, WHITE, "BOLD")
        lblI = t("ImageNet", 30, WHITE, "BOLD")
        slotM = dynamic_slot(3.4, 1.1)
        slotC = dynamic_slot(4.2, 1.1)
        slotI = dynamic_slot(3.8, 1.1)
        rowM = stable_row(lblM, slotM, buff=0.40)
        rowC = stable_row(lblC, slotC, buff=0.40)
        rowI = stable_row(lblI, slotI, buff=0.40)
        page2 = page_stack(head2, rowM, rowC, rowI, buff=1.4)
        layout_page(page2)

        self.at_clip("S3-c06")
        self.play(FadeOut(head), FadeOut(sub), FadeOut(rows),
                  type_in(head2, run_time=1.0), run_time=1.2)                       # 14.14 -> 15.34
        self.wait(1.82)                                                            # -> 17.76
        self.at_clip("S3-c07")
        nM = self.counter_value(0, 10, suffix=" 上下", size=52, color=CYAN, run_time=1.0,
                                anchor=slotM,
                                extra_anims=[type_in(lblM, run_time=0.6)])          # 17.76 -> 18.76
        self.wait(0.1)                                                            # -> 19.06
        nC = self.counter_value(0, 26, suffix="（13–26）", size=44, color=CYAN, run_time=1.0,
                                anchor=slotC,
                                extra_anims=[type_in(lblC, run_time=0.6)])          # 19.06 -> 20.06
        self.wait(2.71)                                                            # -> 23.37
        self.at_clip("S3-c08")
        nI = self.counter_value(0, 43, suffix=" 个数", size=54, color=YELL, run_time=1.2,
                                anchor=slotI,
                                extra_anims=[type_in(lblI, run_time=0.6)])          # 23.37 -> 24.57
        self.wait(2.23)                                                            # -> 27.00

        # 页3：低维好学（c09-c10）
        head3 = _head("低维的数据，为什么好学？", 36)
        card1 = _card("内在维度低，泛化更好学", 5.8, 2.0, GREEN, WHITE, 30, CARD_FILL, "BOLD")
        card2 = _card("像素多少，几乎没影响", 5.8, 2.0, CYAN, WHITE,
                      27, CARD_FILL, "BOLD")
        page3 = page_stack(head3, card1, card2, buff=1.4)
        layout_page(page3)

        self.at_clip("S3-c09")
        self.play(FadeOut(head2), FadeOut(rowM), FadeOut(nM), FadeOut(rowC), FadeOut(nC),
                  FadeOut(rowI), FadeOut(nI),
                  type_in(head3, run_time=1.0), run_time=1.2)                       # 27.00 -> 28.20
        self.wait(0.1)                                                            # -> 28.50
        self.play_scroll_unroll(card1, run_time=1.3)                               # 28.50 -> 29.80
        self.wait(1.51)                                                            # -> 31.91
        self.at_clip("S3-c10")
        self.play_scroll_unroll(card2, run_time=1.2)                               # 31.91 -> 33.11
        self.wait(1.43)                                                            # -> 34.74

        # 页4：悬念——纸面是拼起来的（c11）
        l1 = t("但别把话说满：", 52, WHITE, "BOLD")
        l2 = t("这张纸面不是一整张，是拼起来的", 56, YELL, "BOLD")
        page_auto(l1, l2)

        self.at_clip("S3-c11")
        self.play(FadeOut(head3), FadeOut(card1), FadeOut(card2),
                  type_in(l1, run_time=1.0), type_in(l2, run_time=1.0), run_time=1.2)  # 34.74 -> 35.94
        self.emphasize(l2, run_time=0.8)                                           # 35.94 -> 36.74 (3/5)
        _align_end(self, 0.6)                                                           # -> 39.336
        self.transition_out(l1, l2, f, run_time=0.6)                               # 39.336 -> 39.936
        self.pad_to_voice()


# ---------------- S4 网络内部：先升后降的驼峰 ----------------
class S4(_Base):
    def construct(self):
        self.bg()
        f = _footer(self)

        # 页1：拼起来的流形并集（c01-c04）
        head = _head("同一份数据 = 拼起来的流形并集", 34)
        p1 = Rectangle(width=1.9, height=1.5, color=CYAN, fill_color=CYAN, fill_opacity=0.22)
        p2 = Rectangle(width=1.9, height=2.5, color=YELL, fill_color=YELL, fill_opacity=0.22)
        p3 = Rectangle(width=1.9, height=1.5, color=CYAN, fill_color=CYAN, fill_opacity=0.22)
        pblk = VGroup(p1, p2, p3).arrange(RIGHT, buff=0.45)
        p1.align_to(p2, DOWN)
        p3.align_to(p2, DOWN)
        lp1 = t("~20 维", 24, CYAN, "BOLD").move_to(p1.get_center())
        lp2 = t("~40 维", 24, YELL, "BOLD").move_to(p2.get_center())
        lp3 = t("~20 维", 24, CYAN, "BOLD").move_to(p3.get_center())
        patches = VGroup(p1, p2, p3, lp1, lp2, lp3)
        card1 = _card("估计器换一个、k 换一个 → 数字会漂", 5.8, 1.6, MUTED, WHITE, 28, CARD_FILL, "BOLD")
        big43 = t("43 是量级，不是刻度", 44, YELL, "BOLD")
        fit(big43, 0.8)
        page1 = page_stack(head, patches, card1, big43, buff=0.75)
        layout_page(page1)

        self.at_clip("S4-c01")
        self.play(type_in(head, run_time=1.0), FadeIn(patches, shift=DOWN * 0.05),
                  run_time=1.2)                                                    # 0.00 -> 1.20
        self.wait(1.4)                                                             # -> 2.80
        self.breathe(patches, scale=1.03, run_time=1.2, loops=1)                   # 2.80 -> 4.00 (v2 1/3)
        self.wait(0.05)                                                            # -> 4.36
        self.at_clip("S4-c02")
        self.wait(0.8)                                                            # -> 5.76
        self.at_clip("S4-c03")
        self.play_scroll_unroll(card1, run_time=1.3)                               # 5.76 -> 7.06
        self.wait(2.08)                                                            # -> 9.74
        self.at_clip("S4-c04")
        self.play(type_in(big43, run_time=1.1))                                    # 9.74 -> 10.84
        self.wait(1.81)                                                            # -> 12.85

        # 页2：VGG-16 驼峰曲线（c05-c08）
        head2 = _head("网络内部：先升后降的驼峰", 36)
        ax = Axes(x_range=[0, 5, 1], y_range=[0, 80, 20], x_length=5.2, y_length=4.6,
                  axis_config={"color": MUTED, "stroke_width": 2.5,
                               "include_numbers": True, "font_size": 18},
                  tips=False)
        pts_xy = [(0.0, 29), (1.0, 71), (2.0, 60), (3.0, 40), (4.0, 18), (5.0, 5)]
        coords = [ax.coords_to_point(x, y) for x, y in pts_xy]
        curve = VMobject(color=CYAN, stroke_width=5)
        curve.set_points_smoothly(coords)
        dot_in = Dot(point=coords[0], radius=0.075, color=YELL)
        lab_in = t("输入 ≈ 29", 22, YELL, "BOLD")
        lab_in.next_to(dot_in, RIGHT, buff=0.15)
        dot_p1 = Dot(point=coords[1], radius=0.075, color=YELL)
        lab_p1 = t("第一层池化 71", 22, YELL, "BOLD")
        lab_p1.next_to(dot_p1, UP, buff=0.12)
        dot_out = Dot(point=coords[5], radius=0.075, color=RED)
        lab_out = t("输出 5 出头", 22, RED, "BOLD")
        lab_out.next_to(dot_out, LEFT, buff=0.14)
        chart = VGroup(ax, curve, lab_in, lab_p1, lab_out, dot_in, dot_p1, dot_out)
        note = t("VGG-16 逐层内在维度（Ansuini 2019）", 22, MUTED)
        page2 = page_stack(head2, chart, note, buff=1.0)
        layout_page(page2)

        self.at_clip("S4-c05")
        self.play(FadeOut(head), FadeOut(patches), FadeOut(card1), FadeOut(big43),
                  type_in(head2, run_time=1.0), run_time=1.0)                       # 12.85 -> 13.85
        self.wait(0.41)                                                            # -> 14.86
        self.at_clip("S4-c06")
        self.play(Create(ax), type_in(note, run_time=0.9), run_time=1.2)            # 14.86 -> 16.06
        self.wait(1.95)                                                            # -> 18.61
        self.at_clip("S4-c07")
        self.play(Create(curve), FadeIn(dot_in), type_in(lab_in, run_time=0.6),
                  run_time=1.4)                                                    # 18.61 -> 20.01
        self.wait(0.05)                                                            # -> 20.21
        tr = self.trace_dot(curve, run_time=1.6)                                   # 20.21 -> 21.81 (v2 2/3)
        self.wait(0.39)                                                            # -> 22.80
        self.at_clip("S4-c08")
        self.play(FadeIn(dot_p1), type_in(lab_p1, run_time=0.6),
                  FadeIn(dot_out), type_in(lab_out, run_time=0.6), run_time=1.2)   # 22.80 -> 24.00
        self.wait(2.22)                                                            # -> 26.42

        # 页3：信息论下界（c09-c10）
        head3 = _head("输出端的 5，不是随便落的", 34)
        formula = MathTex(r"\log_2 40 \approx 5.3", tex_to_color_map={r"5.3": YELL})
        formula.set_width(5.2)
        cardL = _card("40 类任务的下界\n正好卡在输出端", 5.8, 2.4, GREEN, WHITE, 28,
                      CARD_FILL, "BOLD")
        page3 = page_stack(head3, formula, cardL, buff=1.8)
        layout_page(page3)

        self.at_clip("S4-c09")
        self.play(FadeOut(head2), FadeOut(ax), FadeOut(curve), FadeOut(lab_in),
                  FadeOut(lab_p1), FadeOut(lab_out), FadeOut(dot_in), FadeOut(dot_p1),
                  FadeOut(dot_out), FadeOut(note), FadeOut(tr),
                  type_in(head3, run_time=1.0), FadeIn(formula), run_time=1.2)      # 26.42 -> 27.62
        self.wait(2.59)                                                            # -> 30.81
        self.at_clip("S4-c10")
        self.play_scroll_unroll(cardL, run_time=1.2)                               # 30.81 -> 32.01
        self.wait(1.03)                                                            # -> 33.24

        # 页4：低维不是天生的（c11-c13）
        head4 = _head("低维不是天生的", 36)
        cardA = _card("未训练的网络 → 看不到这条驼峰", 5.8, 1.6, MUTED, WHITE, 28, CARD_FILL, "BOLD")
        cardB = _card("标签随机打乱再训练 → 也看不到", 5.8, 1.6, MUTED, WHITE, 28, CARD_FILL, "BOLD")
        big1 = t("低维结构不是天生的，", 38, WHITE, "BOLD")
        big2 = t("是训练挣来的", 50, YELL, "BOLD")
        page4 = page_stack(head4, cardA, cardB, big1, big2, buff=0.68)
        layout_page(page4)

        self.at_clip("S4-c11")
        self.play(FadeOut(head3), FadeOut(formula), FadeOut(cardL),
                  type_in(head4, run_time=1.0), run_time=1.0)                       # 33.24 -> 34.24
        self.wait(0.05)                                                            # -> 34.44
        self.play_scroll_unroll(cardA, run_time=1.2)                               # 34.44 -> 35.64
        self.wait(1.6)                                                            # -> 37.84
        self.at_clip("S4-c12")
        self.play_scroll_unroll(cardB, run_time=1.2)                               # 37.84 -> 39.04
        self.wait(0.83)                                                            # -> 40.47
        self.at_clip("S4-c13")
        self.play(type_in(big1, run_time=1.0), type_in(big2, run_time=1.0),
                  run_time=1.2)                                                    # 40.47 -> 41.67
        self.emphasize(big2, run_time=0.8)                                         # 41.67 -> 42.47 (4/5)
        _align_end(self, 0.6)                                                           # -> 43.289
        self.transition_out(head4, cardA, cardB, big1, big2, f, run_time=0.6)      # 43.289 -> 43.889
        self.pad_to_voice()


# ---------------- S5 落到大模型：LoRA 只改 0.026% ----------------
class S5(_Base):
    def construct(self):
        self.bg()
        f = _footer(self)

        # 页1：文本内在维度 8 / 9 / 10.5（c01-c03）
        head = _head("几千维隐藏层，只用到几个自由度", 34)
        sub = t("文本真正用到的自由度：8 到 10 个", 28, WHITE, "BOLD")
        r1 = _bar_row("科学文本", "8 维", CYAN, 8 / 10.5)
        r2 = _bar_row("百科文本", "9 维", GREEN, 9 / 10.5)
        r3 = _bar_row("创作文本", "10.5 维", YELL, 1.0)
        rows = VGroup(r1, r2, r3).arrange(DOWN, buff=0.9)
        page1 = page_stack(head, sub, rows, buff=1.5)
        layout_page(page1)

        self.at_clip("S5-c01")
        self.play(type_in(head, run_time=1.0))                                     # 0.00 -> 1.00
        self.at_clip("S5-c02")
        self.play(type_in(sub, run_time=0.9))                                      # 1.35 -> 2.25
        self.wait(0.1)                                                            # -> 2.55
        _grow_bars(self, [
            (r1[2], 2.9 * 8 / 10.5, "left",
             [type_in(r1[0], run_time=0.5), Create(r1[1]), type_in(r1[3], run_time=0.5)]),
            (r2[2], 2.9 * 9 / 10.5, "left",
             [type_in(r2[0], run_time=0.5), Create(r2[1]), type_in(r2[3], run_time=0.5)]),
            (r3[2], 2.9, "left",
             [type_in(r3[0], run_time=0.5), Create(r3[1]), type_in(r3[3], run_time=0.5)]),
        ], run_time=1.4)                                                           # 2.55 -> 3.95
        self.wait(2.95)                                                            # -> 7.50
        self.at_clip("S5-c03")
        self.breathe(rows, scale=1.03, run_time=1.5, loops=1)                      # 7.50 -> 9.00 (v2 3/3)
        self.wait(1.27)                                                            # -> 10.47

        # 页2：200 个随机投影 → 九成效果（c04-c05）
        head2 = _head("参数这一侧：只动极小一部分", 34)
        lblA = t("只优化随机投影参数", 28, WHITE, "BOLD")
        slotA = dynamic_slot(2.6, 1.1)
        rowA = stable_row(lblA, slotA, buff=0.40)
        lblB = t("拿到全参微调的效果", 28, WHITE, "BOLD")
        slotB = dynamic_slot(2.2, 1.1)
        rowB = stable_row(lblB, slotB, buff=0.40)
        cardD = _card("实验对象：RoBERTa · MRPC 释义任务", 5.6, 1.4, CYAN, WHITE, 26, CARD_FILL, "BOLD")
        page2 = page_stack(head2, rowA, rowB, cardD, buff=1.2)
        layout_page(page2)

        self.at_clip("S5-c04")
        self.play(FadeOut(head), FadeOut(sub), FadeOut(rows),
                  type_in(head2, run_time=1.0), run_time=1.2)                       # 10.47 -> 11.67
        nA = self.counter_value(0, 200, suffix=" 个", size=52, color=CYAN, run_time=1.2,
                                anchor=slotA,
                                extra_anims=[type_in(lblA, run_time=0.6)])          # 11.67 -> 12.87
        self.wait(2.1)                                                            # -> 15.57
        self.at_clip("S5-c05")
        nB = self.counter_value(0, 90, suffix="%", size=56, color=YELL, run_time=1.2,
                                anchor=slotB,
                                extra_anims=[type_in(lblB, run_time=0.6)])          # 15.57 -> 16.77
        self.wait(0.1)                                                            # -> 17.07
        self.play_scroll_unroll(cardD, run_time=1.2)                               # 17.07 -> 18.27
        self.wait(0.32)                                                            # -> 18.79

        # 页3：LoRA 只改 0.026%（c06-c07）
        head3 = _head("LoRA：把这件事工程化", 36)
        img = _img("s5-thread-round.png", 5.2)
        card3 = _card("更新矩阵\n只保留几十的秩", 5.6, 1.4, CYAN, WHITE, 30, CARD_FILL, "BOLD")
        lbl3 = t("70B 模型只动", 28, WHITE, "BOLD")
        slot3 = dynamic_slot(2.8, 1.2)
        row3 = stable_row(lbl3, slot3, buff=0.40)
        page3 = page_stack(head3, img, card3, row3, buff=0.6)
        layout_page(page3)

        self.at_clip("S5-c06")
        self.play(FadeOut(head2), FadeOut(rowA), FadeOut(nA), FadeOut(rowB), FadeOut(nB),
                  FadeOut(cardD), type_in(head3, run_time=1.0), FadeIn(img, shift=DOWN * 0.05),
                  run_time=1.2)                                                    # 18.79 -> 19.99
        self.wait(0.05)                                                            # -> 20.19
        self.play_scroll_unroll(card3, run_time=1.2)                               # 20.19 -> 21.39
        self.wait(1.22)                                                            # -> 23.21
        self.at_clip("S5-c07")
        n3 = self.counter_value(0, 0.026, decimals=3, suffix="%", size=56, color=YELL,
                                run_time=1.3, anchor=slot3,
                                extra_anims=[type_in(lbl3, run_time=0.6)])          # 23.21 -> 24.51
        self.wait(2.76)                                                            # -> 27.47

        # 页4：扩散/GAN 也是在纸面上采样（c08-c09）
        l1 = t("扩散和 GAN，不是在 15 万维里瞎蒙", 34, WHITE, "BOLD")
        l2 = t("是从纸面上往下拿样本", 46, YELL, "BOLD")
        page_auto(l1, l2)

        self.at_clip("S5-c08")
        self.play(FadeOut(head3), FadeOut(img), FadeOut(card3), FadeOut(row3), FadeOut(n3),
                  type_in(l1, run_time=1.0), run_time=1.1)                          # 27.47 -> 28.57
        self.wait(2.14)                                                            # -> 31.31
        self.at_clip("S5-c09")
        self.play(type_in(l2, run_time=1.1))                                       # 31.31 -> 32.41
        _align_end(self, 0.6)                                                           # -> 33.096
        self.transition_out(l1, l2, f, run_time=0.6)                               # 33.096 -> 33.696
        self.pad_to_voice()


# ---------------- S6 收尾：从影子倒推纸面 + 互动 + 尾卡 ----------------
class S6(_Base):
    def construct(self):
        self.bg()
        f = _footer(self)

        # 页1：回到洞穴（c01-c04）
        img = _img("s1-cave-round.png", 4.6)
        line1 = t("模型见到的每张图都是影子", 34, WHITE, "BOLD")
        line2 = t("影子背后有真身：一张低维纸面", 34, YELL, "BOLD")
        line3 = t("从影子倒推纸面的形状", 36, CYAN, "BOLD")
        page1 = page_stack(img, line1, line2, line3, buff=0.9)
        layout_page(page1)

        self.at_clip("S6-c01")
        self.play(FadeIn(img, shift=DOWN * 0.05), run_time=0.9)                    # 0.00 -> 0.90
        self.at_clip("S6-c02")
        self.play(type_in(line1, run_time=1.0))                                    # 1.19 -> 2.19
        self.wait(2.71)                                                            # -> 5.50
        self.at_clip("S6-c03")
        self.play(type_in(line2, run_time=1.0))                                    # 5.50 -> 6.50
        self.wait(1.54)                                                            # -> 8.64
        self.at_clip("S6-c04")
        self.play(type_in(line3, run_time=1.0))                                    # 8.64 -> 9.64
        self.wait(2.79)                                                            # -> 12.63

        # 页2：金句（c05-c06）
        q1 = t("AI 不是不怕维度诅咒", 42, WHITE, "BOLD")
        q2 = t("是它根本没住在荒野里", 50, YELL, "BOLD")
        page_auto(q1, q2)

        self.at_clip("S6-c05")
        self.play(FadeOut(img), FadeOut(line1), FadeOut(line2), FadeOut(line3),
                  type_in(q1, run_time=1.1), run_time=1.2)                         # 12.63 -> 13.83
        self.wait(1.95)                                                            # -> 16.38
        self.at_clip("S6-c06")
        self.play(type_in(q2, run_time=1.1))                                       # 16.38 -> 17.48
        self.emphasize(q2, run_time=0.8)                                           # 17.48 -> 18.28 (5/5)
        self.wait(0.05)                                                            # -> 18.39

        # 页3：互动提问（c07-c08）
        qi = t("你觉得这是 AI 钻了空子，\n还是这个世界本来就长这样？", 32, WHITE, "BOLD")
        cta = t("评论区聊聊", 44, YELL, "BOLD")
        page_auto(qi, cta)

        self.at_clip("S6-c07")
        self.play(FadeOut(q1), FadeOut(q2), type_in(qi, run_time=1.2), run_time=1.3)  # 18.39 -> 19.69
        self.wait(2.69)                                                            # -> 22.98
        self.at_clip("S6-c08")
        self.play(type_in(cta, run_time=0.9))                                      # 22.98 -> 23.88
        self.wait(0.24)                                                            # -> 24.32

        # 页4：预告 + 品牌尾卡（c09-c11）
        pre = t("下一篇：把 log 拆开", 30, WHITE, "BOLD")
        title = t("《流形假设：15 万像素的图片，AI 凭什么只用 43 个数就认得？》", 24, WHITE, "BOLD")
        title.set_width(6.9)
        logo = ImageMobject(str(AVATAR))
        logo.scale_to_fit_width(2.4)
        follow = t("关注「数解AI」", 36, YELL, "BOLD")
        guide = t("查看公众号文章", 30, GREEN, "BOLD")
        page4 = page_stack(pre, title, logo, follow, guide, buff=0.75)
        layout_page(page4)

        self.at_clip("S6-c09")
        self.play(FadeOut(qi), FadeOut(cta), type_in(pre, run_time=1.0),
                  type_in(title, run_time=1.0), run_time=1.2)                       # 24.32 -> 25.52
        self.wait(3.19)                                                            # -> 29.31
        self.at_clip("S6-c10")
        self.play(FadeIn(logo, shift=DOWN * 0.05), type_in(follow, run_time=0.9),
                  run_time=1.0)                                                    # 29.31 -> 30.31
        self.wait(0.86)                                                            # -> 31.77
        self.at_clip("S6-c11")
        self.play(type_in(guide, run_time=0.7), run_time=0.7)                      # 31.77 -> 32.47
        self.wait(2.565)                                                           # -> 35.235
        self.pad_to_voice()
