---
title: Claude Code 架构全景——源码级解析
date: 2026-05-09
tags: [Claude Code, 架构, 源码, MOC]
---

# Claude Code 架构全景——源码级解析

> 基于 CC v2.1.88 源码 1906 个 TypeScript 文件的第一手分析。

---

## 一、物理结构

CC 是一个 **Bun 打包的单文件 TypeScript 项目**，发布到 npm 作为 `@anthropic-ai/claude-code`。

```
npm install @anthropic-ai/claude-code
  → cli.js        (13MB)  打包后的单文件
  → cli.js.map    (57MB)  Source Map，含 1906 个原始源文件
```

**运行时：** `cli.js` 是 Bun 编译的原生可执行文件（不是 Node.js）。你在终端打 `claude`，实际跑的是 `@anthropic-ai/claude-code-darwin-arm64/claude` 这个二进制。

---

## 二、启动流程（cli.tsx → main.tsx）

`src/entrypoints/cli.tsx`（302 行）是一个**轻量级路由器**，设计目标是大部分命令不需要加载 13MB 的完整 bundle。检查顺序：

```
claude --version            → 直接打印版本号（0 imports）
claude --dump-system-prompt → 输出 system prompt 后退出
claude --chrome-native-host → Chrome 扩展
claude --daemon-worker      → 守护进程 Worker
claude remote-control       → 远程控制（Bridge）
claude daemon               → 守护进程
claude ps/logs/attach/kill  → 后台会话管理
claude --worktree --tmux    → Worktree + Tmux
claude update               → 自动更新
claude --bare               → 极简模式
...以上都不匹配...
  → 加载 main.tsx（4683 行核心）
```

**设计原则：** 懒加载。每个 fast path 用 `await import()` 按需加载所需模块，编译时 `feature()` 宏还能做死代码消除（DCE），外部 build 直接砍掉内部功能。

---

## 三、工具系统——CC 的"手"

### 核心接口

所有工具实现同一个 `Tool` 接口（`src/Tool.ts`，792 行）：

```typescript
interface Tool<Input, Output, Progress> {
  name: string                    // 工具名
  call(input, context, canUseTool, parentMessage, onProgress) → ToolResult
  description(input, options) → string   // 动态生成工具描述
  inputSchema: ZodSchema                 // 参数定义
  isReadOnly(input) → boolean            // 是否只读
  isEnabled() → boolean                  // 是否启用
  checkPermissions(input, context) → PermissionResult
  renderToolUseMessage(input, options) → ReactNode  // UI 渲染
  mapToolResultToToolResultBlockParam(output, id) → API 格式
  isConcurrencySafe(input) → boolean     // 能否并发执行
  isDestructive?(input) → boolean        // 是否破坏性操作
  // ... 还有 20+ 个可选方法
}
```

### 工具注册

`src/tools.ts` 的 `getAllBaseTools()` 是所有工具的注册中心：

| 分类 | 工具 |
|------|------|
| **文件** | FileReadTool, FileEditTool, FileWriteTool |
| **搜索** | GlobTool, GrepTool, WebSearchTool, ToolSearchTool |
| **执行** | BashTool, PowerShellTool, REPLTool |
| **Agent** | AgentTool, TaskOutputTool, TaskStopTool |
| **交互** | AskUserQuestionTool, SkillTool |
| **任务** | TaskCreateTool, TaskGetTool, TaskUpdateTool, TaskListTool, TodoWriteTool |
| **会话** | ExitPlanModeV2Tool, EnterPlanModeTool, EnterWorktreeTool, ExitWorktreeTool |
| **通知** | PushNotificationTool, BriefTool |
| **MCP** | ListMcpResourcesTool, ReadMcpResourceTool, MCPTool |
| **其他** | WebFetchTool, NotebookEditTool, MonitorTool, CronCreateTool... |

部分工具通过 `feature()` 宏做编译时死代码消除，外部 build 不包含内部工具（如 TungstenTool、REPLTool、SuggestBackgroundPRTool）。

### 工具如何变成 API 调用

```
LLM 决定调用工具
  → 返回 { type: "tool_use", name: "Read", input: {file_path: "/x"} }
    → Tool.call(input, context)
      → 返回 { data: ..., newMessages: [...] }
        → mapToolResultToToolResultBlockParam(data) → { type: "tool_result", ... }
          → 作为 user message 发回 API
```

---

## 四、Skill 系统——CC 的"技能"

### 什么是 Skill

Skill 本质上是一个 **Markdown 文件**，通过 YAML frontmatter 声明元数据：

```markdown
---
name: vault-doctor
description: 诊断 Obsidian 仓库健康度
user-invocable: true
allowed-tools: [Read, Glob, Grep, Bash, Write, Edit]
---

# 仓库体检医生

Phase 1: 扫描...
Phase 2: 诊断...
```

CC 用 `SkillTool` 把它作为一个"可调用的自定义提示"注入到对话中。

### 加载来源（5 层，按优先级）

```
1. managed   → ~/.claude/.claude/skills/     （远程管控）
2. user      → ~/.claude/skills/              （用户全局）
3. project   → .claude/skills/                （项目级）
4. additional → --add-dir 指定的目录
5. legacy    → .claude/commands/              （旧版命令目录）
```

同名 Skill 按首次加载优先，用 `realpath` 解析符号链接去重。

### 动态发现

当工具操作文件时（如 Read、Edit、Write），CC 沿文件路径向上遍历，查找 `.claude/skills/` 目录——这就是为什么你在子目录放 skill 也能被自动发现。

### 条件 Skill

Skill 可以声明 `paths` frontmatter，只有匹配的文件被操作时才激活：

```yaml
paths:
  - "*.py"
  - "tests/**"
```

---

## 五、权限系统

权限检查发生在两个层面：

