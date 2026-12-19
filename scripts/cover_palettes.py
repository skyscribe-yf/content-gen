#!/usr/bin/env python3
"""封面底图配色库 + 轮换选择器（2026-11-29 作者反馈后新增/重构）。

背景：docs/image-generation.md 曾把封面底图配色写死成同一套「暖灰 #F8F6F1 +
去饱和青 + 哑光金、低饱和」，导致近月封面集体「灰灰的一个样」（饱和度 0.08–0.19、
主色相清一色暖橙）。作者 2026-11-29 要求：**暖色系、变化大一点、不要同一套模板
来回生成**。

本脚本是封面底图 prompt 配色的唯一源头，做两件事保证「每篇不一样」：
  1. 配色轮换：默认只在暖色池里选，避开最近 N 篇用过的（相邻篇目不撞色）；
  2. 构图轮换：每篇换一种取景/动势 framing，避免「同一个模板换个色」。
两条都守住硬指标：浅色中性底 + 暖色强调 + 清晰对比 + 严肃明快 + 单主体。

用法:
  # 选一套（暖色池轮换，避开最近 2 篇；带主体就连成完整 prompt）
  python3 scripts/cover_palettes.py pick <slug> --subject "<主体英文描述>"

  # 临时指定冷色或某套暖色
  python3 scripts/cover_palettes.py pick <slug> --force mist-blue --subject "..."

  # 只看选中的配色/构图子句（不拼主体）
  python3 scripts/cover_palettes.py pick <slug>

  # 列出所有 palette 与构图变体
  python3 scripts/cover_palettes.py list
"""
import argparse
import json
import random
from pathlib import Path

HERE = Path(__file__).resolve().parent
STATE = HERE / ".cover_palette_state.json"

# 默认暖色池（作者 2026-11-29 定调：暖色系、色相拉开、饱和度抬高脱离「灰」）。
# 每套色相各异，统一「浅色中性底 + 暖色强调 + 清晰对比 + 严肃」。
# bg_hex/accent_hex 仅作记录与审计；真正生效的是 clause（写进 prompt 的颜色子句）。
WARM = {
    "terracotta": {
        "zh": "陶土砖红", "bg_hex": "#F3E7DB", "accent_hex": "#C0553A",
        "clause": "a warm palette of pale sand and cream with a rich brick-terracotta accent, clearly warm and saturated but still sober",
    },
    "coral": {
        "zh": "珊瑚蜜桃", "bg_hex": "#F7EADF", "accent_hex": "#DE7E58",
        "clause": "a warm palette of pale peach with a rich coral accent, clearly warm and saturated but still sober",
    },
    "rose": {
        "zh": "玫瑰粉", "bg_hex": "#F4E7E6", "accent_hex": "#C4687E",
        "clause": "a warm palette of pale blush with a rich dusty-rose accent, clearly warm and saturated but still sober",
    },
    "plum": {
        "zh": "暖梅", "bg_hex": "#F0E8EA", "accent_hex": "#9C5170",
        "clause": "a warm palette of pale mauve-gray with a rich warm-plum accent, clearly warm and saturated but still sober",
    },
    "rust": {
        "zh": "铜锈棕", "bg_hex": "#F4E9DC", "accent_hex": "#B0521F",
        "clause": "a warm palette of pale ochre-cream with a rich rust-copper accent, clearly warm and saturated but still sober",
    },
}

# 冷色备选：仅 --force 显式指定时用（个别偏冷静/技术主题可点用），不进默认轮换池。
COOL = {
    "mist-blue": {
        "zh": "雾蓝", "bg_hex": "#E7EDF2", "accent_hex": "#4A6B8A",
        "clause": "a cool palette of mist blue and pale slate with a desaturated steel-blue accent, low saturation",
    },
    "teal-slate": {
        "zh": "青灰", "bg_hex": "#E5EDEB", "accent_hex": "#2E7D72",
        "clause": "a cool palette of pale teal-gray with a deep desaturated teal accent, low saturation",
    },
    "graphite": {
        "zh": "石墨蓝", "bg_hex": "#E8EAED", "accent_hex": "#3C4A6B",
        "clause": "a cool palette of pale cool gray with a deep graphite-indigo accent, low saturation",
    },
}

