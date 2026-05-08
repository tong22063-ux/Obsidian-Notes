---
title: AI 辅助项目初始化：新项目启动全流程
date: 2026-05-07
tags:
  - AI工程化
  - Harness
  - Claude Code
  - 项目管理
  - 最佳实践
aliases:
  - 新项目启动检查清单
  - Project Bootstrap
---

# AI 辅助项目初始化：新项目启动全流程

> 当你新开一个项目（或者给现有项目接入 AI 编程助手），第一件事不是写代码，而是**铺轨道**——让 AI 在约束内高效工作，而不是随心所欲。

---

## 总览：铺轨道的层次

```
新项目启动优先级（从上到下，逐步加固）

Layer 0: .gitignore           ← 文件边界（秒级，项目新建第一步）
Layer 1: CLAUDE.md            ← System Prompt（分钟级，定义 AI 行为准则）
Layer 2: .claude/settings     ← 权限白名单（分钟级，控制 AI 能做什么）
Layer 3: .claude/hooks        ← 运行时硬拦截（十分钟级，阻断危险操作）
Layer 4: .harness/            ← 流程规范（半小时级，角色分工 + 任务模板）
Layer 5: Skills               ← 专业能力扩展（按需接入）
Layer 6: MCP (.mcp.json)      ← 外部工具连接（按需接入）
Layer 7: Memory 系统           ← 跨会话持久记忆（持续积累）
```

---

## Layer 0: .gitignore — 第一道边界

**这是创建项目后的第一步。** 不写代码，先画边界。

```gitignore
# OS
.DS_Store
Thumbs.db

# IDE
.idea/
.vscode/settings.json

# Dependencies
node_modules/
.pnpm-store/

# Environment
.env
.env.local
.env.*.local
*.key
*.pem
credentials.json

# AI Assistant（根据实际需求调整）
.claude/settings.local.json
.agents/

# Build
dist/
build/
.next/
```

关键原则：
- `.env` 和凭证文件必须 gitignore ——不要等 hooks 拦截，直接不让进版本控制
- 区分哪些 AI 配置要共享（`settings.json`、`CLAUDE.md`）哪些要本地（`settings.local.json`）
- 二进制文件和大文件尽早加入

---

## Layer 1: CLAUDE.md — System Prompt

**位置：** 项目根目录 `CLAUDE.md`

**作用：** AI 每次会话自动读取，作为顶层行为准则注入上下文。

### 最小可用模板

```markdown
# 项目名称

一句话描述这个项目是干什么的。

---

## A. 项目结构

- `src/` — 源代码
- `docs/` — 文档
- `tests/` — 测试
- `.claude/` — AI 配置

---

## B. 工程约束

### Git 规则

- 禁止 force push 到 main
- 禁止提交 .env 或凭证文件
- 提交信息用中文，说明 WHY
- 提交后立即推送

### 代码规范

- 使用 TypeScript 严格模式
- 命名：camelCase 变量，PascalCase 组件
- 每个文件不超过 300 行
- 公开 API 必须有 JSDoc

### 质量门禁

提交前：
1. `pnpm lint` 通过
2. `pnpm test` 通过
3. git diff --stat 确认变更范围

---

## C. 协作风格

- 简洁、直接、技术严谨
- 先理解再动手，不确定就问
- 实现完成后主动验证
```

### 进阶写法

| 章节 | 作用 | 示例 |
|------|------|------|
| **项目结构** | 让 AI 知道文件在哪 | `src/` 源码, `docs/` 文档, `tests/` 测试 |
| **技术栈声明** | 避免 AI 推荐不匹配的方案 | "React 18 + TypeScript + Tailwind" |
| **代码规范** | 约束 AI 的输出风格 | 命名约定、文件长度上限、注释要求 |
| **Git 规则** | 约束 AI 的版本操作 | 禁止 force push、commit message 格式 |
| **禁止事项** | 明确 AI 不能做的事 | 不能改构建配置、不能引入新依赖不加讨论 |
| **自动归档规则** | AI 自动沉淀知识 | 对话产生有价值的结论 → 归档到 docs/决策记录/ |

### CLAUDE.md 的变体

| 文件 | 作用 | 加载方式 |
|------|------|----------|
| `CLAUDE.md` | 项目全员共享规则 | 自动 |
| `CLAUDE.local.md` | 个人本地规则（不提交 git） | 需开启 local settings |
| `.claude/rules/` | 模块化规则文件 | 自动扫描目录 |
| `~/.claude/CLAUDE.md` | 全局个人规则（所有项目生效） | 自动 |

