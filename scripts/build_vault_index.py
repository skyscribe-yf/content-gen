#!/usr/bin/env python3
"""生成 Obsidian 里的公众号文章索引树（vault 内）。

数据源（只读）：
  schedule/published.json     文章主源（标题/系列/发布日期/微信 URL/知乎 URL/type）
  content/<slug>/weixin.md    正文 frontmatter 的 digest / keywords；正文里的微信互链

产物（写到 vault 下的 AI-Chats/concepts/公众号文章索引/，每次全量重写本脚本生成的文件）：
  公众号文章索引.md            根 MOC：题材 × 系列 × 时间线 / 关键词入口 + AI 检索说明
  文章时间线.md                133 篇按发布日倒序，一行一篇
  关键词地图.md                出现 ≥2 次的关键词 → 文章
  题材/<题材>.md               9 个题材：系列清单 + 全量文章（带摘要）
  系列/<系列>/<系列>.md        系列索引：定位 + 文章（摘要 + 关联映射）
  系列/<系列>/<slug>.md        单篇笔记：摘要、原文链接、系列前后、原文互链、共享关键词

去重：published.json 里 2026-07-30-RLHF / 2026-07-30-rlhf 是同一篇（同 URL），按 (title, url) 去重。

wikilink 一律 basename 形式（vault 约定，禁目录前缀），文件名用 slug 保证全库唯一。

用法:
  python3 scripts/build_vault_index.py                 # 写默认 vault
  python3 scripts/build_vault_index.py --dry-run       # 只统计不落盘
  python3 scripts/build_vault_index.py --vault ~/vaults/papers
  python3 scripts/build_vault_index.py --parent AI-Chats/concepts   # 换上一级目录
"""
from __future__ import annotations

import argparse
import json
import math
import re
from collections import Counter, defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OUT_NAME = "公众号文章索引"
DEFAULT_PARENT = "AI-Chats/concepts"  # vault 内相对上一级（跟着概念笔记放，免切换）
MANIFEST = "_generated.json"

# 系列 → 题材（17 个系列 + 无系列归入独立篇）
SERIES_TOPIC = {
    "数学直觉": "数学与概率基础",
    "AI中的数学": "数学与概率基础",
    "大模型原理": "模型原理与架构",
    "深度学习基础": "模型原理与架构",
    "DeepSeek 技术解密": "国产大模型技术解密",
    "开源大模型技术揭秘": "国产大模型技术解密",
    "强化学习原理": "强化学习与后训练",
    "强化学习原理（番外）": "强化学习与后训练",
    "训练回路": "强化学习与后训练",
    "Latent 思维链": "推理与思维链",
    "视觉生成": "生成模型与视觉",
    "AI Agent 工程": "Agent与上下文工程",
    "上下文压缩与记忆": "Agent与上下文工程",
    "Agent前线": "Agent与上下文工程",
    "软件工程": "AI与软件工程",
    "行业观察": "AI与软件工程",
    "调剂品": "随笔与评论",
    "独立篇": "随笔与评论",
}

TOPIC_ORDER = [
    "数学与概率基础",
    "模型原理与架构",
    "国产大模型技术解密",
    "强化学习与后训练",
    "推理与思维链",
    "生成模型与视觉",
    "Agent与上下文工程",
    "AI与软件工程",
    "随笔与评论",
]

TOPIC_BLURB = {
    "数学与概率基础": "AI 里反复出现的数学工具：秩、KL、熵、高斯、流形、幂律，以及高维几何、SVD/LoRA、自动微分。",
    "模型原理与架构": "一个 token 走完 Transformer：分词→嵌入→位置→注意力→FFN→预训练→后训练，外加训练四件套（损失/梯度/反传/优化器）。",
    "国产大模型技术解密": "国产开源模型的架构与训练效率核实：DeepSeek-V4 的 MoE/MLA/CSA/FP8/并行，GLM/Qwen/MiniMax 的注意力与 KV 优化。",
    "强化学习与后训练": "从 MDP 到 PPO/GRPO 的数学主线，以及 RLHF/SFT/奖励劫持/AlphaGo。",
    "推理与思维链": "隐空间推理、循环深度、隐藏思维链的计费与可监控性。",
    "生成模型与视觉": "生图生视频：成本、文字渲染、GAN 回归、扩散步数、手指评测。",
    "Agent与上下文工程": "agent 记忆、多智能体、context rot、harness 工具面、上下文压缩的边界与账单。",
    "AI与软件工程": "AI Native SDLC、意图形式化、语言与工程实践之争。",
    "随笔与评论": "不成系列的单篇与轻量随笔。",
}