PALETTES = {**WARM, **COOL}

# 构图/动势变体（轮换，避免「同一个模板换色」）。每条替换 COMPOSE 的位置。
COMPOSE_VARIANTS = [
    "single focal subject centered with a strong diagonal flow from lower-left to upper-right",
    "subject occupying the right two-thirds with a dynamic tilt, open breathing space on the upper-left",
    "close-up of the subject filling most of the frame, shallow depth of field, layered foreground particles",
    "subject mirrored across a strong horizontal split, deep layered depth from foreground to background",
    "subject seen from a low rising angle with converging rays or streams drawing the eye upward",
    "subject framed off-center with sweeping curved motion lines wrapping around it",
]

# 视觉风格轮换池（2026-12-06 作者反馈后重构，16 种模板随机轮换）：
# 作者原话：「至少颜色风格，可用十几种模板，每次随机轮换一个，并且和上一个强制不同即可。
# 保持文章之间的配图有所变化，不呆板，同时又能保持鲜艳的对比度。」
#
# 每条 style 都自带三件事，缺一不可：
#   1) 渲染语言（摄影/3D/平面/拼贴/印刷/线稿…每篇质感不同）
#   2) 对比策略（互补色/明暗/材质分离），这是「清晰可辨」的来源
#   3) 高饱和 + 明确撞色，杜绝低饱和糊成一坨
# 不再默认做后处理染色——颜色由 prompt 决定，脚本只负责裁切与叠字。
STYLE_VARIANTS = [
    # 0 等距 3D：清亮几何、锐利投影
    "clean isometric 3D render, crisp geometry, sharp contact shadows, "
    "vivid saturated colors, warm subject against cool background, studio lighting, high legibility",
    # 1 高调产品摄影：大光比、材质质感
    "high-key product photography, single hard key light with soft fill, "
    "crisp specular highlights and deep clean shadows, strong tonal separation, saturated subject on cool neutral backdrop",
    # 2 扁平矢量插画：色块干脆、轮廓清楚
    "flat vector editorial illustration, bold solid color blocks, crisp uniform outlines, "
    "limited but vivid palette with one strong complementary accent, no gradients, extremely clear silhouettes",
    # 3 分层剪纸拼贴：层次分明、硬投影
    "layered paper-cut collage, distinct stacked planes with hard drop shadows, matte paper texture, "
    "saturated flat color per layer, depth by layer offset, very crisp edges",
    # 4 双色丝网印刷：强对比、颗粒感
    "two-color silkscreen poster print, bold ink shapes, slight misregistration and paper grain, "
    "violent contrast between the two ink colors, confident graphic composition, no photographic realism",
    # 5 微距棚拍特写：浅景深、主体锐利
    "macro studio photograph, shallow depth of field with tack-sharp subject, dramatic side lighting, "
    "rich saturated color in the subject against muted background, fine surface detail",
    # 6 蓝图技术制图：线稿 + 单色块
    "technical blueprint illustration hybrid, precise fine linework over flat color fields, "
    "one dominant saturated hue plus a contrasting highlight color, engineering-drawing clarity",
    # 7 半透明玻璃材质：通透、内部发光
    "translucent material study, glass and frosted polymer forms, bright backlighting creating internal glow, "
    "saturated color trapped inside clear edges, bright airy background",
    # 8 霓虹描边亮底：强反差、光晕（2026-12-19 改：原暗底版本导致封面集体发黑）
    "glowing neon-outline illustration on a bright clean color-block background, luminous rim light tracing every silhouette, "
    "electric saturated accents against pale bright negative space, high drama, crisp edges",
    # 9 波普艺术拼贴：撞色、网点
    "pop-art halftone collage, bold primary colors with dot-screen texture, thick black outlines, "
    "aggressive complementary clashes, off-register color fills, punchy and graphic",
    # 10 等轴测剖面图：内部结构外露
    "cutaway isometric diagram render, internal structure exposed in tidy layers, "
    "bright saturated color coding per layer, clean edges, soft ambient shadows, infographic clarity",
    # 11 手绘马克笔草图：笔触感、强对比
    "hand-drawn marker sketch, confident thick strokes with visible ink bleed, "
    "highlighter-bright accent colors over grayscale linework, energetic and legible",
    # 12 长曝光光绘：流动光轨（2026-12-19 改：去掉 deep shadow，改亮底）
    "long-exposure light-painting, sweeping luminous trails wrapping the subject, "
    "vivid saturated light streaks against a bright clean gradient background, sharp subject, motion energy",
    # 13 金属与陶瓷材质对比：冷暖对撞
    "material-contrast still life, polished metal against matte ceramic, "
    "warm saturated subject lit against a cool gradient ground, hard-edged reflections, product clarity",
    # 14 像素/低分辨率复古：色块大、边界硬
    "chunky pixel-art render, large hard-edged color blocks, limited vivid palette, "
    "no anti-aliasing, bold silhouette readable at thumbnail size, retro game aesthetic",
    # 15 折纸几何：干净面、锐利折线
    "origami geometry, folded planar facets with crisp crease lines, "
    "saturated two-tone paper with a sharp complementary accent, clean studio shadow, very graphic",
]