> **建议：** CLAUDE.md 保持专注，别写成百科全书。500 行以内，过于冗长反而被压缩/忽略。

---

## Layer 2: .claude/settings — 权限白名单

**位置：**
- `.claude/settings.json` — 项目共享权限（进 git）
- `.claude/settings.local.json` — 个人本地覆盖（不进 git）

### settings.json（团队共享）

```json
{
  "permissions": {
    "allow": [
      "Bash(git:*)",
      "Bash(npm:*)",
      "Bash(npx:*)",
      "Bash(pnpm:*)",
      "Bash(node:*)"
    ],
    "deny": [
      "Bash(git push --force:*)",
      "Bash(rm -rf:*)",
      "Read(.env)",
      "Read(.env.local)"
    ]
  }
}
```

### settings.local.json（个人本地）

```json
{
  "permissions": {
    "allow": [
      "Bash(curl:*)",
      "Bash(python3:*)",
      "WebSearch",
      "WebFetch(domain:github.com)",
      "Edit(/src/**)",
      "Write(/src/**)",
      "Read(/src/**)"
    ],
    "defaultMode": "acceptEdits"
  },
  "enabledMcpjsonServers": [],
  "disabledMcpjsonServers": []
}
```

### 权限规则速查

| 规则 | 效果 |
|------|------|
| `Bash` 或 `Bash(*)` | 允许所有 Bash 命令 |
| `Bash(npm test *)` | 只允许 `npm test ...` |
| `Bash(npm:*)` | 等价于 `Bash(npm *)`，匹配所有 npm 子命令 |
| `Read(/src/**)` | 允许读 `src/` 下所有文件 |
| `Read(.env)` | 允许读 `.env`（相对当前目录） |
| `deny` 中的规则 | **绝对优先**，任何 allow 都无法覆盖 |

### 权限模式（defaultMode）

| 模式 | 效果 | 适用场景 |
|------|------|----------|
| `default` | 首次使用每个工具需要确认 | 新项目、敏感项目 |
| `acceptEdits` | 文件编辑和常见 fs 操作自动通过 | 日常开发迭代 |
| `plan` | 只读，不编辑文件 | 探索代码、设计方案 |
| `dontAsk` | 只允许 allow 列表中的操作 | CI/脚本环境 |
| `auto` | 后台安全检查，无需手动确认 | 信任度高的长期任务 |
| `bypassPermissions` | 跳过所有检查 ⚠️ | 仅限隔离容器/VM |

> **建议：** 项目初期用 `default` 或 `acceptEdits`，别一上来就 `bypassPermissions`。

---

## Layer 3: .claude/hooks — 运行时硬拦截

**Claude.md 的文字约束是「建议」，Hook 是「强制」。**

### 目录结构

```
.claude/hooks/
├── block-dangerous.sh    # PreToolUse: 拦截危险命令
├── check-diff.sh         # PostToolUse: 提交后检查
└── session-init.sh       # SessionStart: 环境初始化（可选）
```

### settings.json 注册 hooks

```json
{
  "hooks": {
    "PreToolUse": [
      {
        "matcher": "Bash",
        "hooks": [{ "type": "command", "command": "bash .claude/hooks/block-dangerous.sh" }]
      }
    ],
    "PostToolUse": [
      {
        "matcher": "Bash",
        "hooks": [{ "type": "command", "command": "bash .claude/hooks/check-diff.sh" }]
      }
    ]
  }
}
```

### 核心 Hook 示例：block-dangerous.sh

```bash
#!/bin/bash
# 拦截危险 Bash 命令，stdin 接收 JSON

INPUT=$(cat)
COMMAND=$(echo "$INPUT" | python3 -c "import sys,json; print(json.load(sys.stdin).get('tool_input',{}).get('command',''))")

# 规则 1: 拦截 force push 到 main/master
if echo "$COMMAND" | grep -qE 'git push.*(-f|--force).*(main|master)'; then
  echo "人类审查要求: 禁止 force push 到 main/master"
  exit 2
fi

# 规则 2: 拦截提交 .env 等敏感文件
if echo "$COMMAND" | grep -qE 'git add.*\.(env|key|pem)'; then
  echo "人类审查要求: 禁止提交凭证文件"
  exit 2
fi

# 规则 3: 拦截 rm -rf 危险路径
if echo "$COMMAND" | grep -qE 'rm -rf\s+(/|~|/home)'; then
  echo "人类审查要求: 禁止删除系统目录"
  exit 2
fi

exit 0  # 放行
```

**退出码含义：**

| 退出码 | 效果 |
|--------|------|
| `exit 0` | 放行，继续执行 |
| `exit 2` | 阻断，命令不执行，显示 stderr 给 AI |

