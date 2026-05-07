

---

## 一、上下文管理

三大重点：

1. **上下文隔离**
2. **按需注入**
3. **上下文压缩**

---

## 二、Prompt 类型

| 类型 | 说明 |
|------|------|
| System Prompt | 偏好、人物设定等配置，始终存在于上下文中 |
| User Prompt | 用户输入的内容 |

---

## 三、核心概念

### 大模型（LLM）

只懂知识、会推理、纯文本。

### Agent（智能体）

```
Agent = LLM + 联网 + 工具调用
Agent = LLM + tool
```

Agent 就是架在 User 和 LLM 中间的一层智能中间件。

**Claude Code** 就是一个标准的、完整的 Agent。

### RAG（Retrieval-Augmented Generation，检索增强生成，私域模型）

通过语义匹配从向量库召回信息，将其加入上下文，从而增强生成可靠性。搜索本地文档 / 私有数据库，底层用向量数据库。

### MCP（Model Context Protocol）

一种协议，连接 Agent ↔ 各类异构 Tools / 插件 / 外部服务。核心目的：**标准化/互操作性**（让不同 LLM 应用都能通过同一接口调同一个工具），不是安全机制。

MCP 主要用来给大模型「适配图形化复杂软件」——当软件本身没有文本原生的调用方式（如 GUI 软件），通过 MCP 给它包一层标准化的可调用接口。如果工具本身已经是 CLI 形态，Agent 可以直接调用，**不需要经过 MCP**。

> **误区澄清：** 有人误以为「CLI 必须通过 MCP 来调用，确保安全」。实际上 MCP 解决的是 **N×M 集成问题**（N 个 Agent × M 个工具 = 各写各的适配层），不是安全问题。Agent 调 CLI 的安全靠的是：Agent 自身的权限模型、沙箱隔离、system prompt 约束、用户审批机制，而不是 MCP。

### Function Calling

大模型侧的结构化输出约定，Agent 对大模型回答的格式要求。

---

## 四、工具 & 框架

### LangChain

大模型开发中用来**编程编排工作流**的框架。

### Workflow

低代码版的 LangChain，不用写代码就能搭建大模型任务流程。

### Skill

把各类提示词、规则、能力说明统一写到 `SKILL.MD` 文件里，让 Agent **按需加载、按需启用**对应能力。

### SubAgent（子智能体）

核心是**上下文隔离**——新开独立的上下文窗口，各自用独立配置 / 文件，不共用同一份能力文档，互不干扰。

### OpenClaw（龙虾）

底层本质：**Agent + 定时任务 + 条件触发**，实现大模型任务自动调度、自动运行。

---

## 五、Agent 调用工具的两条路径：MCP vs CLI

Agent 调用外部工具和服务，有两条**独立、可并行**的路径，不存在「谁经过谁」：

```
Agent ──→ CLI 工具（直接调用，无需中间协议）
  │
  └──→ MCP 协议 ──→ GUI 软件 / 复杂服务（通过 MCP 包一层标准接口后调用）
```

| 路径 | 适用场景 | 关系 |
|------|----------|------|
| **CLI 直接调用** | CLI 工具是本就可以被 Agent 原生调用的文本接口 | **不需要 MCP** |
| **MCP 协议** | 提供结构化 JSON 输出、自描述、远程调用、跨 Agent 复用 | **标准化/规模化地调用** |

未来大模型的普及会推动更多软件场景推出 CLI 版本。但 CLI 和 MCP 各司其职：**CLI 负责可调用，MCP 负责规模化可调用**——两者长期共存。

---

### 常见误区：CLI 必须经过 MCP 调用才安全？

❌ **错误认知：** CLI 工具必须通过 MCP 协议来调用，以确保安全性。

✅ **实际情况：**

- MCP 的核心目的是**标准化**，不是安全。它解决的是「N 个 Agent × M 个工具」的接口统一问题。
- Agent 调用 CLI 的安全来自：
  - Agent 自身的权限控制（白名单/黑名单）
  - 操作系统级沙箱隔离
  - System Prompt 行为约束
  - 用户审批/确认机制
- MCP 本身并不提供安全保护——MCP Server 被攻破一样能执行危险操作，跟 CLI 直接调用没有本质区别。
- **举例：** Claude Code 的 Bash 工具直接执行 shell 命令，不经过 MCP。它的安全靠的是权限控制 + 用户确认。

---

