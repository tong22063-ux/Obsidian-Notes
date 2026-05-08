# Claude Code 配置体系全览

Claude Code 有五层配置/扩展能力，从内核往外：**Memory → CLAUDE.md → Hook → Plugin → MCP → Skill**。

---

## 一、五层结构图

```
                ┌─────────────┐
                │   Skills     │  ← 最上层：封装的领域能力包
                ├─────────────┤
                │    MCP       │  ← 标准化工具接口（外部能力）
                ├─────────────┤
                │   Plugins    │  ← 行为/质量/风格插件
                ├─────────────┤
                │   Hooks      │  ← 前置/后置拦截
                ├─────────────┤
                │  CLAUDE.md   │  ← 项目级 / 用户级指令
                ├─────────────┤
                │   Memory     │  ← 持久化行为记忆（跨会话）
                └─────────────┘
```

---

## 二、逐层拆解

### Layer 1: Memory 系统

**路径：** `~/.claude/projects/<项目哈希>/memory/`

**是什么：** 文件级持久化记忆。纯 Markdown，不做向量检索。

| 记忆类型 | 说明 | 例子 |
|----------|------|------|
| Feedback | 用户纠正的行为模式 | "别 mock 数据库" |
| User | 用户画像、偏好 | "用户是资深后端" |
| Project | 项目动态、约束 | "merge freeze 到 3/5" |
| Reference | 外部资源指针 | "文档在 /wiki/auth" |

**原理：** 每次会话启动，CC 加载 `MEMORY.md` 索引（不加载正文），需要时按需读取具体条目。

**操作：** `/memory` 或直接说「记住这个：XXX」

---

### Layer 2: CLAUDE.md

**路径：** 项目根 `CLAUDE.md` + 用户级 `~/.claude/CLAUDE.md`

**是什么：** 每次会话自动注入的 Markdown 指令文件。项目规则、工程约束、协作风格都写在这里。

**典型内容：**
- Git 规则（禁止 force push、禁止 .env、提交信息用中文）
- 文件规则（忽略规则、禁止大文件）
- 协作风格（简洁、直接、技术严谨）
- 领域规则（如 Obsidian wikilink 规范）

**与 Memory 的区别：**
- CLAUDE.md = 项目规则（所有人通用）
- Memory = 个人偏好（用户特化）

---

### Layer 3: Hooks

**路径：** `.claude/hooks/` + `.claude/settings.json`

**是什么：** PreToolUse / PostToolUse 拦截器。Shell 脚本，返回 0 放行，返回 2 阻断。

**例子：** `block-dangerous.sh` —— 阻止 `git push --force main`、阻止 `git add .env`、警告 `git add -A`。

**配置：**
```json
{
  "hooks": {
    "PreToolUse": [
      {
        "matcher": "Bash",
        "hooks": [
          { "type": "command", "command": "bash .claude/hooks/block.sh" }
        ]
      }
    ]
  }
}
```

---

### Layer 4: Plugins

**安装路径：** `~/.claude/plugins/cache/<name>/`

**是什么：** 从市场安装的功能包，可包含 hooks、skills、commands、agents。

**来源：** 市场（Marketplace）—— `claude-plugins-official`（Anthropic 官方）

**常用插件：**

| 插件 | 用途 |
|------|------|
| `feature-dev` | 特性开发工作流（spec → plan → tasks → implement） |
| `ralph-loop` | Ralph 质量循环（self-review + fix） |
| `code-review` | 代码审查 |
| `commit-commands` | `/commit` `/pr` 等快捷命令 |
| `security-guidance` | 安全引导 |

**操作：** `/plugin` 打开市场 → 搜索 → 安装

---

### Layer 5: MCP（Model Context Protocol）

**路径：** 项目 `.mcp.json` + `~/.claude/.mcp.json`

**是什么：** 标准化工具接口。通过 stdio/SSE/HTTP 连接外部服务，暴露工具给 CC 调用。

**本质：** 独立进程，CC 通过 JSON-RPC 与它通信。CC 内置工具（Read/Write/Edit/Bash/Glob/Grep）做不到的，MCP 补上。

**例子：**
- `obsidian-tools` — 解析 wikilink、反向链接、标签、断链检测
- `android-studio-assistant` — 打开 Android Studio 项目
- `filesystem` — 文件系统操作
- `github` — GitHub API 操作
- `playwright` — 浏览器自动化

**MCP vs CLI：**

| | MCP | CLI 直接调 |
|---|---|---|
| 标准化 | ✅ JSON-RPC | ❌ 各写各的 |
| 安全 | 白名单工具 | 可执行任意命令 |
| 错误处理 | 结构化 | 字符串解析 |
| 复用 | 一次写到处用 | 每次写 bash 拼命令 |

**决策：** 重复 ≥3 次的操作 → 写 MCP；一次性的 → Bash 直接调。

---

### Layer ∞: Skills

**路径：** `.claude/skills/` 或通过 Plugin 安装

**是什么：** 封装的领域能力包（Markdown 文件 + 可选 eval），本质是「动态 Prompt 注入」。

**结构：**
```
skills/my-skill/
├── SKILL.md        # 核心指令
└── evals/          # 触发评估
    └── trigger_eval.json
```

**Skill vs MCP vs SubAgent：**

| | Skill | MCP | SubAgent |
|---|---|---|---|
| 本质 | Prompt 注入 | 工具接口 | 独立 Agent |
| 能力 | 知识/流程 | 可执行操作 | 完整任务 |
| 上下文 | 共享 | 不消耗 | 隔离 |
| 典型用例 | 安全审计、代码审查 | 文件操作、API 调用 | 并行研究、大型重构 |

---

## 三、分层决策

```
要加新能力 → 先判断属于哪层：

需要执行外部命令/API？          → MCP
需要改变 AI 行为模式？          → CLAUDE.md 或 Memory
需要在特定时机拦截？              → Hook
需要封装知识/流程为可复用包？      → Skill
需要从市场装现成的？              → Plugin
```

---

## 四、当前项目实际配置

| 层 | 内容 |
|----|------|
| Memory | `no-confirmation` `terse-direct` `obsidian-vault` |
| CLAUDE.md | Git 规则、归档规则、风格要求 |
| Hook | `block-dangerous.sh`（PreToolUse） |
| Plugin | `feature-dev` `ralph-loop` + `claude-hud` |
| MCP | `obsidian-tools`（8 工具）`android-studio-assistant`（4 工具） |
| Skill | 7 个可用（security-review-*、sca-ai-denoise、design-review 等） |

---

## 相关笔记

- [[Claude Code Memory 系统详解]] — Memory 深入
- [[AI 核心概念体系]] — MCP / Skill / SubAgent 概念辨析
- [[AI 辅助项目初始化：新项目启动全流程]] — 从零搭 CC 项目