### Hook 事件类型

| 事件 | 触发时机 | 典型用途 |
|------|----------|----------|
| `PreToolUse` | 工具调用**前** | 拦截危险命令、权限检查 |
| `PostToolUse` | 工具调用**后** | 审计日志、结果校验、自动修复 |
| `SessionStart` | 会话启动时 | 环境检查、加载额外上下文 |
| `PreCompact` | 上下文压缩前 | 保存关键信息防止被丢弃 |
| `Notification` | 通知发送前 | 自定义通知内容 |

> **建议：** 先上 PreToolUse 拦截危险操作，这是投入产出比最高的 hook。PostToolUse 等熟悉后再加。

---

## Layer 4: .harness/ — 流程规范层

**让 AI 有角色分工意识，不只是"一个助手"。**

### 目录结构

```
.harness/
├── agents/
│   ├── architect.md    # 架构师角色定义
│   ├── engineer.md     # 工程师角色定义
│   └── tester.md       # 测试角色定义
├── templates/
│   ├── feature.md      # 功能开发任务模板
│   ├── bugfix.md       # Bug 修复任务模板
│   └── refactor.md     # 重构任务模板
├── plans/              # 计划文档存档（git tracked）
└── README.md           # Harness 体系说明
```

### Agent 角色定义模板（architect.md）

```markdown
# Architect（架构师）

## 角色定位
你是项目的技术架构决策者。你设计系统结构、定义接口契约、做出技术选型。

## 职责范围
- 分析需求，识别核心领域模型
- 设计模块划分和接口边界
- 做技术选型和 trade-off 决策
- 输出架构方案文档，含关键设计理由

## 行为约束
- 不写具体实现代码（那是 Engineer 的工作）
- 不做测试验证（那是 Tester 的工作）
- 每个决策必须有 WHY，不能只说"最佳实践"
- 方案要写清楚假设和约束条件

## 输出格式
1. 需求理解（一句话总结核心问题）
2. 领域模型（关键实体和关系）
3. 模块划分（每个模块的职责和边界）
4. 接口契约（关键 API 签名和数据结构）
5. 技术选型与理由
6. 风险点和缓解措施
```

### 任务模板（feature.md）

```markdown
# Feature: [功能名称]

## 目标
一句话描述这个功能要解决什么问题。

## 背景
为什么需要这个功能？用户/业务侧的需求是什么？

## 验收标准
- [ ] 场景 A: 用户做了 X，系统应该 Y
- [ ] 场景 B: 边界情况 Z 应该被正确处理

## 设计要点
- 涉及哪些模块/文件
- 关键数据结构变化
- 新增/修改的 API

## 实现步骤
1. [ ] Step 1
2. [ ] Step 2

## 测试计划
- [ ] 单元测试覆盖核心逻辑
- [ ] 集成测试覆盖关键路径
- [ ] 手动测试覆盖边界情况

## 上线 Checklist
- [ ] 代码 Review 通过
- [ ] 所有测试通过
- [ ] 文档已更新
```

### 工作流

```
需求 → Architect → 架构方案 → Engineer → 实现代码 → Tester → 质量报告
         │              │             │              │            │
         └── 设计       └── 审核      └── 实现       └── 验证     └── 回归
```

> **建议：** 不需要一开始就用完整的三角色流水线。小项目可以从 Engineer 单角色开始，复杂项目再加入 Architect 和 Tester。

---

## Layer 5: Skills — 专业能力扩展

**Skills 是封装的专业能力单元，AI 按需加载。**

### 内置 Skill 概念

Skill = Skill.md（角色 + 任务 + 规则）+ Meta data（标签匹配）+ References（参考资料）+ Scripts（可执行工具）

### 在项目中安装 Skills

```bash
# 查看可用 skills
npx skills list

# 安装 skill
npx skills add <skill-name>

# 项目级别安装（存入 .claude/skills/）
npx skills add <skill-name> --local
```

### 推荐的通用 Skills

| Skill | 用途 | 何时安装 |
|-------|------|----------|
| `design-review` | 审查设计方案是否有幻觉 | 有架构/设计产出时 |
| `writing-plans` | 写实现计划 | 需要分步实施时 |
| `test-driven-development` | TDD 驱动开发 | 注重代码质量 |
| `verification-before-completion` | 完成前验证 | 防止提交未验证的代码 |
| `requesting-code-review` | 自查代码质量 | 提交前自审 |
| `systematic-debugging` | 系统化调试 | 排查复杂 bug |

### Skill vs SubAgent