SERIES_BLURB = {
    "深度学习基础": "训练四件套入门：损失函数、梯度下降、反向传播、优化器，配 softmax 与残差连接。",
    "DeepSeek 技术解密": "DeepSeek-V4 逐层拆解：MoE 路由、MLA/CSA、KV 缓存分级、Muon、mHC、FP8/FP4、五维并行与 DeepEP。",
    "大模型原理": "Transformer 主干全景：BPE→词嵌入→位置编码→注意力→FFN→预训练→SFT/RLHF/PPO/GRPO→推理加速。",
    "强化学习原理": "从 MDP 到 PPO/GRPO 的数学主线：贝尔曼、Q-learning、策略梯度、信任域、GAE、奖励劫持。",
    "强化学习原理（番外）": "主线之外的单篇：AlphaGo 十年回顾。",
    "训练回路": "训练回路起点：RLHF 怎么让模型在多个回答里挑更好的那个。",
    "数学直觉": "一篇一个直觉的数学工具库：矩阵秩、KL 散度、信息熵、大数定律、高斯近似、流形假设、幂律。",
    "AI中的数学": "工程侧的数学：高维几何与内积、SVD/LoRA、大数定律、自动微分及其实现。",
    "开源大模型技术揭秘": "国产开源模型的实测与核实：GLM/Qwen/MiniMax/DeepSeek 的注意力改造、KV 压缩、蒸馏、合成数据、后训练 scaling。",
    "视觉生成": "生图生视频的成本与质量：900 张图账单、文字渲染、GAN vs 扩散、扩散步数、手指评测。",
    "AI Agent 工程": "agent 记忆与文档之争、多智能体、context rot、Pi Durable、MCP 工具面、自我迭代与自改代码。",
    "Agent前线": "贴图短评轨：模型价格战实测体感，DSH / Pi harness 争议。",
    "上下文压缩与记忆": "上下文压缩的三问：信息论极限、账单盈亏点、压缩后约束还剩几条。",
    "Latent 思维链": "隐空间推理四条路线、循环深度、隐藏 CoT 的计费与可监控性。",
    "软件工程": "AI Native SDLC 的诊断与落地、意图形式化、C++ 与 AI 共存。",
    "行业观察": "Rust 是不是 agent 时代的最佳语言、C++26 contracts 投票。",
    "调剂品": "轻量随笔：菲尔兹奖与数学、科学家对 AI 的联署、对抗思想。",
    "独立篇": "不成系列的单篇：TypeScript 重写、Rust 提速、扩散语言模型。",
}

# 无 digest 字段的篇目（贴图短评 5 篇 + 无正文存档 1 篇）人工补写，依据正文/台账
MANUAL_DIGEST = {
    "2026-08-23-price-war-sequel": "免费模型夹击下的 DeepSeek 供应商横评：Dim Agent、OpenCode、ox-alpha-free、muse spark、Ollama 20 美元套餐与 commandcode go 的额度、速度、价格实测体感。",
    "2026-08-24-dsh-harness": "Yifan Xu 公开批评 DeepSeek Harness 缺乏原创、工具东拼西凑，团队负责人崔添翼点赞；争议焦点从插件与 UI 回到 agent loop 到底能不能干活。",
    "2026-08-24-pi-dsh-pruner": "Pi 批 DSH 的 permanently-lossy 剪枝：3 万字日志里第 12000 字符的报错被裁掉就找不回；对比 Pi 的 prune+spill（完整结果落盘可 grep 回去），19 个真实 session 上下文占用降 26–35%。",
    "2026-08-25-pi-maka-harness": "Pi harness v2 与内部 Maka 架构几乎重合：持久化事实→派生运行状态→派生上下文→崩溃重归约，等同 WAL 与事件溯源；顺带写了作者 Mario Zechner 的极简主义取向。",
    "2026-08-27-glm-53-flash-price-war": "GLM-5.3-Flash 半价海报 vs 真实缓存价：按 14 天真实负载试算比 DeepSeek v4-flash 贵近 3 倍，缓存一项吃掉 89% 账单；同场 Qwen3.8-Flash 接招。",
    "2026-09-17-adversarial-thought": "698 字短随笔（无正文存档）：对抗思想在 AI 里无处不在，是 2026-09-18 GAN 长文的底本。",
}

