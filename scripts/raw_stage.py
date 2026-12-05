#!/usr/bin/env python3
"""raw.md 冻结与校验（2026-12-05 主流程）。

主流程：AI 起草 draft.md → 作者在 VS Code 改完 → 本脚本把 draft.md 原样
复制成 raw.md，并记下 md5 到 quality_check.json 的 raw_md5。raw.md 是作者
原稿基线（全流程冻结，AI 禁改）；终检用 `verify` 确认它没被管线改动。

用法:
  python3 scripts/raw_stage.py snapshot <文章目录> [--force] [--min-cjk 500]
  python3 scripts/raw_stage.py verify <文章目录>

退出码：0 通过；1 未过（空稿 / raw.md 已存在 / md5 漂移 / 配置缺失）。
"""
from __future__ import annotations

import hashlib
import json
import re
import shutil
import sys
from pathlib import Path

CFG = "quality_check.json"
CJK_RE = re.compile(r"[\u4e00-\u9fff]")
COMMENT_RE = re.compile(r"<!--.*?-->", re.S)


def body_without_comments(text: str) -> str:
    """去 YAML 头 + HTML 注释后的正文（只用于空稿判定）。"""
    s = text
    if s.startswith("---"):
        parts = s.split("---", 2)
        if len(parts) >= 3:
            s = parts[2]
    return COMMENT_RE.sub(" ", s)


def cjk_count(text: str) -> int:
    return len(CJK_RE.findall(text))


def md5_of(path: Path) -> str:
    h = hashlib.md5()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()


def load_cfg(art_dir: Path) -> dict:
    p = art_dir / CFG
    if not p.exists():
        return {}
    return json.loads(p.read_text(encoding="utf-8"))


def save_cfg(art_dir: Path, cfg: dict) -> None:
    (art_dir / CFG).write_text(
        json.dumps(cfg, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def snapshot(art_dir: Path, force: bool, min_cjk: int) -> int:
    draft = art_dir / "draft.md"
    raw = art_dir / "raw.md"
    if not draft.exists():
        print(f"❌ 找不到 {draft}", file=sys.stderr)
        return 1
    text = draft.read_text(encoding="utf-8")
    n = cjk_count(body_without_comments(text))
    if n < min_cjk:
        print(f"❌ draft.md 正文只有 {n} 个汉字（< {min_cjk}），判定未完成/未保存；"
              f"继续等作者写完，禁启动管线。", file=sys.stderr)
        return 1
    if raw.exists() and not force:
        print(f"❌ {raw} 已存在。raw.md 是作者原稿基线，禁止覆盖；"
              f"确需重做请显式加 --force。", file=sys.stderr)
        return 1

    shutil.copyfile(draft, raw)
    digest = md5_of(raw)
    cfg = load_cfg(art_dir)
    cfg["raw_md5"] = digest
    save_cfg(art_dir, cfg)
    print(f"✅ raw.md 已冻结（draft.md 原样复制）：{raw}")
    print(f"   正文 {n} 汉字 · md5 {digest}")
    print(f"   raw_md5 已写入 {art_dir / CFG}")
    return 0


def verify(art_dir: Path) -> int:
    raw = art_dir / "raw.md"
    cfg = load_cfg(art_dir)
    expected = cfg.get("raw_md5")
    if not raw.exists():
        if expected:
            print(f"❌ quality_check.json 配了 raw_md5，但 raw.md 不存在", file=sys.stderr)
            return 1
        print("（无 raw.md 且无 raw_md5：旧分支/未冻结，跳过）")
        return 0
    if not expected:
        print(f"❌ raw.md 存在但 quality_check.json 缺 raw_md5；"
              f"请用 snapshot 重新冻结或手工补 md5", file=sys.stderr)
        return 1
    actual = md5_of(raw)
    if actual != expected:
        print(f"❌ raw.md md5 漂移：期望 {expected}，实际 {actual}", file=sys.stderr)
        print("   raw.md 是作者原稿基线，管线不得改动；请恢复原稿后再继续。",
              file=sys.stderr)
        return 1
    print(f"✅ raw.md 冻结校验通过（md5 {actual}）")
    return 0


def main() -> int:
    argv = sys.argv[1:]
    if not argv or argv[0] in ("-h", "--help"):
        print(__doc__)
        return 0
    cmd = argv[0]
    if cmd not in ("snapshot", "verify"):
        print(f"未知子命令: {cmd}\n{__doc__}", file=sys.stderr)
        return 2
    if len(argv) < 2:
        print(f"用法: python3 scripts/raw_stage.py {cmd} <文章目录>", file=sys.stderr)
        return 2
    art_dir = Path(argv[1]).resolve()
    if not art_dir.is_dir():
        print(f"❌ 不是目录: {art_dir}", file=sys.stderr)
        return 2

    if cmd == "verify":
        return verify(art_dir)

    force = "--force" in argv
    min_cjk = 500
    if "--min-cjk" in argv:
        try:
            min_cjk = int(argv[argv.index("--min-cjk") + 1])
        except (IndexError, ValueError):
            print("❌ --min-cjk 需要整数", file=sys.stderr)
            return 2
    return snapshot(art_dir, force, min_cjk)


if __name__ == "__main__":
    sys.exit(main())