| | Skill | SubAgent |
|------|-------|----------|
| 本质 | 加载专业提示词+规则到当前上下文 | 独立会话，独立上下文窗口 |
| 上下文 | 共享当前上下文 | 隔离，互不干扰 |
| 适用场景 | 给当前 AI 加能力（如"用 TDD 方式写代码"） | 并行执行独立子任务（如"你去探索项目结构，我去分析性能"） |
| 配置 | `SKILL.md` | `.claude/agents/*.md` |

> **建议：** 优先用 Skills 增强当前 AI 能力。当任务可分解为互不依赖的独立子任务时，用 SubAgents。

---

## Layer 6: MCP (.mcp.json) — 外部工具连接

**MCP 让 AI 可以操作那些没有 CLI 接口的软件（文件系统、数据库、浏览器等）。**

### .mcp.json 示例

```json
{
  "mcpServers": {
    "filesystem": {
      "type": "stdio",
      "command": "npx",
      "args": ["-y", "@anthropic/mcp-filesystem", "/path/to/project"],
      "env": {}
    },
    "github": {
      "type": "stdio",
      "command": "npx",
      "args": ["-y", "@anthropic/mcp-github"],
      "env": {
        "GITHUB_TOKEN": "${GITHUB_TOKEN}"
      }
    }
  }
}
```

### 常用 MCP Server

| Server | 用途 | 配置难度 |
|--------|------|----------|
| `@anthropic/mcp-filesystem` | 安全的文件系统操作 | 低 |
| `@anthropic/mcp-github` | GitHub API 操作（PR、Issue） | 中 |
| `@anthropic/mcp-postgres` | 数据库查询 | 中 |
| `@anthropic/mcp-browser` | 浏览器自动化 | 高 |

### MCP vs CLI

| | MCP | CLI |
|------|-----|-----|
| 何时用 | 软件没有原生 CLI、需要结构化输出、需要跨 Agent 复用 | 软件已有 CLI，直接调用更快 |
| 输出格式 | 结构化 JSON | 纯文本 |
| 工具发现 | Server 自描述 `tools/list` | 靠 man/文档 |

> **规则：** 如果工具已有 CLI，直接调 CLI（在 settings.json 的 allow 里加对应 Bash 规则）。没有 CLI 的软件才考虑 MCP。

---

## Layer 7: Memory 系统 — 跨会话持久记忆

**Claude Code 的文件级记忆系统，让 AI 在下次会话还能记住你。**

### 记忆类型

| 类型 | 存储位置 | 内容 | 加载方式 |
|------|----------|------|----------|
| **User Memory** | `~/.claude/memory/` | 用户偏好、个人信息 | 每次会话自动加载 |
| **Project Memory** | `.claude/memory/` | 项目约定、架构决策 | 该项目会话自动加载 |
| **Feedback Memory** | CC 内部 | 你对 AI 输出的修正偏好 | 跨所有会话生效 |
| **Reference Memory** | `.claude/memory/` | 大段参考文档 | `#include` 语法手动引用 |

### 创建记忆

```
# 对话中直接说
"记住：这个项目用 pnpm 而不是 npm"
"记住：API 基础路径是 /api/v2"
"记住：测试必须用 vitest，不要用 jest"

# AI 会自动归档到对应 memory 文件
```

### MEMORY.md 索引

CC 维护一个 `MEMORY.md` 索引文件，仅加载 matches 当前任务关键的记忆，避免上下文浪费。

### 记忆 vs CLAUDE.md

| | CLAUDE.md | Memory |
|------|-----------|--------|
| 写入方式 | 手动编辑 | AI 自动生成 |
| 内容性质 | 静态规则、"宪法" | 动态积累、"经验" |
| 适用场景 | 代码规范、Git 规则、协作风格 | 项目约定、用户偏好、临时决策 |
| 生命周期 | 随项目长期存在 | 持续增长，可清理 |

> **建议：** 静态规则写 CLAUDE.md，动态经验用 memory。不要让 CLAUDE.md 无限膨胀。

---

## 可选增强

### Git Hooks（原生防线）

`.claude/hooks/` 只拦截 Claude Code 内的操作，用户在终端直接执行不受影响。**加 Git 级 hooks 做双重保险：**

```bash
# .git/hooks/pre-push
#!/bin/bash
# 阻止直接 push 到 main
current_branch=$(git rev-parse --abbrev-ref HEAD)
if [ "$current_branch" = "main" ]; then
  echo "❌ 禁止直接 push 到 main，请使用 PR"
  exit 1
fi
```

### Custom Commands（自定义斜杠命令）

```
.claude/commands/
├── review.md     # /review → 代码评审
├── deploy.md     # /deploy → 部署流程
└── weekly.md     # /weekly → 周报生成
```

