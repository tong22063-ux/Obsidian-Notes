# Claude Code Harness 架构详解

Harness = 套在 Claude Code 外面的**工程化控制面**。它不是一次性的 prompt，而是跨会话持久化、多层协同、自动生效的约束与自动化系统。

> **用大脑-躯体模型理解：** Harness 是刻在 CC 躯体里的"肌肉记忆"和"条件反射"。它让 LLM 大脑在每次新会话中不需要重新认识你—— [[Claude Code 大脑-躯体架构模型]]

---

## 一、Harness 的双重服务对象

Harness 不只约束 AI，也约束**项目本身**。

```
"禁止 force push main"  → 护项目（防止覆盖队友代码）
"禁止提交 .env"         → 护安全（防止凭证泄露）  
"git add -A 警告"       → 护质量（防止误提交）

这些规则跟 AI 无关——就算人手动操作也应该被拦住。
Harness 把项目工程规范 "翻译" 给了 AI，让 AI 也不能违反。
```

**所以 Harness = 项目工程规范的形式化表达，AI 只是消费者之一。**

---

## 二、大 Harness 与小 Harness

```
~/.claude/                    ← 「大 Harness」全局
├─ settings.json              所有项目共用
├─ projects/<hash>/memory/   按项目分区的个人记忆
├─ plugins/                   全局安装
└─ session-env/               会话环境变量

项目/.claude/                  ← 「小 Harness」项目级
├─ settings.json              团队共享配置（提交 git）
├─ settings.local.json        个人覆盖（不提交）
├─ hooks/                     项目级 hook 脚本
├─ memory/                    团队共享记忆（可选提交）
└─ agents/                    自定义 agent
```

**加载顺序（后加载覆盖前面的）：**

```
~/.claude/settings.json         ← 大 Harness 打底
       ↓
项目/.claude/settings.json      ← 小 Harness 团队层
       ↓
项目/.claude/settings.local.json ← 小 Harness 个人层（最高优先级）
```

**类比：**
- 大 Harness = 操作系统设置（全局字体、默认浏览器）
- 小 Harness = 项目的 `.vscode/settings.json`（项目特定的缩进、Python 路径）

你全局设了 `bypassPermissions`，项目 local 设了 `acceptEdits`——两者不冲突，是层层叠加的关系。

---

## 三、CLAUDE.md vs Memory vs settings.json 的分工

这三者不是同一东西的不同写法，而是**不同层面**的分工：

| 维度 | CLAUDE.md | Memory | settings.json |
|------|-----------|--------|---------------|
| **给谁看** | AI + 人类 | AI | 系统（机器） |
| **生效方式** | 注入 system prompt | 注入 context | 系统强制执行 |
| **约束硬度** | 软（AI 自觉） | 软（AI 参考） | 硬（系统强制执行） |
| **存储位置** | 项目根 | `.claude/memory/` + `~/.claude/.../memory/` | `.claude/settings*.json` |
| **是否 git** | 是 | memory 可提交 | settings.json 可，local.json 不可 |
| **内容性质** | 规范 + 上下文 | 偏好 + 事实 | 配置 + 权限 |
| **跨项目** | 否 | 可以 | 可以 |

### 具体举例

**CLAUDE.md 管这些：**
- Karpathy 学习法规则
- Git 规则（禁止 force push、禁止 .env）
- 提交信息用中文
- 笔记用 wikilink

→ "项目该怎么做"的宪法

**Memory 管这些：**
- 用户偏好 CLI 直接操作
- 解释 AI 概念要从第一性原理出发
- 上次决定用 Ollama 做本地 LLM

→ "我们聊过什么、你是谁"的持久化上下文

**settings.json 管这些：**
- PreToolUse Hook 拦截危险命令（硬阻断）
- permissions.allow 白名单
- 模型选择

→ "系统怎么跑"的机器配置

### 一个操作的三层防线

```
我要执行 rm -rf /important/

1. settings.json 的 permissions.deny
   → "Bash(rm *)" 在 deny 列表 → 🚫 连执行机会都没有

2. PreToolUse Hook (block-dangerous.sh)
   → 正则匹配危险模式 → exit 2 → 🚫 阻断

3. CLAUDE.md 的规则
   → "禁止破坏性操作" → AI 读到后自审 → 🚫 拒绝执行

三层：settings（硬）→ hook（硬）→ CLAUDE.md（软）
```

---

## 四、Settings 三层叠加机制

```
~/.claude/settings.json         # 全局（你的 DeepSeek API + bypassPermissions）
       ↓ 被局部覆盖
.claude/settings.json            # 项目（团队提交）
       ↓ 被局部覆盖
.claude/settings.local.json      # 本地（不提交）
```

**不是全量替换，而是 key 级 merge：**

