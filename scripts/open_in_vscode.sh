#!/usr/bin/env bash
# open_in_vscode.sh — 打开 content-gen 工作区并定位 markdown，触发 MPE 预览
#
# 2026-12-05 主流程用：AI 起草完 draft.md 后打开给作者改；作者 annotation
# 轮打开 weixin.md 给作者标注。与 precheck_and_open.sh 的三段式同理：
# ① 开文件夹+目标文件；② 等窗口就绪后切到跳板制造编辑器切换事件；
# ③ 切回目标文件触发 MPE 自动预览（直接打开时若文件已是激活标签则无切换事件）。
#
# 用法: bash scripts/open_in_vscode.sh <markdown文件>
set -uo pipefail

TARGET="${1:?用法: bash scripts/open_in_vscode.sh <markdown文件>}"
ROOT="$(cd "$(dirname "$0")/.." && pwd)"

[[ -f "$TARGET" ]] || { echo "❌ 找不到文件: $TARGET"; exit 1; }
TARGET="$(cd "$(dirname "$TARGET")" && pwd)/$(basename "$TARGET")"

SWITCH_FILE="$ROOT/AGENTS.md"
code "$ROOT" "$TARGET" || { echo "⚠️ 'code' 命令失败，请手动用 VS Code 打开: $TARGET"; exit 1; }
sleep 5
code "$ROOT" "$SWITCH_FILE" 2>/dev/null || true
sleep 1
code "$ROOT" "$TARGET" 2>/dev/null || true

cat <<EOF

📝 VS Code 已打开 content-gen 工作区并定位: $TARGET
   Markdown Preview Enhanced 预览应已自动弹出（.vscode/settings.json 开关；
   没弹的话焦点在编辑器里按 Ctrl+Shift+V）。
EOF