# 色彩行为（与风格正交轮换）：保证每篇至少有明确撞色，不留低饱和灰蒙。
COLOR_STRATEGIES = [
    "vivid complementary contrast: bright teal ground against a warm amber subject",
    "warm-dominant scene with one cool accent isolating the focal element",
    "cool-dominant scene with one saturated warm highlight on the subject",
    "high-chroma split: bright neutral background, fully saturated subject",
    "duotone scheme plus one unexpected accent color for emphasis",
    "high-key saturated violet-blue ground with electric warm accents outlining the subject",
    "pale bright ground with one deep saturated shape anchoring the composition",
]

# 全局亮度正向约束（2026-12-19 作者反馈「最近封面黑暗无力」后新增）：
# 原 prompt 只有暗底/深阴影风格与 no-bright 负面词，模型系统性生成低照度底图；
# 这条正向句写入每个 prompt，替代靠 make_cover 压暗的做法。
LIGHTING = ("bright high-key lighting, clean luminous vivid colors, strong tonal contrast, "
            "well-lit subject and background, eye-catching poster clarity")

# 主题风格子句（旧口径保留，仅 grade 回退或手写 prompt 时使用）。
STYLE = ("sober professional editorial illustration, bright but serious, clear contrast, "
         "soft even daylight, clean composition, light neutral background")
# 负面约束（所有封面通用；写在最后）。
NEGATIVES = ("no rainbow, no candy colors, no flowers, no festive decorations, "
             "no fantasy landscape, no crowds, no text, no letters, no numbers, "
             "no dark gloomy atmosphere, no underexposed near-black background, no murky shadows, "
             "no blown-out pure-white clipping, no small isolated bright spots")
# 21:9 横幅裁切安全约束：上游多走 grok 输出方形，make_cover.py 会中心裁成宽幅，
# 上下各切掉约 27%，主体与关键元素必须留在中间横带内，否则被静裁。
BANNER = ("composed for a wide 21:9 banner, keep every key element inside the central horizontal band, "
          "nothing important near the very top or bottom edges")

# 后处理统一染色（groks 对 prompt 颜色指令不稳定，实测能把「暖梅」画成青色），
# 用 grade_image() 把底图**色相强拉**到 palette 目标暖色相 + **提升饱和**（脱离「灰」），
# 保留明度结构（构图/细节不动）。hue=目标色相（度）；其余为全局强度，可逐篇覆盖。
GRADE = {
    "terracotta": {"hue": 20},
    "coral":      {"hue": 16},
    "rose":       {"hue": 345},
    "plum":       {"hue": 325},
    "rust":       {"hue": 28},
    "mist-blue":  {"hue": 210},
    "teal-slate": {"hue": 185},
    "graphite":   {"hue": 225},
}
GRADE_HUE_PULL = 0.85   # 色相拉向目标的比例（高=可靠落到 palette 色，近似单色暖调）
GRADE_SAT_GAIN = 1.4    # 饱和增益（把「灰」的 0.08 抬起来）
GRADE_SAT_FLOOR = 0.14  # 饱和下限（灰区也给一点颜色）
GRADE_SAT_CAP = 0.48    # 饱和上限（防霓虹/糖果）