# frontmatter 缺 keywords 的 8 篇，按摘要人工补（优先复用语料里已有的词形，便于接进关键词地图）
MANUAL_KEYWORDS = {
    "2026-07-03-损失函数": ["交叉熵", "KL散度", "梯度下降"],
    "2026-07-03-梯度下降": ["梯度下降", "交叉熵", "优化器"],
    "2026-07-04-ai-memory-crash": ["长上下文", "KV缓存", "注意力机制"],
    "2026-07-29-SFT": ["后训练", "RLHF", "交叉熵"],
    "2026-09-17-adversarial-thought": ["对抗思想", "GAN", "扩散模型"],
    "2026-10-31-post-training-scaling": ["后训练", "RLVR", "DeepSeek"],
    "2026-11-02-cpp26-contracts-vote": ["C++", "AI编程", "编译器"],
    "2026-11-04-intent-formalization": ["AI编程", "后训练", "代码审查"],
}

FM_RE = re.compile(r"^---\n(.*?)\n---\n", re.S)
URL_RE = re.compile(r"https://mp\.weixin\.qq\.com/s/[A-Za-z0-9_-]+")


def yaml_str(s: str) -> str:
    return json.dumps(s, ensure_ascii=False)


def split_frontmatter(text: str) -> tuple[str, str]:
    m = FM_RE.match(text)
    if not m:
        return "", text
    return m.group(1), text[m.end():]


def fm_value(fm: str, key: str) -> str | None:
    m = re.search(rf"^{key}:[ \t]*(.*)$", fm, re.M)
    if not m:
        return None
    raw = m.group(1).strip()
    if not raw or raw[0] in ">|":  # 折行/块标量，本仓库未使用
        return None
    if raw.startswith('"'):
        try:
            return json.loads(raw)
        except json.JSONDecodeError:
            return raw.strip('"')
    return raw.strip()


def fm_keywords(fm: str) -> list[str]:
    raw = fm_value(fm, "keywords")
    if not raw:
        return []
    if raw.startswith("["):
        try:
            return [str(x) for x in json.loads(raw)]
        except json.JSONDecodeError:
            raw = raw.strip("[]")
    return [x.strip().strip('"').strip("'") for x in raw.split(",") if x.strip()]


def load_articles() -> list[dict]:
    ledger = json.loads((ROOT / "schedule/published.json").read_text(encoding="utf-8"))
    seen, rows = set(), []
    for a in ledger["articles"]:
        if a.get("status") != "published":
            continue
        key = (a["title"], a.get("wechat_url"))
        if key in seen:
            continue
        seen.add(key)
        if not a.get("wechat_url"):
            continue
        series = a.get("series") or "独立篇"
        slug = a["slug"]
        content_dir = ROOT / "content" / slug
        weixin = content_dir / "weixin.md"
        digest, keywords, links = None, [], []
        if weixin.exists():
            fm, body = split_frontmatter(weixin.read_text(encoding="utf-8"))
            digest = fm_value(fm, "digest")
            keywords = fm_keywords(fm)
            links = URL_RE.findall(body)
        if not digest:
            digest = MANUAL_DIGEST.get(slug)
        if not keywords:
            keywords = MANUAL_KEYWORDS.get(slug, [])
        rows.append(
            {
                "slug": slug,
                "title": a["title"],
                "series": series,
                "topic": SERIES_TOPIC.get(series, "随笔与评论"),
                "date": a["published_date"],
                "url": a["wechat_url"],
                "zhihu": a.get("zhihu_url"),
                "kind": a.get("type") or "文章",
                "digest": digest,
                "keywords": keywords,
                "links": links,
                "manual": digest == MANUAL_DIGEST.get(slug),
            }
        )
    rows.sort(key=lambda r: (r["date"], r["slug"]))
    return rows


