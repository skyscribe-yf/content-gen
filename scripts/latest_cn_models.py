#!/usr/bin/env python3
"""现查各家国产模型最新公开权重（HF 官方组织）。

为什么（2026-12-19）：文章背景对照反复沿用旧型号（GLM-5.2 / K2.6 / Qwen3），根因是
规则里写死了型号优先级。型号会过期，流程不能过期：本项目关于「最新国产模型」的定义，
等于这个脚本按官方 HF 组织 createdAt 倒序 + config.json 事实字段跑出来的结果。

用法：
  python3 scripts/latest_cn_models.py                  # 四家最新一张表
  python3 scripts/latest_cn_models.py --json           # 机器可读
  python3 scripts/latest_cn_models.py --org Qwen       # 只查一家
  python3 scripts/latest_cn_models.py --all-candidates # 列出候选与淘汰原因

数据源：
  HF API  https://huggingface.co/api/models?author=<org>&sort=createdAt&direction=-1
  config  https://huggingface.co/<repo>/raw/main/config.json

筛法：
  1. 按 createdAt 倒序；
  2. 只要语言 / MoE 模型（config 有 num_hidden_layers，且有 vocab/位置编码类字段）；
  3. 排除 OCR / 图像 / 音频 / 视频 / embedding / eagle / dspark / 量化副本等辅助仓库；
  4. 同名不同量化后缀时优先原版。
"""
from __future__ import annotations

import argparse
import json
import re
import sys
import urllib.error
import urllib.request
from datetime import datetime, timezone

ORGS = [
    ("DeepSeek", "deepseek-ai"),
    ("智谱", "zai-org"),
    ("月之暗面", "moonshotai"),
    ("阿里", "Qwen"),
]

# 名称排除：非语言模型 / 辅助仓库 / 量化副本
EXCLUDE_NAME_RE = re.compile(
    r"(?:^|[-_/])("
    r"ocr|image|images|asr|tts|audio|video|embed|embedding|rerank|vl|vision|"
    r"eagle\d*|dspark|dflash|sae|bench|glyph|drive|autoglm|agentworld|"
    r"fp8|bf16|fp4|awq|gptq|int4|int8|gguf|mlx|bnb|quant\w*|"
    r"tokenizer|processor|config|dataset"
    r")(?:$|[-_/])",
    re.I,
)

# config 字段候选（不同厂商字段名不统一）
FIELD_ALIASES = {
    "layers": ["num_hidden_layers", "n_layer", "num_layers"],
    "routed_experts": ["n_routed_experts", "num_routed_experts", "num_experts", "n_experts"],
    "shared_experts": ["n_shared_experts", "num_shared_experts", "n_shared"],
    "topk": ["num_experts_per_tok", "num_experts_per_token", "moe_topk"],
    "first_dense": ["first_k_dense_replace", "first_num_dense_layers"],
    "hash_layers": ["num_hash_layers"],
}


def fetch_json(url: str, timeout: int = 30):
    req = urllib.request.Request(url, headers={"User-Agent": "content-gen-model-watch/1.0"})
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        return json.loads(resp.read().decode("utf-8"))


def list_org_models(org: str, limit: int = 80):
    url = (
        f"https://huggingface.co/api/models?author={org}"
        f"&sort=createdAt&direction=-1&limit={limit}&full=false"
    )
    data = fetch_json(url)
    if not isinstance(data, list):
        raise RuntimeError(f"HF API 返回异常: {org}: {type(data)}")
    return data


def get_model_config(repo: str):
    """取 config.json；顶层有 text_config/language_config 时返回嵌套语言配置。"""
    url = f"https://huggingface.co/{repo}/raw/main/config.json"
    cfg = fetch_json(url)
    for key in ("text_config", "language_config", "llm_config"):
        if isinstance(cfg.get(key), dict):
            return cfg[key], cfg
    return cfg, cfg


def pick_field(cfg: dict, names: list[str]):
    for n in names:
        if n in cfg and cfg[n] is not None:
            return cfg[n]
    return None


def infer_shared_experts(cfg: dict):
    v = pick_field(cfg, FIELD_ALIASES["shared_experts"])
    if v is not None:
        return v
    # 部分厂商只给 shared_expert_intermediate_size，未给数量（如 Qwen4）；默认 1 个共享专家
    if any("shared_expert" in k and cfg[k] is not None for k in cfg):
        return 1
    return None


def looks_like_llm(cfg: dict) -> bool:
    """判断是否语言模型 config：有层数 + (词表 or 位置编码 or moe 字段)。"""
    layers = pick_field(cfg, FIELD_ALIASES["layers"])
    if not isinstance(layers, int) or layers <= 0:
        return False
    has_lm_hint = any(
        k in cfg
        for k in (
            "vocab_size",
            "max_position_embeddings",
            "rope_theta",
            "bos_token_id",
            "eos_token_id",
        )
    )
    has_moe_hint = pick_field(cfg, FIELD_ALIASES["routed_experts"]) is not None
    return has_lm_hint or has_moe_hint


