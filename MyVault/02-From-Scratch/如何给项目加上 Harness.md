# 如何给项目加上 Harness

Harness 是项目的"鞍具"——让 CC 在每个新会话中自动认识你的项目、遵守你的规则、按你的方式做事。

---

## 一、Harness 四件套

| 层 | 文件 | 给谁看 | 硬度 |
|----|------|--------|------|
| CLAUDE.md | 项目根目录 | AI + 人 | 软（AI 遵守） |
| Memory | `.claude/memory/` | AI | 软（AI 参考） |
| settings.json | `.claude/settings.json` | 系统 | 硬（系统强制） |
| Hooks | `.claude/hooks/` + settings | 系统 | 硬（系统强制） |

---

## 二、从零搭建（10 分钟）

### Step 1: 创建 CLAUDE.md

```bash
touch CLAUDE.md
```

最小内容：

```markdown
# 项目名称

## 技术栈
- 语言/框架/数据库

## 目录结构
```
src/        # 源码
tests/      # 测试
docs/       # 文档
```

## 命令
```bash
npm install     # 安装依赖
npm run dev     # 启动开发服务器
npm test        # 运行测试
```

## 规则
- 提交信息用中文
- 不要提交 .env 文件
```

### Step 2: 初始化 CC 配置

```bash
mkdir -p .claude/hooks .claude/memory
```

创建 `.claude/settings.json`：

```json
{
  "permissions": {
    "allow": [
      "Bash(git *)",
      "Bash(npm *)",
      "Bash(ls *)",
      "Bash(find *)",
      "Bash(grep *)",
      "Read",
      "Edit",
      "Write"
    ],
    "defaultMode": "acceptEdits"
  }
}
```

### Step 3: 添加安全 Hook

创建 `.claude/hooks/block-dangerous.sh`：

```bash
#!/bin/bash
INPUT=$(cat)

# 阻止 force push main
if echo "$INPUT" | grep -qE 'git push.*(--force|-f).*main'; then
  echo "🚫 禁止 force push 到 main"
  exit 2
fi

# 阻止提交 .env
if echo "$INPUT" | grep -qE 'git add.*\.env\b'; then
  echo "🚫 禁止提交 .env 文件"
  exit 2
fi

exit 0
```

```bash
chmod +x .claude/hooks/block-dangerous.sh
```

在 `settings.json` 中注册：

```json
{
  "hooks": {
    "PreToolUse": [
      {
        "matcher": "Bash",
        "hooks": [
          {
            "type": "command",
            "command": "bash .claude/hooks/block-dangerous.sh"
          }
        ]
      }
    ]
  }
}
```

### Step 4: 创建本地配置

`.claude/settings.local.json`（个人偏好，不提交 git）：

```json
{
  "autoCompactEnabled": true,
  "autoCompactWindow": 150000,
  "autoMemoryEnabled": true
}
```

### Step 5: 创建 .gitignore

```bash
echo ".claude/settings.local.json" >> .gitignore
```

---

## 三、验证 Harness 是否生效

```bash
# 1. 检查配置文件加载
cat .claude/settings.json

# 2. 测试 Hook
echo '{"tool_name":"Bash","tool_input":{"command":"git push --force main"}}' | \
  bash .claude/hooks/block-dangerous.sh
# 应该输出: 🚫 禁止 force push 到 main

# 3. 新会话中让 CC 自己检查
# "检查一下这个项目的 Harness 配置是否完整"
```

---

## 四、分层决策

```
这个配置是...
  ├─ 所有项目通用的？          → ~/.claude/settings.json（全局）
  ├─ 团队共享的？              → .claude/settings.json（提交 git）
  └─ 你个人的偏好？            → .claude/settings.local.json（不提交）
```

---

## 五、常见场景模板

### Go 项目

```markdown
## 命令
```bash
go build ./...      # 编译
go test ./...       # 测试
go run main.go      # 运行
```

## 规则
- 错误处理不能忽略，必须检查 err != nil
- 不导出不需要外部使用的函数
```

### Python 项目

```markdown
## 命令
```bash
python -m pytest    # 测试
ruff check .        # 代码检查
```

## 规则
- 用 ruff 格式化
- type hints 必须写
```

### Flutter 项目

```markdown
## 命令
```bash
flutter pub get     # 安装依赖
flutter run         # 启动
flutter test        # 测试
```

## 规则
- 用 flutter_lints 规则集
- Widget 文件放 widgets/ 目录
```

---

## 相关笔记

- [[Claude Code Harness 架构详解]] — Harness 原理和架构
- [[Claude Code 配置体系全览]] — 五层配置体系
- [[AI 辅助项目初始化：新项目启动全流程]] — 从零搭 CC 项目的 7 层轨道
- [[如何写一个 CC Skill]] — 给项目加自定义 Skill