```json
// ~/.claude/settings.json
{ "permissions": { "defaultMode": "bypassPermissions" }, "theme": "dark" }

// 项目 .claude/settings.local.json  
{ "permissions": { "defaultMode": "acceptEdits" } }

// 最终生效：
{ "permissions": { "defaultMode": "acceptEdits" }, "theme": "dark" }
//                ↑ local 覆盖                     ↑ 全局保留
```

**三层各自职责：**

| 层 | 谁改 | 典型内容 |
|----|------|----------|
| 全局 | 你 | API 密钥、默认模型、主题、全局权限基线 |
| 项目 | 团队 | Hook 配置、MCP 服务器、插件要求 |
| 本地 | 你 | 个人权限偏好、本地路径、调试开关 |

---

## 五、Permissions 系统

权限系统的核心结构：

```json
{
  "permissions": {
    "allow": ["Bash(git *)", "Read", "Write(/MyVault/**)"],
    "deny": ["Bash(rm -rf *)", "Edit(/etc/*)"],
    "ask": ["WebFetch(https://*.internal.com/*)"],
    "defaultMode": "acceptEdits"
  }
}
```

**匹配优先级：deny > allow > ask**

```
一条 Bash 命令进来：
1. 先过 deny 列表 → 命中 → 🚫 直接拒绝
2. 再过 allow 列表 → 命中 → ✅ 直接放行
3. 在 ask 列表中 → ❓ 弹确认框
4. 都不在 → 按 defaultMode 处理
```

**权限规则语法：**
| 格式 | 匹配什么 |
|------|----------|
| `Bash(git *)` | 所有 git 开头的 bash 命令 |
| `Bash(git commit)` | 精确匹配 `git commit` |
| `Write(/MyVault/**)` | 写入 MyVault 下任何文件 |
| `Read` | 所有 Read 操作 |
| `WebFetch(domain:*)` | 任何域名的 WebFetch |

**defaultMode 选项：**
| 模式 | 行为 |
|------|------|
| `default` | 每次弹窗确认 |
| `acceptEdits` | 编辑操作自动接受，其他弹窗 |
| `dontAsk` | 在 allow 列表的自动执行 |
| `bypassPermissions` | 完全跳过权限检查 |
| `plan` | 先规划再执行 |

---

## 六、Hook 系统

Hook 在 CC 生命周期的特定节点执行自定义逻辑。

### 可用事件

| 事件 | 触发时机 | 能做什么 |
|------|----------|----------|
| `PreToolUse` | 工具调用前 | 拦截、修改输入、阻止执行 |
| `PostToolUse` | 工具调用后 | 后处理、格式化、通知 |
| `PostToolUseFailure` | 工具执行失败 | 错误处理、重试 |
| `PreCompact` | 上下文压缩前 | 指定保留内容 |
| `PostCompact` | 压缩完成后 | 清理、记录 |
| `Stop` | 会话结束时 | 清理、通知、日志 |
| `Notification` | 收到通知时 | 自定义通知处理 |
| `SessionStart` | 会话启动时 | 初始化、环境检查 |
| `UserPromptSubmit` | 用户提交消息时 | 预处理用户输入 |

### 三种 Hook 类型

```json
// 1. Command Hook — 执行 shell 命令
{ "type": "command", "command": "bash hook.sh", "timeout": 30 }

// 2. Prompt Hook — 用 LLM 判断
{ "type": "prompt", "prompt": "这个操作安全吗？分析并回答是/否" }

// 3. Agent Hook — 启动子 Agent 验证
{ "type": "agent", "prompt": "验证测试是否通过" }
```

### Hook 的返回控制

```json
{
  "continue": false,          // false = 阻止操作
  "stopReason": "阻止原因",
  "decision": "block",
  "systemMessage": "显示给用户的提示"
}
```

**退出码约定（command hook）：**
- `exit 0` — 放行
- `exit 2` — 阻断
- 其他 — 视为错误

---

## 七、你还没提到的核心机制

### 7.1 Agents / Sub-agents（子代理）

CC 可以把复杂任务分派给独立运行的子代理：

```
主会话（你的上下文，200k token）
    │
    ├─ 子 Agent 1：搜索代码库        ← 独立上下文，互不污染
    ├─ 子 Agent 2：分析架构           ← 并行运行
    ├─ 子 Agent 3：写测试            ← 可以不同模型
    └─ 子 Agent 4：代码审查          ← 结果汇总回来
```

**优势：**
- 并行执行，速度 ×N
- 上下文隔离，不污染主会话
- 可指定不同模型（重任务用 pro，轻任务用 flash）

**隔离模式：** `worktree` 隔离——子 agent 在独立 git worktree 中工作，不影响你的主工作区。

### 7.2 Checkpointing / Rewind（文件快照）

CC 在编辑文件前自动做快照：
- `/rewind` — 回滚到之前的文件状态
- 快照存在 `~/.claude/file-history/`
- 默认开启，可在配置中关闭