def build_link_graph(rows: list[dict]) -> None:
    url2slug = {r["url"]: r["slug"] for r in rows}
    pos = {r["slug"]: i for i, r in enumerate(rows)}
    by_series = defaultdict(list)
    for r in rows:
        by_series[r["series"]].append(r)
    for group in by_series.values():
        group.sort(key=lambda r: (r["date"], r["slug"]))
        for i, r in enumerate(group):
            r["series_pos"] = (i + 1, len(group))
            r["prev"] = group[i - 1]["slug"] if i > 0 else None
            r["next"] = group[i + 1]["slug"] if i + 1 < len(group) else None

    kw_owner = defaultdict(set)
    for r in rows:
        for k in r["keywords"]:
            kw_owner[k].add(r["slug"])

    for r in rows:
        counts = Counter()
        for u in r["links"]:
            s = url2slug.get(u)
            if s and s != r["slug"]:
                counts[s] += 1
        r["out_links"] = [s for s, _ in sorted(counts.items(), key=lambda kv: (-kv[1], pos[kv[0]]))[:6]]

        # 关键词近邻：df 越小权重越高（DeepSeek 这种大词不该垄断关联）
        score, why = Counter(), defaultdict(list)
        for k in dict.fromkeys(r["keywords"]):
            df = len(kw_owner[k])
            if df < 2:
                continue
            w = 1.0 / (1.0 + math.log(df))
            for s in kw_owner[k]:
                if s != r["slug"]:
                    score[s] += w
                    why[s].append(k)
        r["shared"] = [
            (s, why[s])
            for s, _ in sorted(score.items(), key=lambda kv: (-kv[1], pos[kv[0]]))
        ][:3]

        # 兜底：词汇全是一次性术语的篇目，用同题材里日期最近的 2 篇
        if not r["shared"]:
            same = [x for x in rows if x["topic"] == r["topic"] and x["slug"] != r["slug"]]
            same.sort(key=lambda x: (abs(pos[x["slug"]] - pos[r["slug"]]), pos[x["slug"]]))
            r["shared"] = [(x["slug"], []) for x in same[:2]]


def link(slug: str, title: str | None = None) -> str:
    return f"[[{slug}]]" if title is None else f"[[{slug}|{title}]]"


def short(text: str, n: int = 110) -> str:
    s = " ".join(text.split())
    return s if len(s) <= n else s[:n].rstrip() + "…"


def article_note(r: dict) -> str:
    idx, total = r.get("series_pos", (1, 1))
    prev, nxt = r.get("prev"), r.get("next")
    nav = []
    if prev:
        nav.append(f"上一篇 [[{prev}]]")
    if nxt:
        nav.append(f"下一篇 [[{nxt}]]")
    nav_line = " ／ ".join(nav) if nav else "（本系列仅此一篇）"

    out = [
        "---",
        f"title: {yaml_str(r['title'])}",
        f"date: {r['date']}",
        f"series: {yaml_str(r['series'])}",
        f"topic: {yaml_str(r['topic'])}",
        f"kind: {yaml_str(r['kind'])}",
        f"wechat: {yaml_str(r['url'])}",
    ]
    if r["zhihu"]:
        out.append(f"zhihu: {yaml_str(r['zhihu'])}")
    if r["keywords"]:
        out.append("keywords: [" + ", ".join(yaml_str(k) for k in r["keywords"]) + "]")
    tags = ["公众号", r["topic"]] + (["贴图短评"] if r["kind"] == "tietu" else [])
    out.append("tags:")
    out.extend(f"  - {t}" for t in tags)
    out += ["---", "", f"# {r['title']}", ""]

    digest = r["digest"] or "（暂无摘要）"
    out += ["> [!abstract] 摘要", f"> {digest}", ""]
    if r["manual"]:
        out += ["> [!note] 摘要来源", "> 原文无 `digest` 字段，摘要据正文 / 台账人工补写。", ""]

    out.append(
        f"**发布**：{r['date']} ｜ **系列**：{link(r['series'])}（第 {idx}/{total} 篇）"
        f" ｜ **题材**：{link(r['topic'])} ｜ **形态**：{r['kind']}"
    )
    links = f"**原文**：[公众号]({r['url']})"
    if r["zhihu"]:
        links += f" ｜ **知乎**：[专栏]({r['zhihu']})"
    out += [links, ""]
    if r["keywords"]:
        out += ["**关键词**：" + "、".join(f"`{k}`" for k in r["keywords"]), ""]

    out += ["## 关联映射", "", f"- **系列内**：{nav_line}"]
    if r["out_links"]:
        out.append("- **原文互链**：" + " ／ ".join(link(s) for s in r["out_links"]))
    if r["shared"]:
        if r["shared"][0][1]:
            rendered = " ／ ".join(
                f"{link(s)}（{'、'.join(kws[:2])}）" for s, kws in r["shared"] if kws
            )
            out.append("- **关键词近邻**：" + rendered)
        else:
            out.append(
                "- **同题材近邻**：" + " ／ ".join(link(s) for s, _ in r["shared"])
            )
    out += [
        "- **反向引用**：本笔记被谁引用，见右侧「反向链接」面板（Obsidian 自动维护）",
        "",
        "## 导航",
        "",
        f"- 系列：{link(r['series'])} ｜ 题材：{link(r['topic'])} ｜ 总索引：{link('公众号文章索引')}",
        "",
    ]
    return "\n".join(out)


