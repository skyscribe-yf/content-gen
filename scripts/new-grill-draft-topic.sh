#!/bin/bash
# 新建「grill 起草 → 作者改 raw.md → annotation 微调」主流程话题（2026-12-05）
#
# 与 new-handwritten-topic.sh（作者手写全文）的区别：本流程第一版由 AI 起草，
# 作者在 VS Code 改完后冻结成 raw.md，再由 AI 完成成稿；最后作者在 weixin.md
# 里插 <!-- my annotation --> 做一轮微调。
#
# 本脚本只建目录 + 登记台账，不建 draft.md 占位稿——draft.md 由主 agent
# 派 weixin-writer 生成后落盘。
#
# 作者口径：目录名 = 计划发布日（不是开工日）。第三个参数务必给排期日期。
#
# 用法: ./scripts/new-grill-draft-topic.sh "话题slug" ["暂定标题"] [YYYY-MM-DD]

TOPIC="$1"
TITLE="${2:-$1}"
DATE_ARG="${3:-}"
ROOT="$(cd "$(dirname "$0")/.." && pwd)"

if [ -z "$TOPIC" ] || [ "$TOPIC" = "-h" ] || [ "$TOPIC" = "--help" ]; then
    echo "用法: ./scripts/new-grill-draft-topic.sh \"话题slug\" [\"暂定标题\"] [YYYY-MM-DD]"
    echo "例:   ./scripts/new-grill-draft-topic.sh \"moe-experts-not-domains\" \"MoE 的专家不是按领域切的\" 2026-12-06"
    echo ""
    echo "⚠️ 第三个参数 = 计划发布日（目录名按发布日命名，不是开工日）。"
    exit 1
fi

if [ -n "$DATE_ARG" ]; then
    if ! [[ "$DATE_ARG" =~ ^[0-9]{4}-[0-9]{2}-[0-9]{2}$ ]]; then
        echo "❌ 日期格式应为 YYYY-MM-DD: $DATE_ARG"
        exit 1
    fi
    DATE="$DATE_ARG"
else
    DATE=$(date +%Y-%m-%d)
    echo "⚠️ 未给计划发布日，暂用今天（$DATE）。作者口径：目录名应为计划发布日，"
    echo "   建议改名或下次传第三个参数 YYYY-MM-DD。"
fi

DIR="content/${DATE}-${TOPIC}"

if [ -d "$DIR" ]; then
    echo "❌ 目录已存在: $DIR"
    exit 1
fi

mkdir -p "$DIR"

SLUG="$(basename "$DIR")"
python3 "$ROOT/scripts/schedule.py" add "$SLUG" --title "$TITLE" --status drafting \
    && echo "📋 台账已登记: ${SLUG} [drafting]" \
    || echo "⚠️ 台账登记失败，请手动: python3 scripts/schedule.py add ${SLUG} --title <标题> --status drafting"

if [ -n "$DATE_ARG" ]; then
    python3 "$ROOT/scripts/schedule.py" set "$SLUG" --scheduled-publish "${DATE} 20:00" \
        && echo "📅 计划发布: ${DATE} 20:00" \
        || echo "⚠️ scheduled_publish 设置失败，请手动: python3 scripts/schedule.py set ${SLUG} --scheduled-publish '${DATE} 20:00'"
fi

cat <<EOF
✅ 已创建主流程话题目录: ${DIR}

📝 下一步（主 agent）:
  1. 把 grill 产物落到 .grill/<slug>.md；调研 brief 落到 .grill/<slug>-research.md
  2. 写 outline.md（不再列作者原声槽占位符）
  3. 派 weixin-writer（分支 grill-draft）生成 draft.md
  4. bash scripts/open_in_vscode.sh ${DIR}/draft.md   # 等作者改完说「好了」
  5. python3 scripts/raw_stage.py snapshot ${DIR}     # 冻结 raw.md
EOF