### 如果所有软件都支持 CLI，MCP 会被淘汰吗？

❌ **不会。** 即使 CLI 全面普及，MCP 仍然有 CLI 无法替代的价值：

**CLI 解决「能不能调」，MCP 解决「好不好调、能不能规模化地调」。**

| 维度 | CLI（即便全面普及） | MCP |
|------|---------------------|-----|
| 输出格式 | 纯文本/字符串，各工具格式不同 | **结构化 JSON**，LLM 解析可靠 |
| 工具发现 | 没有统一发现机制（靠 man/文档） | Server 自描述（`tools/list`） |
| 跨 Agent 复用 | 每个 Agent 各自写调用适配 | 写一次，所有 MCP Agent 共用 |
| 远程调用 | 不直接支持 | SSE/Streamable HTTP，工具可部署远端 |
| 生态互通 | 各家 CLI 是孤立的 | 不同 Agent、不同工具讲同一门语言 |

**结论：** 全面 CLI 化之后，简单场景 CLI 直调更快，复杂场景 MCP 更好。两者不是谁淘汰谁，而是**分工不同、长期共存**。


## 六、Harness & Hooks（Agent 工程约束层）

### Harness Engineering

Harness 是给 Agent 项目加的**工程约束体系**，不是一行代码，而是一套「脚手架」——让 Agent 在约束内工作，而不是随心所欲。

| 组件 | 形式 | 作用 |
|------|------|------|
| **CLAUDE.md** | 项目根目录 Markdown | 系统级提示词：知识管理规则、工程约束、协作风格——Agent 每次会话自动读取 |
| **.harness/** | 项目根目录文件夹 | 角色定义（architect/engineer/tester）+ 任务模板（feature/bugfix/refactor）+ 计划存档 |
| **.claude/hooks/** | 项目配置目录下的脚本 | **运行时硬拦截**——Shell 脚本，在 Agent 执行命令前自动运行 |
| **.claude/settings.json** | 项目配置文件 | 将 hooks 挂载到特定事件（PreToolUse、PostToolUse 等） |

### Hooks（运行时拦截）

Hooks 是 Harness 体系的**强制执行层**。CLAUDE.md 的文字约束是「建议」，Hook 是「强制」。

**工作机制：**

```
Agent 准备执行命令
        │
        ▼
   PreToolUse Hook 触发
        │
        ├── exit 0 → 放行，命令执行
        │
        └── exit 2 → 阻断，命令不执行
```

**支持的 Hook 事件：**

| 事件 | 触发时机 | 典型用途 |
|------|----------|----------|
| `PreToolUse` | 工具调用**前** | 拦截危险命令（force push、.env 提交） |
| `PostToolUse` | 工具调用**后** | 审计日志、结果校验 |
| `SessionStart` | 会话启动时 | 环境检查、上下文注入 |
| `PreCompact` | 上下文压缩前 | 保存关键信息防止被压缩丢弃 |

**实际例子：** `.claude/hooks/block-dangerous.sh` 在每次 Bash 命令执行前检查——如果匹配 `git push --force main` 或 `git add .env` 就返回 exit 2，命令被直接拦截，不会执行。

### Harness 的分层防御

```
Layer 1: CLAUDE.md          → 文字约束（Agent 自觉遵守）
Layer 2: .harness/agents/   → 角色边界（architect/engineer/tester 各司其职）
Layer 3: hooks/             → 硬拦截（exit 2 直接阻止危险命令）
Layer 4: settings.json      → 权限白名单（只允许列表内的操作）
```

四层从软到硬，从建议到强制。

---

- **Coze（字节）**：偏「**零代码聊天机器人 / Agent 快速搭建**」，适合快速做对话类应用，内置很多插件、RAG、工作流，不用管底层 MCP/CLI，点点就能用。
- **Dify（开源）**：偏「**企业级 LLMOps + 工作流编排**」，适合做复杂业务流程、私有化部署、RAG 知识库、多模型串联，更工程化，贴近 Harness Engineering。

共同点：

- 都是给 **Agent / 大模型应用** 用的 “可视化开发工具”；
- 都内置 **RAG、Prompt 管理、插件（Skill）、工作流**；
- 都能调用 **Claude / GPT / 本地模型**；
- 都把你简历里的 **Skill、MCP、CLI、RAG、Harness** 做成了 “可直接用的功能”。

---

![[Pasted image 20260506220923.png]]

![[Pasted image 20260506221201.png]]