def series_note(series: str, items: list[dict]) -> str:
    topic = items[0]["topic"]
    total = len(items)
    span = f"{items[0]['date']} ~ {items[-1]['date']}" if total > 1 else items[0]["date"]
    rows = [
        "---",
        f"title: {yaml_str(series)}",
        "type: 系列索引",
        f"topic: {yaml_str(topic)}",
        f"count: {total}",
        f"range: {yaml_str(span)}",
        "tags:",
        "  - 公众号",
        "  - 系列索引",
        f"  - {topic}",
        "---",
        "",
        f"# {series}",
        "",
        "> [!info] 系列定位",
        f"> {SERIES_BLURB.get(series, '（暂无定位描述）')}",
        f">",
        f"> {total} 篇 ｜ {span} ｜ 题材：{link(topic)} ｜ 返回 {link('公众号文章索引')}",
        "",
        "## 文章（按发布顺序）",
        "",
    ]
    for i, r in enumerate(items, 1):
        idx, n = r["series_pos"]
        rows += [
            f"### {idx}. {r['title']}",
            "",
            f"{link(r['slug'])} ｜ {r['date']} ｜ {idx}/{n} ｜ [原文]({r['url']})"
            + (f" ｜ [知乎]({r['zhihu']})" if r["zhihu"] else ""),
            "",
            f"- **摘要**：{r['digest'] or '（暂无）'}",
        ]
        if r["out_links"]:
            rows.append("- **原文互链**：" + " ／ ".join(link(s) for s in r["out_links"]))
        rel = []
        if r["prev"]:
            rel.append(f"前：{link(r['prev'])}")
        if r["next"]:
            rel.append(f"后：{link(r['next'])}")
        if rel:
            rows.append("- **相邻**：" + " ｜ ".join(rel))
        rows.append("")
    return "\n".join(rows)


def topic_note(topic: str, items: list[dict]) -> str:
    series = []
    for s in dict.fromkeys(r["series"] for r in items):
        series.append((s, [r for r in items if r["series"] == s]))
    series.sort(key=lambda kv: -len(kv[1]))
    out = [
        "---",
        f"title: {yaml_str(topic)}",
        "type: 题材索引",
        f"count: {len(items)}",
        "tags:",
        "  - 公众号",
        "  - 题材索引",
        f"  - {topic}",
        "---",
        "",
        f"# {topic}",
        "",
        "> [!info] 题材范围",
        f"> {TOPIC_BLURB.get(topic, '')}",
        f">",
        f"> {len(items)} 篇 / {len(series)} 个系列 ｜ 返回 {link('公众号文章索引')} ｜ 时间线 {link('文章时间线')}",
        "",
        "## 系列",
        "",
    ]
    for name, group in series:
        out.append(f"- {link(name)}（{len(group)} 篇）：{SERIES_BLURB.get(name, '')}")
    out += ["", "## 全部文章", ""]
    for r in items:
        out.append(
            f"- **{r['date']}** ｜ {link(r['slug'], r['title'])} ｜ {link(r['series'])}"
        )
        out.append(f"  - {short(r['digest'] or '（暂无摘要）')}")
    out.append("")
    return "\n".join(out)


