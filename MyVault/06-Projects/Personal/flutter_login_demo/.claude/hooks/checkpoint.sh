#!/bin/bash
# Claude Code Hook — PreToolUse 自动 checkpoint
# 在每次 Write/Edit 操作前创建 git stash 快照，实现可回滚检查点

INPUT=$(cat)
TOOL=$(echo "$INPUT" | jq -r '.tool_name // empty')

# 只对写操作触发
if [[ "$TOOL" != "Write" && "$TOOL" != "Edit" ]]; then
  exit 0
fi

cd "$CLAUDE_PROJECT_DIR" || exit 0

# 有变更才保存快照
if [[ -z $(git status --porcelain 2>/dev/null) ]]; then
  exit 0
fi

TIMESTAMP=$(date +%Y%m%d-%H%M%S)
git stash push -m "cc-checkpoint-${TIMESTAMP}" --quiet 2>/dev/null
git stash pop --quiet 2>/dev/null  # 立刻恢复，只留 stash 记录

echo "📸 Checkpoint: cc-checkpoint-${TIMESTAMP}"

exit 0
