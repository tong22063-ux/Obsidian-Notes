# Claude Code Memory 系统：设计原理与实践

---

## 一、是什么

Claude Code 内置了一套**文件级持久化记忆系统**，自动在用户 Home 目录下维护。不是向量数据库，不是 RAG，就是最朴素的 Markdown 文件 —— 简单、可控、可审计。

```
~/.claude/projects/<项目路径哈希>/memory/
├── MEMORY.md              # 索引文件（每次会话自动加载）
├── migration-rules.md     # 具体记忆条目
├── full-permission.md
├── explain-before-code.md
├── interview-ai-coding.md
└── obsidian-notebook.md
```

## 二、为什么不用向量数据库

大多数 AI 记忆方案用向量检索，但 CC 选择文件系统的理由很硬：

| 维度 | 向量检索 | 文件系统 |
|------|---------|---------|
| 可靠性 | 近似匹配，可能漏/错 | 精确匹配，零误差 |
| 可审计 | 黑盒，不知道 AI 记了什么 | 纯文本，`cat` 就能看 |
| 可编辑 | 需要专用工具 | VS Code 直接改 |
| 可版本化 | 困难 | `git diff` 看变更历史 |
| 启动成本 | 需要索引构建 | 直接读文件 |

**设计哲学：宁可少记、记准，不要多记、记错。** 错误的记忆比没有记忆更危险。

## 三、记忆的四种类型

### 3.1 User 记忆 — "你是谁"
记录用户的角色、偏好、知识背景，让 AI 调整回应方式。
- 例：用户是资深后端，对前端不熟 → AI 解释前端概念时用后端类比

### 3.2 Feedback 记忆 — "别怎么做 / 就这么做"
记录用户纠正过的行为模式，避免重蹈覆辙。
- 例：用户说"不要 mock 数据库" → 测试必须连真实库
- 例：用户说"写代码前先讲思路" → 每次任务都先对齐方案
- **这是最重要的记忆类型**，直接决定 AI 的行为方式

### 3.3 Project 记忆 — "项目在做什么"
记录项目当前目标、deadline、约束条件等动态信息。
- 例："merge freeze 从 3 月 5 日开始，非紧急 PR 冻结"
- 例："auth 模块重写是因为合规要求，不是技术债清理"

### 3.4 Reference 记忆 — "信息在哪"
记录外部资源的指针，AI 不自己记内容，记"去哪找"。
- 例："Pipeline 问题在 Linear 的 INGEST 项目"
- 例："延迟看板在 grafana.internal/d/api-latency"

## 四、写什么 vs 不写什么

### ✅ 写
- 用户偏好和习惯（"用 HashMap 不用 Map"）
- 被纠正的行为模式（"别 mock 数据库"）
- 项目背景和动机（"为什么做这个重构"）
- 外部资源的指针（"文档在哪"）

### ❌ 不写
- 代码规范和项目结构 → 在 CLAUDE.md 和代码仓库里
- Git 历史和谁改了什么 → `git log` / `git blame` 是权威
- 临时调试方案 → 修完就过时了
- 单次任务的执行细节 → 不跨会话复用

## 五、工作流程

```
用户说"记住这个" → AI 判断类型 → 写入 .md 文件 → 更新 MEMORY.md 索引
                                                          ↓
               新会话启动 → CC 加载 MEMORY.md → 索引展示给 AI（不加载正文）
                                                          ↓
                         AI 判断相关性 → 需要时读取具体 .md → 应用记忆
```

**关键设计：MEMORY.md 只管索引，不管内容。** 索引文件控制在 200 行以内，正文按需加载。避免所有记忆一股脑塞进上下文。

## 六、我项目里的实际记忆

看一个真实的 memory 目录，5 个条目：

```
MEMORY.md (索引)
├── migration-rules.md      # Feedback — Android→鸿蒙 1:1 迁移铁律
├── full-permission.md      # Feedback — 用户给最高权限，不弹确认框
├── explain-before-code.md  # Feedback — 写代码前先讲思路
├── interview-ai-coding.md  # Reference — 面试材料（AI 编码方法论）
└── obsidian-notebook.md    # Reference — 用户 Obsidian 笔记库路径
```

其中 3 个 Feedback 类型直接塑造 AI 的工作方式，2 个 Reference 类型是纯信息指针。

## 七、最大价值：跨会话的"不忘记"

没有 Memory 系统时：
```
会话 1：用户说"别用 any 类型" → AI 遵守
会话 2：用户没说 → AI 又开始用 any → 用户发火 → AI 道歉 → 循环
```

有 Memory 系统后：
```
会话 1：用户说"别用 any 类型" → AI 写入 memory/禁止-any.md
会话 2：AI 启动 → 加载 MEMORY.md → 看到"禁止 any" → 自觉遵守 ✅
会话 3-100：同上 ✅
```

**一次纠正，永久生效。** 这是 Memory 系统最大的 ROI。

## 八、面试表达

> Claude Code 的 Memory 系统采用了文件级持久化方案而非向量数据库，核心理念是"宁可少记、记准，不要多记、记错"。它把记忆分成四种类型：User（用户画像）、Feedback（行为纠正）、Project（项目动态）、Reference（外部指针）。其中 Feedback 类型是最大的价值点 —— 用户的每一次纠正都会写入记忆，跨会话永久生效，解决了 AI 工具最常见的"换会话就失忆"问题。同时纯文本文件的设计保证了完全可审计、可版本化、可手动编辑，不像向量数据库那样是黑盒。

## 九、如何激活 Memory

在项目中，Memory 不是默认启用的——需要创建第一份记忆。

### 方式一：AI 代建（推荐）

直接在对话中说「记住这个：XXX」，AI 会自动：
1. 创建 `~/.claude/projects/<hash>/memory/` 目录
2. 写入条目 `.md` 文件
3. 更新 `MEMORY.md` 索引

### 方式二：手动创建

```bash
mkdir -p ~/.claude/projects/<hash>/memory/
echo "# 索引" > MEMORY.md
echo "# 记忆内容" > my-entry.md
```

### 方式三：`/memory` 命令

终端输入 `/memory` 进入管理界面。

---

## 十、当前项目 Memory 示例

Obsidian 知识仓库项目的 3 条记忆：

| 文件 | 类型 | 内容 |
|------|------|------|
| `no-confirmation.md` | Feedback | 直接执行，不弹确认框 |
| `terse-direct.md` | Feedback | 简洁直接，不奉承，技术严谨 |
| `obsidian-vault.md` | Reference | Vault 路径 `/Users/thorne/Documents/Obsidian/MyVault/` |

这些记忆下次启动 CC 时自动加载。

---

## 十一、MEMORY.md 索引格式

索引文件应控制在 200 行以内，只做摘要索引，正文按需读取：

```markdown
# Claude Code Memory 索引

本项目（Obsidian 知识仓库）的记忆条目。

| 文件 | 类型 | 摘要 |
|------|------|------|
| `no-confirmation.md` | Feedback | 直接执行，不弹确认框 |
| `terse-direct.md` | Feedback | 简洁直接、不奉承、技术严谨 |
| `obsidian-vault.md` | Reference | Vault 路径与知识仓库结构 |
```

CC 会话启动时只读 `MEMORY.md`，不会把所有条目塞进上下文。AI 根据需要选择读取具体条目。这种「索引 + 按需加载」设计防止上下文膨胀。

---

## 相关笔记

- [[Claude Code 配置体系全览]] — Memory 在五层配置中的位置
- [[Claude Code 终端操作手册]] — `/memory` 命令详解
- [[AI 辅助项目初始化：新项目启动全流程]] — Layer 7 Memory 配置