def timeline_note(rows: list[dict]) -> str:
    out = [
        "---",
        "title: \"文章时间线\"",
        "type: 时间线",
        f"count: {len(rows)}",
        "tags:",
        "  - 公众号",
        "  - 索引",
        "---",
        "",
        "# 文章时间线",
        "",
        f"> [!info] {len(rows)} 篇，按发布日倒序 ｜ 返回 {link('公众号文章索引')}",
        "> 摘要与关联在各篇笔记里；这里只做时间轴。",
        "",
    ]
    for r in sorted(rows, key=lambda x: (x["date"], x["slug"]), reverse=True):
        tag = "贴图" if r["kind"] == "tietu" else r["topic"]
        out.append(
            f"- `{r['date']}` ｜ {link(r['slug'], r['title'])} ｜ {link(r['series'])} ｜ {tag}"
        )
    out.append("")
    return "\n".join(out)


def keyword_note(rows: list[dict]) -> str:
    owner = defaultdict(list)
    for r in rows:
        for k in dict.fromkeys(r["keywords"]):
            owner[k].append(r)
    multi = {k: v for k, v in owner.items() if len(v) >= 2}
    out = [
        "---",
        "title: \"关键词地图\"",
        "type: 关键词索引",
        f"count: {len(multi)}",
        "tags:",
        "  - 公众号",
        "  - 索引",
        "---",
        "",
        "# 关键词地图",
        "",
        f"> [!info] 出现 ≥2 次的关键词（{len(multi)} 个，共 {len(owner)} 个不同关键词）",
        f"> 用于横向跨系列检索；返回 {link('公众号文章索引')}",
        "",
    ]
    for k, group in sorted(multi.items(), key=lambda kv: (-len(kv[1]), kv[0])):
        group = sorted(group, key=lambda r: (r["date"], r["slug"]))
        out.append(f"## {k}（{len(group)}）")
        out.append("")
        out.append(" ｜ ".join(link(r["slug"]) for r in group))
        out.append("")
    return "\n".join(out)


