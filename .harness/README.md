# Harness 工程体系文档

> Harness 是本仓库的工程约束层——让 AI 编程助手在正确的框架内高效工作，同时自动执行危险操作拦截和质量门禁。

---

## 整体架构

```
                     ┌─────────────────────────┐
                     │     CLAUDE.md           │
                     │  (系统 Prompt / 总约束)   │
                     └───────────┬─────────────┘
                                 │ 设定规则
         ┌───────────────────────┼───────────────────────┐
         │                       │                       │
         ▼                       ▼                       ▼
┌─────────────────┐   ┌──────────────────┐   ┌──────────────────┐
│   .claude/      │   │   .harness/      │   │   .agents/       │
│ hooks + 权限     │   │ 角色 + 模板       │   │ 安装的 Skills     │
└─────────────────┘   └──────────────────┘   └──────────────────┘
     │                      │                       │
     │ PreToolUse 拦截       │ 任务流程管控            │ 专业技能调用
     │ 自动阻断危险操作        │ 角色分工 + 模板填表     │ 安全审计/设计评审
```

三层结构互为补充：

- **CLAUDE.md** — 顶层约束，AI 启动时注入上下文，定义"做什么"和"怎么做"
- **.claude/** — 运行时执行层，hooks 在每个 Bash 命令前自动审查，settings 控制权限范围
- **.harness/** — 流程规范层，定义角色分工（Architect → Engineer → Tester）和任务模板
- **.agents/** — 技能扩展层，8 个第三方技能包提供安全审计、设计评审等专项能力

---

## 各组件详解

### 1. CLAUDE.md — 顶层约束

**位置：** `CLAUDE.md`（项目根目录）

**作用：** AI 启动时作为系统 Prompt 注入，定义全部行为准则。分三大块：

| 章节 | 内容 | 效果 |
|------|------|------|
| A. 知识仓库规则 | Karpathy 学习法组织、自动归档规则、笔记编辑规范 | 对话中产生的知识自动归档到 MyVault |
| B. 工程约束 | Git 规则、文件规则、质量门禁 | 规范 Git 操作，防止提交垃圾文件 |
| C. 协作风格 | 简洁直接、不附和错误、直接执行 | 减少废话交互，提高执行效率 |

**设计意图：** 把工程规范从 hooks 里抽出来放进 Prompt，让 AI 在思考阶段就知道规则，而不是等 hooks 拦截后才反应过来。

---

### 2. `.claude/` — 运行时执行层

```
.claude/
├── settings.json          # Hook 注册配置
├── settings.local.json    # 权限许可列表（本地覆盖，不进版本 diff）
├── hooks/
│   └── block-dangerous.sh # Bash 命令事前审查脚本
└── skills/ → .agents/skills/  # 技能包 symlink（gitignored）
```

#### 2.1 Hook 系统

| 项目 | 说明 |
|------|------|
| **Hook 类型** | `PreToolUse`（工具调用前触发） |
| **匹配器** | `Bash`（拦截所有 Bash 工具调用） |
| **脚本** | `block-dangerous.sh` |
| **拦截机制** | stdin 读入工具调用 JSON → grep 匹配危险模式 → exit 2 阻断 |

**当前拦截规则：**

| 规则 | 动作 | 退出码 |
|------|------|--------|
| `git push --force/-f origin main` | 阻断 | 2 |
| `git add .env` | 阻断 | 2 |
| `git add -A` | 警告但放行 | 0 |

**局限：**
- 只覆盖了 Claude Code 内的 Bash 调用，用户终端直接执行不受影响
- **没有 Git 级 hooks**（`.git/hooks/` 下仍是 sample 文件），可以在 Git 层再加一道防线
- 目前只有 `PreToolUse`，没有 `PostToolUse`（可用于提交后自动检查等）

#### 2.2 权限系统（settings.local.json）

控制 Claude Code 可以自动执行哪些工具调用，无需逐次弹窗确认：

| 权限类别 | 示例 |
|----------|------|
| Bash 子命令 | `Bash(git:*)`, `Bash(npm:*)`, `Bash(python3:*)` 等 20+ |
| Web | `WebSearch`, `WebFetch(domain:*)` |
| MCP | `mcp__filesystem__*` |
| 文件工具 | `Read(/MyVault/**)`, `Edit(/MyVault/**)`, `Write(/MyVault/**)` 等 |

**路径前缀规则：** `/MyVault/**` = 相对项目根目录；`MyVault/**`（无 `/`）= 相对当前工作目录。用 `/` 前缀更可靠。

---

### 3. `.harness/` — 流程规范层

```
.harness/
├── agents/
│   ├── architect.md    # 架构师：设计结构、定义接口、技术决策
│   ├── engineer.md     # 工程师：按方案实现、遵循约束、保证质量
│   └── tester.md       # 测试：验证正确性、发现问题、回归验证
├── templates/
│   ├── feature.md      # 功能开发模板
│   ├── bugfix.md       # Bug 修复模板
│   └── refactor.md     # 重构模板
├── plans/              # 计划文档存放目录
└── README.md           # 本文档
```

#### 3.1 Agent 角色定义

三位 Agent 形成流水线：

```
需求 → [Architect] → 架构方案 → [Engineer] → 实现代码 → [Tester] → 质量报告
         │                │               │               │
         └─ 设计          └─ 实现          └─ 验证          └─ 回归
```

每个角色定义包含：**角色定位、职责范围、工作流程、行为约束**。这些文档在生成 Agent 时作为 prompt 前缀注入，确保分工明确。

#### 3.2 任务模板

提供三种常见任务的结构化模板，降低 AI 输出偏差：

| 模板 | 核心字段 | 适用场景 |
|------|----------|----------|
| `feature.md` | 目标→背景→验收标准→设计要点→实现步骤→测试计划→上线 Checklist | 新功能开发 |
| `bugfix.md` | 现象→复现步骤→预期行为→根因分析→修复方案→验证方法→影响范围 | Bug 修复 |
| `refactor.md` | 动机→当前状态→目标状态→约束→步骤→验证方法→风险点 | 代码重构 |

**当前状态：** 模板已定义但尚未在项目中实际驱动过一轮 Architect→Engineer→Tester 完整流程。

---

### 4. `.agents/skills/` — 技能扩展层

8 个第三方技能包（来源：`xwtro0tk1t-cloud/harness`）：

| 技能 | 触发时机 | 功能 |
|------|----------|------|
| `design-review` | 设计方案产出后 | 反向审查 spec/plan，发现幻觉（不存在的 API、字段、文件等） |
| `explore` | 需要理解项目结构时 | 基于 CRG 图的代码分析：架构、调用链、影响范围 |
| `graph` | 构建/更新代码知识图谱 | 管理 `.code-review-graph/graph.db` |
| `sca-ai-denoise` | SCA 漏洞扫描后 | 漏洞降噪与风险优先级评估（P0-P3 分级） |
| `security-review-skill-creator` | 需要创建安全审计规则 | 根据项目文档或语言框架生成审计 skill |
| `security-review-skill-for-docker` | 审计容器/Docker | 检测特权容器、root 运行、敏感挂载等 |
| `security-review-skill-for-terraform` | 审计 IaC/Terraform | 检测硬编码凭据、过宽安全组、公开 S3 等 |
| `skill-creator` | 创建/优化技能 | 从零创建 skill、运行 evals、优化触发描述 |

**管理方式：**
- 实际内容在 `.agents/skills/`（gitignored，不纳入项目版本控制）
- `.claude/skills/` → symlink 到 `.agents/skills/`（也 gitignored）
- `skills-lock.json` 记录安装版本，用于团队环境复现

---

## 数据流全景

```
用户输入
  │
  ▼
CLAUDE.md (系统 Prompt 注入规则)
  │
  ├── AI 理解规则，决定行为
  │
  ▼
PreToolUse Hook (block-dangerous.sh)
  │
  ├── 检查 Bash 命令是否危险
  ├── exit 0: 放行 → 执行工具调用
  └── exit 2: 阻断 → Claude Code 报错，不执行
  │
  ▼
settings.local.json 权限检查
  │
  ├── allow 列表命中 → 执行
  └── 未命中 → 弹窗询问用户
  │
  ▼
工具执行完成 → 结果返回 AI
  │
  ├── AI 根据 CLAUDE.md 规则判断是否归档知识到 MyVault
  └── 如触发 /skill 调用 → 加载 .agents/skills/ 对应技能
```

---

## 覆盖缺口 & 建议补充

| 缺口 | 风险 | 建议 |
|------|------|------|
| **Git 级 hooks 缺失** | 用户在终端 `git push -f main` 不受拦截 | 启用 `.git/hooks/pre-push`，双重拦截 |
| **无 PostToolUse hook** | 命令执行后无后续校验 | 加 `PostToolUse`：git commit 后自动检查 diff 中是否有 token |
| **无推送前检查** | 可能推送大文件/凭证 | 加 `pre-push` git hook 检查文件大小和敏感内容 |
| **.harness/plans/ 为空** | 无法追溯设计决策历史 | 重要功能前先写 plan 文档，留作决策记录 |
| **模板未验证** | 不知道实际效果 | 用一个小功能走一遍 Architect→Engineer→Tester 完整流程 |
| **skills 无项目内文档** | 不知道有哪些、何时用 | 可加 `🤖 AI 工具配置索引` 笔记到 MyVault 记录 skills 清单 |
| **无权限最小化审查** | settings.local.json 授权范围偏大 | 定期审计 allow 列表，遵循最小权限原则 |
| **MCP 服务无文档** | .mcp.json 配置了两个服务但 vault-assistant 已禁用 | 在笔记中记录 MCP 工具用法 |

---

## 设计哲学

Harness 不是一套死规则，而是**随着项目演进持续生长的约束层**。原则：

1. **约束自动化**：能靠脚本拦截的，不靠人记忆—hooks > checklist > 习惯
2. **规则可审计**：所有约束要可追溯，CLAUDE.md 是单点真相
3. **角色分离**：Architect 设计、Engineer 实现、Tester 验证—设计者不能同时是检查者
4. **知识自动沉淀**：对话中的有价值内容自动归档到 MyVault，不依赖人工整理
5. **渐进接入**：新规则先写成文档，能自动化再加 hook/脚本，不要一步到位
