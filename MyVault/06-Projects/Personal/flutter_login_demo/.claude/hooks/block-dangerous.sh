#!/bin/bash
# PreToolUse Hook — 拦截危险 Bash 命令
INPUT=$(cat)
COMMAND=$(echo "$INPUT" | python3 -c "import sys,json; print(json.load(sys.stdin).get('tool_input',{}).get('command',''))")

# 规则 1: 拦截 force push 到 main/master
if echo "$COMMAND" | grep -qE 'git push.*(-f|--force).*(main|master)'; then
  echo "人类审查要求: 禁止 force push 到 main/master"
  exit 2
fi

# 规则 2: 拦截提交敏感文件
if echo "$COMMAND" | grep -qE 'git add.*\.(env|key|pem)'; then
  echo "人类审查要求: 禁止提交凭证文件"
  exit 2
fi

# 规则 3: 拦截 rm -rf 危险路径
if echo "$COMMAND" | grep -qE 'rm -rf\s+(/|~)'; then
  echo "人类审查要求: 禁止删除系统目录"
  exit 2
fi

exit 0