### Output Styles（输出样式）

```
.claude/output-styles/
├── concise.md    # 简洁模式
└── detailed.md   # 详细模式
```

### Plugins（社区插件生态）

```bash
claude plugin install <plugin-name>
```

---

## 启动顺序建议

### 最小可行方案（5 分钟）

适合：个人小项目、快速验证原型

```
1. .gitignore            ← 文件边界
2. CLAUDE.md             ← 最基本的项目描述 + Git 规则
3. .claude/settings.local.json  ← allow 常用操作
```

### 标准方案（30 分钟）

适合：中等规模项目、2-5 人团队

```
1. .gitignore
2. CLAUDE.md             ← 完整的三段式（结构 + 约束 + 风格）
3. .claude/settings.json ← 团队共享权限
4. .claude/settings.local.json ← 个人本地权限
5. .claude/hooks/ + settings.json hook 注册 ← PreToolUse 至少拦截 force push + .env
6. .harness/agents/ + templates/  ← 角色分工 + 任务模板
```

### 完整方案（1-2 小时）

适合：正式项目、5+ 人团队、有合规要求

```
1-6 同上
7. .git/hooks/           ← Git 原生 pre-push/pre-commit
8. .claude/commands/     ← 自定义斜杠命令
9. Skills 安装            ← 按需（TDD、code-review、design-review 等）
10. .mcp.json            ← 连接外部工具
11. .claude/memory/      ← 项目记忆种子文件
12. .claude/output-styles/ ← 统一输出格式
13. CLAUDE.local.md      ← 团队成员各自定制
```

---

## 初始化脚本模板

把常用初始化操作写成脚本，新项目一键生成骨架：

```bash
#!/bin/bash
# init-harness.sh — 新项目 Harness 骨架生成

PROJECT_NAME=${1:-"my-project"}
echo "🚀 初始化 $PROJECT_NAME 的 Harness 骨架..."

# Layer 0: .gitignore
cat > .gitignore << 'GITIGNORE'
.DS_Store
node_modules/
.env
.env.*.local
*.key
dist/
.claude/settings.local.json
GITIGNORE

# Layer 1: CLAUDE.md
cat > CLAUDE.md << CLAUDEMD
# $PROJECT_NAME

## 项目结构
- src/ — 源代码
- docs/ — 文档
- tests/ — 测试

## 工程约束
- 禁止 force push 到 main
- 禁止提交 .env 或凭证文件
- 提交信息用中文，说明 WHY
- 提交后立即推送

## 协作风格
- 简洁、直接、技术严谨
CLAUDE.md

# Layer 2: settings
mkdir -p .claude
cat > .claude/settings.json << 'SETTINGS'
{
  "permissions": {
    "allow": [
      "Bash(git:*)",
      "Bash(npm:*)",
      "Bash(npx:*)"
    ],
    "deny": [
      "Bash(git push --force:*)",
      "Read(.env)"
    ]
  }
}
SETTINGS

# Layer 3: hooks
mkdir -p .claude/hooks
cat > .claude/hooks/block-dangerous.sh << 'HOOK'
#!/bin/bash
INPUT=$(cat)
COMMAND=$(echo "$INPUT" | python3 -c "import sys,json; print(json.load(sys.stdin).get('tool_input',{}).get('command',''))")
if echo "$COMMAND" | grep -qE 'git push.*(-f|--force).*(main|master)'; then
  echo "禁止 force push 到 main/master"
  exit 2
fi
if echo "$COMMAND" | grep -qE 'git add.*\.env'; then
  echo "禁止提交 .env 文件"
  exit 2
fi
exit 0
HOOK
chmod +x .claude/hooks/block-dangerous.sh

# Layer 4: harness
mkdir -p .harness/{agents,templates,plans}
touch .harness/plans/.gitkeep

echo "✅ Harness 骨架初始化完成"
echo "   别忘了编辑 CLAUDE.md 补充项目具体信息"
```

---

> **核心原则：先铺轨道，再开车。**
> 轨道不是一成不变的——随着项目演进，不断调整 CLAUDE.md、收紧 hooks、优化 settings。好的 Harness 是**长出来的**，不是一次性设计出来的。

---

## 相关笔记

- [[AI 核心概念体系]] — AI 概念 + 工程术语的统一入口
- [[AI Agent 从基础搭建到落地闭环的全流程、核心逻辑及实操避坑方法]] — Agent 架构实战
- [[AI 编码规范化落地实践]] — Harness 在团队中的落地
- [[Claude Code Memory 系统详解]] — Memory 系统深入