def root_note(rows: list[dict]) -> str:
    by_topic = defaultdict(list)
    for r in rows:
        by_topic[r["topic"]].append(r)
    by_series = defaultdict(list)
    for r in rows:
        by_series[r["series"]].append(r)
    dates = [r["date"] for r in rows]
    tietu = sum(1 for r in rows if r["kind"] == "tietu")

    out = [
        "---",
        "title: \"公众号文章索引\"",
        "type: MOC",
        f"count: {len(rows)}",
        f"range: {yaml_str(f'{min(dates)} ~ {max(dates)}')}",
        "tags:",
        "  - 公众号",
        "  - index",
        "---",
        "",
        "# 公众号文章索引",
        "",
        "> [!info] 这是什么",
        f"> 「数解AI」公众号已发布文章的本地索引树，共 **{len(rows)} 篇**（{min(dates)} ~ {max(dates)}，其中贴图短评 {tietu} 篇），"
        f"按 **题材 → 系列 → 单篇** 三级组织。",
        "> 每篇一个笔记（frontmatter 带 title/date/series/topic/kind/wechat/keywords），"
        "笔记之间用 wikilink 做关联映射（系列前后 + 原文真实互链 + 共享关键词）。",
        "",
        "## 怎么用（给 AI / 给检索）",
        "",
        "- **想按主题找**：先看下面「按题材」9 个入口，题材笔记里有该域全部文章的一行摘要。",
        "- **想按连载读**：看「按系列」18 个入口，系列笔记按发布顺序排，每篇带摘要与相邻链接。",
        "- **想按时间扫**：[[文章时间线]]，133 行一行一篇。",
        "- **想按术语横切**：[[关键词地图]]，出现 ≥2 次的关键词 → 文章集合。",
        "- **想看某篇的上下游**：进单篇笔记的「关联映射」节（原文互链来自 weixin.md 正文里真实的微信链接，不是猜的）。",
        "- **反向关系**：Obsidian 反向链接 / 关系图谱会自动给出入链，无需另存。",
        "",
        "## 按题材（9）",
        "",
        "| 题材 | 篇数 | 系列 |",
        "| --- | --- | --- |",
    ]
    for t in TOPIC_ORDER:
        group = by_topic.get(t)
        if not group:
            continue
        names = list(dict.fromkeys(r["series"] for r in group))
        out.append(f"| {link(t)} | {len(group)} | {len(names)} |")
    out += ["", "## 按系列（18）", ""]
    for t in TOPIC_ORDER:
        group = by_topic.get(t)
        if not group:
            continue
        out.append(f"### {t}")
        out.append("")
        for name, items in sorted(by_series.items(), key=lambda kv: (kv[1][0]["topic"] != t, -len(kv[1]))):
            if items[0]["topic"] != t:
                continue
            span = f"{items[0]['date']} ~ {items[-1]['date']}" if len(items) > 1 else items[0]["date"]
            out.append(f"- {link(name)} — {len(items)} 篇（{span}）")
        out.append("")
    out += [
        "## 索引文件",
        "",
        f"- {link('文章时间线')} — 全量按时间倒序",
        f"- {link('关键词地图')} — 关键词 → 文章",
        "- `题材/` — 9 个题材笔记",
        "- `系列/` — 18 个系列文件夹（每个内含系列索引 + 单篇笔记）",
        "",
        "> [!warning] 生成方式",
        "> 本树由 `content-gen/scripts/build_vault_index.py` 从 `schedule/published.json` 与 "
        "`content/<slug>/weixin.md` 生成，**不要手改**；新文章发布后重跑脚本即可。",
        "",
    ]
    return "\n".join(out)


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--vault", default=str(Path.home() / "vaults/papers"))
    ap.add_argument("--parent", default=DEFAULT_PARENT, help="vault 内相对上一级目录，空字符串=库根")
    ap.add_argument("--out-name", default=OUT_NAME)
    ap.add_argument("--dry-run", action="store_true")
    args = ap.parse_args()

    vault = Path(args.vault).expanduser()
    if not vault.is_dir():
        raise SystemExit(f"vault 不存在: {vault}")
    out_root = vault / args.parent / args.out_name if args.parent else vault / args.out_name

    rows = load_articles()
    if not rows:
        raise SystemExit("没有读到已发布文章")
    build_link_graph(rows)

    files: dict[str, str] = {}
    files[f"{OUT_NAME}.md"] = root_note(rows)
    files["文章时间线.md"] = timeline_note(rows)
    files["关键词地图.md"] = keyword_note(rows)

    by_topic, by_series = defaultdict(list), defaultdict(list)
    for r in rows:
        by_topic[r["topic"]].append(r)
        by_series[r["series"]].append(r)
    for t in TOPIC_ORDER:
        if by_topic.get(t):
            files[f"题材/{t}.md"] = topic_note(t, by_topic[t])
    for name, items in by_series.items():
        items.sort(key=lambda r: (r["date"], r["slug"]))
        files[f"系列/{name}/{name}.md"] = series_note(name, items)
        for r in items:
            files[f"系列/{name}/{r['slug']}.md"] = article_note(r)

    missing = [r["slug"] for r in rows if not r["digest"]]
    print(f"文章 {len(rows)} 篇 ｜ 系列 {len(by_series)} ｜ 题材 {len([t for t in TOPIC_ORDER if by_topic.get(t)])}")
    print(f"待写文件 {len(files)} 个；无摘要 {len(missing)} 篇 {missing if missing else ''}")
    if args.dry_run:
        return 0

    out_root.mkdir(parents=True, exist_ok=True)
    manifest_path = out_root / MANIFEST
    old = set()
    if manifest_path.exists():
        try:
            old = set(json.loads(manifest_path.read_text(encoding="utf-8")))
        except json.JSONDecodeError:
            old = set()

    for rel, text in files.items():
        p = out_root / rel
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(text, encoding="utf-8")
    manifest_path.write_text(
        json.dumps(sorted(files), ensure_ascii=False, indent=1) + "\n", encoding="utf-8"
    )

    stale = old - set(files)
    for rel in sorted(stale):
        p = out_root / rel
        if p.exists():
            p.unlink()
    for d in sorted({(out_root / rel).parent for rel in stale}, key=lambda p: -len(p.parts)):
        if d.exists() and d != out_root and not any(d.iterdir()):
            d.rmdir()
    print(f"写入 {out_root}：{len(files)} 个文件，清理过期 {len(stale)} 个")

    generated = {p.resolve() for p in (out_root / rel for rel in files)}
    extras = [
        p
        for p in out_root.rglob("*.md")
        if p.resolve() not in generated and p.parent != out_root
    ]
    if extras:
        print(f"⚠️ 目录内有 {len(extras)} 个非生成文件未处理（保留原样）")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
