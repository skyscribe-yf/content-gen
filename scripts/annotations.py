#!/usr/bin/env python3
"""作者 annotation 解析（<!-- my annotation ... -->）。

用途（2026-12-05 主流程）：
  作者在 weixin.md 里就地插入 HTML 注释标注要改的地方，AI 用本脚本提取
  位置、上下文和指令，逐条应用后删除注释。终检用 `check` 确保清零。

用法:
  python3 scripts/annotations.py list <weixin.md> [--json]
  python3 scripts/annotations.py check <weixin.md>

支持的写法（大小写不敏感，可跨行）：
  <!-- my annotation: 这里改短一点 -->
  <!-- my annotation 这里补一句人话解释 -->
  <!-- my annotation
       这一段和上一段重复了，删掉
  -->
  <!-- my annotation -->          # 空指令 = 请 AI 复核/优化该处

代码块（``` / ~~~）里的同样文本不算 annotation，避免正文示例误触。
list 退出码恒为 0；check 有 annotation 时退出码 1（直接串进质量门禁）。
"""
from __future__ import annotations

import json
import re
import sys
from pathlib import Path

ANNOTATION_RE = re.compile(r"<!--\s*my\s+annotation\b(.*?)-->", re.I | re.S)
FENCE_RE = re.compile(r"^\s{0,3}(```|~~~)")


def _line_offsets(text: str) -> list[int]:
    offsets = [0]
    for m in re.finditer(r"\n", text):
        offsets.append(m.end())
    return offsets


def _fenced_lines(lines: list[str]) -> set[int]:
    """返回位于 fenced code block 内的行号（0-based）。"""
    inside = False
    fenced: set[int] = set()
    for i, line in enumerate(lines):
        if FENCE_RE.match(line):
            inside = not inside
            fenced.add(i)
            continue
        if inside:
            fenced.add(i)
    return fenced


def _line_of(offset: int, offsets: list[int]) -> int:
    lo, hi = 0, len(offsets) - 1
    while lo < hi:
        mid = (lo + hi + 1) // 2
        if offsets[mid] <= offset:
            lo = mid
        else:
            hi = mid - 1
    return lo


def _clean_instruction(raw: str) -> str:
    s = raw.strip()
    s = re.sub(r"^[:：]\s*", "", s)
    return s.strip()


def _nearest_heading(lines: list[str], line_no: int) -> str:
    for i in range(line_no, -1, -1):
        s = lines[i].strip()
        if s.startswith("#"):
            return s
    return "（文首）"


def _nearest_nonempty(lines: list[str], start: int, step: int, skip: int,
                      skip_lines: set[int]) -> str:
    i = start
    while 0 <= i < len(lines) and abs(i - skip) <= 12:
        s = lines[i].strip()
        if i not in skip_lines and s and not s.startswith("<!--") and not s.startswith("-->"):
            return s[:300]
        i += step
    return ""


def parse(text: str) -> list[dict]:
    lines = text.splitlines()
    fenced = _fenced_lines(lines)
    offsets = _line_offsets(text)
    matches = []
    for m in ANNOTATION_RE.finditer(text):
        matches.append((m, _line_of(m.start(), offsets), _line_of(m.end(), offsets)))
    ann_lines: set[int] = set()
    for _, start_line, end_line in matches:
        ann_lines.update(range(start_line, end_line + 1))

    out: list[dict] = []
    idx = 0
    for m, start_line, end_line in matches:
        if start_line in fenced:
            continue
        idx += 1
        line_text = lines[start_line].strip() if start_line < len(lines) else ""
        prev_line = _nearest_nonempty(lines, start_line - 1, -1, start_line, ann_lines)
        next_line = _nearest_nonempty(lines, end_line + 1, 1, start_line, ann_lines)
        out.append({
            "index": idx,
            "line": start_line + 1,
            "end_line": end_line + 1,
            "heading": _nearest_heading(lines, start_line),
            "instruction": _clean_instruction(m.group(1)),
            "line_text": line_text[:500],
            "context_before": prev_line,
            "context_after": next_line,
        })
    return out


def main() -> int:
    argv = sys.argv[1:]
    if not argv or argv[0] in ("-h", "--help"):
        print(__doc__)
        return 0
    cmd = argv[0]
    if cmd not in ("list", "check"):
        print(f"未知子命令: {cmd}\n{__doc__}", file=sys.stderr)
        return 2
    if len(argv) < 2:
        print(f"用法: python3 scripts/annotations.py {cmd} <weixin.md>", file=sys.stderr)
        return 2

    path = Path(argv[1])
    if not path.exists():
        print(f"❌ 找不到 {path}", file=sys.stderr)
        return 2

    anns = parse(path.read_text(encoding="utf-8"))

    if cmd == "check":
        if anns:
            print(f"⛔ 仍有 {len(anns)} 处 my annotation 未处理：")
            for a in anns:
                print(f"   · 第 {a['line']} 行（{a['heading']}）"
                      f"{a['instruction'] or '（空指令：请复核该处）'}")
            return 1
        print("✅ 无 my annotation 残留")
        return 0

    if "--json" in argv:
        print(json.dumps(anns, ensure_ascii=False, indent=2))
        return 0

    if not anns:
        print(f"（{path} 无 my annotation）")
        return 0

    print(f"发现 {len(anns)} 处 my annotation：{path}")
    for a in anns:
        print(f"\n[{a['index']}] 第 {a['line']}–{a['end_line']} 行 · {a['heading']}")
        print(f"    指令：{a['instruction'] or '（空指令：请复核/优化该处）'}")
        if a["context_before"]:
            print(f"    前文：{a['context_before']}")
        print(f"    本行：{a['line_text']}")
        if a["context_after"]:
            print(f"    后文：{a['context_after']}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