def summarize(repo: str, entry: dict, cfg: dict):
    return {
        "org": repo.split("/")[0],
        "repo": repo,
        "created_at": entry.get("createdAt", "")[:10],
        "last_modified": entry.get("lastModified", "")[:10],
        "pipeline_tag": entry.get("pipeline_tag"),
        "model_type": cfg.get("model_type"),
        "layers": pick_field(cfg, FIELD_ALIASES["layers"]),
        "routed_experts": pick_field(cfg, FIELD_ALIASES["routed_experts"]),
        "shared_experts": infer_shared_experts(cfg),
        "topk": pick_field(cfg, FIELD_ALIASES["topk"]),
        "first_dense": pick_field(cfg, FIELD_ALIASES["first_dense"]),
        "hash_layers": pick_field(cfg, FIELD_ALIASES["hash_layers"]),
        "config_url": f"https://huggingface.co/{repo}/raw/main/config.json",
        "url": f"https://huggingface.co/{repo}",
    }


def find_latest(org: str, limit: int, show_all: bool = False):
    models = list_org_models(org, limit=limit)
    # 同一上线日内短名优先（GLM-5.3 先于 GLM-5.3-Flash；量化副本已按名称排除）
    models.sort(
        key=lambda m: (m.get("createdAt", "")[:10], -len(m.get("id", "").split("/", 1)[-1])),
        reverse=True,
    )
    rejected = []
    for m in models:
        repo = m.get("id", "")
        name = repo.split("/", 1)[-1]
        if EXCLUDE_NAME_RE.search(name):
            rejected.append((repo, "name-excluded"))
            continue
        try:
            cfg, _ = get_model_config(repo)
        except (urllib.error.URLError, urllib.error.HTTPError, TimeoutError, ValueError) as e:
            rejected.append((repo, f"config-error: {e}"))
            continue
        if not looks_like_llm(cfg):
            rejected.append((repo, "not-llm-config"))
            continue
        return summarize(repo, m, cfg), rejected
    return None, rejected


def fmt(v):
    return "—" if v is None else str(v)


def render_table(rows):
    lines = [
        "| 厂商 | HF 组织 | 最新公开模型 | HF 上线 | 层数 | 路由专家 | 共享专家 | top-k | dense/hash | 仓库 |",
        "|---|---|---|---|---|---|---|---|---|---|",
    ]
    for r in rows:
        vendor = next((v for v, o in ORGS if o == r["org"]), r["org"])
        extra = []
        if r.get("first_dense") is not None:
            extra.append(f"dense={r['first_dense']}")
        if r.get("hash_layers") is not None:
            extra.append(f"hash={r['hash_layers']}")
        lines.append(
            f"| {vendor} | {r['org']} | {r['repo'].split('/',1)[-1]} | {r['created_at']} | "
            f"{fmt(r.get('layers'))} | {fmt(r.get('routed_experts'))} | {fmt(r.get('shared_experts'))} | "
            f"{fmt(r.get('topk'))} | {' / '.join(extra) or '—'} | {r['url']} |"
        )
    return "\n".join(lines)


def main(argv=None):
    p = argparse.ArgumentParser(description="查各家国产模型最新公开权重（HF 官方组织）")
    p.add_argument("--org", action="append", help="只查指定 HF 组织（可多次）；默认四家全部")
    p.add_argument("--limit", type=int, default=80, help="每个组织拉多少条（默认 80）")
    p.add_argument("--json", action="store_true", help="输出 JSON")
    p.add_argument("--all-candidates", action="store_true", help="附带列出被淘汰候选及原因")
    args = p.parse_args(argv)

    orgs = [(v, o) for v, o in ORGS if not args.org or o in args.org]
    if not orgs:
        print(f"未知 --org，可选：{', '.join(o for _, o in ORGS)}", file=sys.stderr)
        return 2

    today = datetime.now(timezone.utc).strftime("%Y-%m-%d")
    rows = []
    rejected_all = {}
    for _, org in orgs:
        try:
            row, rejected = find_latest(org, args.limit, args.all_candidates)
        except Exception as e:
            print(f"[{org}] 查询失败: {e}", file=sys.stderr)
            row, rejected = None, []
        if row:
            rows.append(row)
        rejected_all[org] = rejected[:20]

    if args.json:
        payload = {"retrieved_at": today, "models": rows}
        if args.all_candidates:
            payload["rejected"] = rejected_all
        print(json.dumps(payload, ensure_ascii=False, indent=2))
        return 0 if rows else 1

    print(f"检索日期：{today}（UTC）")
    print()
    print(render_table(rows))
    print()
    print("口径：官方 HF 组织 createdAt 倒序 + config.json；量化副本/OCR/图像/音频/embedding/eagle/dspark 已排除。")
    print("引用必须带 model id + 仓库 + 检索日 + config 字段（详规 docs/theory-practice.md）。")
    if args.all_candidates:
        for org, items in rejected_all.items():
            print(f"\n[{org}] 淘汰候选（前 20）：")
            for repo, why in items:
                print(f"  - {repo}: {why}")
    return 0 if rows else 1


if __name__ == "__main__":
    sys.exit(main())