### 7.3 Autocompact（自动压缩）

当上下文接近 token 上限时，CC 自动压缩历史对话为摘要：
- 压缩由 `/compact` 手动触发或自动触发
- PreCompact hook 可以在压缩前指定哪些内容必须保留
- 压缩后 PostCompact hook 可以做清理

### 7.4 Worktree 隔离

```
git worktree add .worktrees/experiment
→ 独立的文件系统状态
→ 独立的 git 分支
→ 子 Agent 可以在里面安全实验
→ 不会污染主工作区
```

### 7.5 Plan Mode（规划模式）

在大型改动前，进入规划模式：
- 先探索代码库
- 设计方案
- 用户审批后执行
- 避免盲目改代码

### 7.6 StatusLine（状态栏）

终端底部的自定义状态栏，你配置了一个脚本：
- 显示当前时间、会话状态等
- 可高度自定义
- 配置在 `settings.json` 的 `statusLine` 字段

### 7.7 Session Persistence（会话持久化）

- 每个会话存在 `~/.claude/sessions/<id>.json`
- 项目关联存在 `~/.claude/projects/<hash>/`
- `/resume` 恢复任意历史会话
- `/clear` 开新会话但旧的不丢
- `--no-session-persistence` 禁用

---

## 九、大脑-躯体视角下的 Harness

用 [[Claude Code 大脑-躯体架构模型]] 来理解 Harness 每个部分的位置：

```
Harness 各层在大脑-躯体模型中的角色:

        大脑层面（注入 LLM 的软约束）
        ├─ CLAUDE.md  →  行为准则（"我怎么做事"）
        ├─ Memory     →  过往经验（"我认识谁"）
        └─ Skills     →  SOP 手册（"这种事怎么处理"）

        躯体层面（系统硬约束，LLM 无法越权）
        ├─ Settings   →  能力边界（"不能做什么"）
        └─ Hooks      →  条件反射（"碰到 X 自动做 Y"）
```

**核心洞察：大脑的约束（CLAUDE.md/Memory/Skills）依赖 LLM 自觉遵守；躯体的约束（Settings/Hooks）是硬拦截，LLM 连执行机会都没有。**

这也是"不污染主线程"的实现原理：
- SubAgent 派搜索任务出去 → 分身自己有上下文
- Worktree 提供隔离文件空间 → 安全实验
- 主线程只接收结果 → 保持上下文干净，可以跟你一直往下走

---

## 十、扩展机制全景对比

| 机制 | 本质 | 何时用 | 粒度 |
|------|------|--------|------|
| **CLAUDE.md** | 静态规则注入 | 项目规范、工作流 | 项目 |
| **Memory** | 动态上下文持久化 | 用户偏好、历史决策 | 用户/项目 |
| **Hooks** | 事件驱动拦截器 | 安全检查、自动化 | 事件级 |
| **Skills** | 领域知识 Prompt 包 | 安全审计、代码审查 | 任务级 |
| **MCP** | 标准化外部工具 | 数据库、API、文件系统 | 工具级 |
| **Plugins** | 多功能能力包 | 安装现成的完整方案 | 功能级 |
| **Agents** | 独立执行单元 | 并行研究、大型重构 | 会话级 |

### 能力层次关系

```
Agents ───── 最外层，可调用下面所有能力
  ├─ Skills ── 封装领域流程
  ├─ MCP ──── 提供外部工具
  ├─ Plugins ─ 打包 Skills + Hooks + Commands
  └─ Hooks ── 拦截和自动化
       └─ 基于 CLAUDE.md + Memory 的规则上下文
```

---

## 十一、生命周期总览

```
SessionStart ────────────────────────────────────────────── Stop
     │                                                        │
     ├─ 加载 settings (三层 merge)                             │
     ├─ 加载 CLAUDE.md                                        │
     ├─ 加载 Memory 索引                                       │
     ├─ 启动 MCP 服务器                                        │
     └─ 运行 SessionStart Hook                                 │
                                                               │
每次工具调用:                                                   │
  PreToolUse Hook → 工具执行 → PostToolUse Hook                 │
                                                               │
上下文快满时:                                                    │
  PreCompact → 压缩 → PostCompact                               │
                                                               │
结束时:                                                         │
  保存会话 → 运行 Stop Hook → 清理                               │
```

---

## 相关笔记

- [[Claude Code 大脑-躯体架构模型]] — 用大脑-躯体模型理解整个系统
- [[LLM 大语言模型从第一性原理详解]] — 理解 LLM 大脑的原理
- [[Claude Code 配置体系全览]] — 五层扩展体系
- [[Claude Code Memory 系统详解]] — Memory 深入
- [[Claude Code 终端操作手册]] — 常用命令
- [[AI 辅助项目初始化：新项目启动全流程]] — 从零搭 CC 项目
- [[Claude Code 系统学习路线图]] — 系统性学习导航