### 工具级权限（Tool.checkPermissions）

每个工具自己实现 `checkPermissions()`，返回：
```typescript
{ behavior: "allow", updatedInput: input }   // 允许
{ behavior: "deny",  message: "..." }        // 拒绝
{ behavior: "ask",   message: "..." }        // 需要问用户
```

### 全局权限规则（settings.json）

```json
{
  "permissions": {
    "allow": ["Read(*)", "Glob(*)"],
    "deny":  ["Bash(sudo *)", "Edit(**/*.env)"],
    "ask":   ["WebFetch(*)"]
  },
  "additionalWorkingDirectories": ["/tmp"]
}
```

### 权限决策流

```
工具调用 → 1a. 检查全局 deny 规则 → 命中则拒绝
        → 1b. 检查全局 allow 规则 → 命中则允许
        → 2.  检查工具自身 checkPermissions()
        → 3.  运行 PreToolUse hooks
        → 4.  检查权限模式（default/acceptEdits/session/plan）
        → 5.  需要用户确认则弹出对话框
```

---

## 六、Hook 系统——CC 的"反射"

9 种 Hook 事件（`src/types/hooks.ts`）：

| 事件 | 触发时机 |
|------|---------|
| `PreToolUse` | 工具执行前——可以修改参数或拒绝 |
| `PostToolUse` | 工具执行后——可以修改结果 |
| `PreCompact` | 上下文压缩前 |
| `PostCompact` | 上下文压缩后 |
| `SessionStart` | 会话启动 |
| `SessionEnd` | 会话结束 |
| `UserPromptSubmit` | 用户提交消息前 |
| `Notification` | 桌面通知 |
| `Stop` | Agent 停止 |

每个 Hook 可以在 settings.json 或 skill frontmatter 中定义，也可以用正则匹配特定工具：

```json
{
  "hooks": {
    "PreToolUse": [
      {
        "matcher": "Bash(sudo *)",
        "hooks": [{ "type": "command", "command": "echo 'sudo blocked'" }]
      }
    ]
  }
}
```

---

## 七、Agent 系统——CC 的"分身"

### SubAgent 调用

当 CC 用 `AgentTool`（即 Task 工具），它创建一个**子上下文**（`createSubagentContext`），分叉一个独立对话去完成任务，完成后把结果返回主线程。

关键区别：
- **主线程：** 有完整 UI，能问用户问题，权限交互
- **SubAgent：** 静默运行，`shouldAvoidPermissionPrompts=true`，权限不足直接失败
- **Async Agent：** 通过 `TaskOutputTool` 输出的后台任务

### Coordinator 模式

当启用协调模式时，CC 变成一个"工头"——它自己不写代码，而是派出多个 Worker Agent 并行干活，用 `SendMessageTool` 通信，用 `TaskStopTool` 控制。

---

## 八、Settings 三层合并

```
~/.claude/settings.json          ← 用户全局（低优先级）
  ↓ merge
.claude/settings.json            ← 项目级（中优先级）
  ↓ merge
.claude/settings.local.json      ← 本地覆盖（高优先级，在 .gitignore）
```

合并逻辑在 `src/utils/settings/` 下，对不同 key 有不同合并策略——有的覆盖，有的追加。

---

## 九、完整运行时全景

```
用户输入 "帮我改 bug"
  │
  ├─ UserPromptSubmit Hook 触发
  │
  ├─ CC 组装 System Prompt:
  │   ├─ Base system prompt（内嵌常量）
  │   ├─ Custom system prompt（CLAUDE.md 内容 + --append-system-prompt）
  │   ├─ Tool descriptions（所有可用工具的 JSON Schema）
  │   ├─ Environment info（OS, Shell, CWD, Date）
  │   ├─ Skill descriptions（name + description + whenToUse）
  │   └─ Memory files（系统记忆 + 项目记忆 + 自动记忆）
  │
  ├─ 发送到 Anthropic API（含 conversation history）
  │
  ├─ API 返回:
  │   ├─ Text → 流式打印到终端
  │   ├─ Tool Use → 执行工具调用
  │   └─ Stop → 等待用户下一条消息
  │
  ├─ 工具执行:
  │   ├─ 检查权限（deny → allow → tool.checkPermissions → hooks）
  │   ├─ 执行 call()
  │   ├─ 渲染 UI（renderToolUseMessage / renderToolResultMessage）
  │   └─ 结果序列化回 API
  │
  └─ 循环，直到模型不再调用工具
```

---

## 十、几个源码验证的有趣细节

1. **`--bare` 模式**几乎把所有高级功能砍掉——只保留 Bash + Read + Edit，Skills 全不载入
2. **文件读取去重**：CC 记录每次 Read 的 (path, offset, limit, mtime)，重复读取同一个范围直接返回 `file_unchanged` 桩，省 18% 的 `cache_creation` token
3. **macOS 截图兼容**：macOS 不同版本用不同空格字符（常规空格 vs 窄空格 U+202F），FileReadTool 会自动尝试两个版本
4. **图片 token 预算**：Read 图片时先标准压缩，超 token 预算就激进压缩，再不够降级到 400×400 JPEG quality 20
5. **Skill 执行安全性**：MCP 来源的 Skill 不能执行内联 shell（`!`...``），只信任本地 Skill
6. **设备文件黑名单**：`/dev/zero`、`/dev/random`、`/dev/stdin` 等被硬编码拒绝，防止死锁

---

## 相关笔记

- [[Claude Code 大脑-躯体架构模型]] — 概念模型
- [[Claude Code Harness 架构详解]] — 配置体系
- [[Claude Code 配置体系全览]] — 五层配置
- [[Claude Code 系统学习路线图]] — 学习路径
- [[Claude Code 能帮你做的 20 件事]] — 能力清单