# 本色增强（2026-12-06 作者反馈「色泽不鲜明、很难看」后新增）：
# 实测底图色相范围极窄（25–33°）、饱和仅 0.19，一刀切拉色相只会糊成单色盘，
# 而按明暗插值补色又会把中间调滑成橄榄绿（当日实踩）。正解是不动色相，
# 只做「提饱和 + 拉对比 + 轻微色相微调」，让原图本身的材质层次自己显出来。
NATURAL_SAT_GAIN = 1.55   # 饱和增益（0.19 → ~0.30，脱离灰蒙）
NATURAL_CONTRAST = 1.18   # 明度对比增益
NATURAL_HUE_NUDGE = 0.25  # 朝 palette 色相轻微靠拢的比例（0 = 完全不动）


def grade_natural(im, key: str, sat_gain: float = NATURAL_SAT_GAIN,
                  contrast: float = NATURAL_CONTRAST,
                  hue_nudge: float = NATURAL_HUE_NUDGE):
    """保留底图本色，只提饱和、拉对比、轻微对齐 palette 色相。

    与旧的 grade_image（hue_pull=0.85 单色强拉）相比，不会把整张图压成一个色相；
    与试验失败的 grade_duotone 相比，不做跨色相插值，不会产生中间脏色。
    """
    g = GRADE.get(key)
    if not g:
        return im
    try:
        import numpy as np
        from matplotlib.colors import rgb_to_hsv, hsv_to_rgb
    except ImportError:
        print("  ⚠️ 缺 numpy/matplotlib，跳过染色")
        return im

    a = np.asarray(im.convert("RGB")).astype(float) / 255.0
    hsv = rgb_to_hsv(a)
    h, s, v = hsv[..., 0], hsv[..., 1], hsv[..., 2]

    # 色相只轻微靠拢目标（保住原有的冷暖过渡与材质感）
    target = (g["hue"] % 360) / 360.0
    dh = ((target - h + 0.5) % 1.0) - 0.5
    h2 = (h + dh * hue_nudge) % 1.0

    # 饱和：提增益，但暗部压一档，避免阴影也跟着发艳
    t = np.clip(v, 0.0, 1.0)
    s2 = np.clip(s * sat_gain, 0.0, 0.62) * (0.78 + 0.32 * t)

    # 明度：以 0.46 为轴拉对比，略压暗整体让白字更跳
    v2 = np.clip((v - 0.46) * contrast + 0.46, 0.0, 1.0) * 0.96

    out = hsv_to_rgb(np.clip(np.stack([h2, s2, v2], -1), 0, 1))
    from PIL import Image
    return Image.fromarray((np.clip(out, 0, 1) * 255).astype("uint8"))


def _load_state() -> dict:
    if STATE.exists():
        try:
            return json.loads(STATE.read_text(encoding="utf-8"))
        except Exception:
            pass
    return {"palette_history": [], "compose_history": []}


def pick(slug: str, force: str | None = None, avoid: int = 2):
    """轮换选 (style_idx, color_idx, compose_idx)。

    2026-12-06 起主轮换维度是**视觉风格**（渲染语言），不再轮换固定色板：
    风格决定画面质感与对比策略，色彩策略再叠一层，两者都避开最近 avoid 篇。
    force 仍可指定旧 palette key（兼容老调用），此时走旧口径。
    """
    st = _load_state()
    sh = st.get("style_history", [])
    coh = st.get("color_history", [])
    ch = st.get("compose_history", [])

    if force:
        # 兼容旧接口：force 走 palette，style 取默认第一条
        if force not in PALETTES:
            raise SystemExit(f"❌ 未知 palette: {force}（暖色 {list(WARM)} / 冷色 {list(COOL)}）")
        sidx = 0
        pkey = force
    else:
        sidx = _rotate(len(STYLE_VARIANTS), sh, avoid)
        pkey = ""

    cidx = _rotate(len(COMPOSE_VARIANTS), ch, avoid)
    colidx = _rotate(len(COLOR_STRATEGIES), coh, avoid)

    st["style_history"] = (sh + [sidx])[-12:]
    st["color_history"] = (coh + [colidx])[-12:]
    st["compose_history"] = (ch + [cidx])[-12:]
    st["last_slug"] = slug
    STATE.write_text(json.dumps(st, ensure_ascii=False, indent=2), encoding="utf-8")
    return sidx, colidx, cidx


def _rotate(n: int, history: list, avoid: int) -> int:
    """在 n 个变体里挑一个，强制避开最近 avoid 个（作者口径：和上一个必须不同）。

    avoid 默认 2，即新选的既不能等于上上篇、也不能等于上一篇。池子小于等于 avoid
    时退化为「至少和上一篇不同」。
    """
    recent = history[-avoid:] if avoid > 0 else []
    eligible = [i for i in range(n) if i not in recent]
    if not eligible:
        # 池子被占满（n <= avoid）：至少保证不等同于上一篇
        last = history[-1] if history else None
        eligible = [i for i in range(n) if i != last] or list(range(n))
    return random.choice(eligible)


def build_prompt(subject: str, sidx: int, colidx: int, cidx: int) -> str:
    """拼完整 prompt：主体 + 视觉风格 + 色彩策略 + 构图 + 横幅约束 + 负面词。

    2026-12-06 起不再拼固定色板子句——颜色由「风格 + 色彩策略」共同决定，
    每篇至少换一种渲染语言，避免整月封面一个模子。
    """
    parts = [
        subject.rstrip(" ,，"),
        STYLE_VARIANTS[sidx],
        COLOR_STRATEGIES[colidx],
        LIGHTING,
        COMPOSE_VARIANTS[cidx],
        BANNER,
        NEGATIVES,
    ]
    return ", ".join(parts)


def main():
    ap = argparse.ArgumentParser(description="封面配色库 + 轮换选择器（暖色默认）")
    ap.add_argument("cmd", choices=["pick", "list"])
    ap.add_argument("slug", nargs="?", default="", help="文章 slug（记录轮换历史用）")
    ap.add_argument("--force", default="", help="指定 palette key（含冷色；跳过暖色轮换）")
    ap.add_argument("--subject", default="", help="主体英文描述；给了就连成完整 prompt")
    ap.add_argument("--avoid", type=int, default=2, help="避开最近几篇用过的（默认 2）")
    a = ap.parse_args()

    if a.cmd == "list":
        print("暖色池（旧口径，仅 --force 兼容）:")
        for k, p in WARM.items():
            print(f"  {k:<12} {p['zh']:<6} bg {p['bg_hex']}  accent {p['accent_hex']}")
        print("\n视觉风格变体（主轮换）:")
        for i, s in enumerate(STYLE_VARIANTS):
            print(f"  [{i}] {s[:88]}...")
        print("\n色彩策略（与风格正交轮换）:")
        for i, c in enumerate(COLOR_STRATEGIES):
            print(f"  [{i}] {c}")
        print("\n构图变体（轮换）:")
        for i, c in enumerate(COMPOSE_VARIANTS):
            print(f"  [{i}] {c}")
        return

    sidx, colidx, cidx = pick(a.slug or "adhoc", force=a.force or None, avoid=a.avoid)
    print(f" style:   [{sidx}]")
    print(f" color:   [{colidx}] {COLOR_STRATEGIES[colidx]}")
    print(f" compose: [{cidx}] {COMPOSE_VARIANTS[cidx]}")
    if a.subject:
        print("\n=== 完整 prompt（整段喂给 yairouter_img.py --prompt）===")
        print(build_prompt(a.subject, sidx, colidx, cidx))


if __name__ == "__main__":
    main()
