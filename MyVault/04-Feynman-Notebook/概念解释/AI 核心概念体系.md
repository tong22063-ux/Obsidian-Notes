---
title: AI 核心概念体系
date: 2026-05-07
tags:
  - AI
  - LLM
  - Agent
  - MCP
  - 知识图谱
  - 工程化
aliases:
  - AI Concepts
  - AI 词表
---

# AI 核心概念体系

> 融合了理论概念图谱 + 工程实战术语，是 AI 相关知识的统一入口。

---

## 关系总览

```mermaid
graph TD
    AI["🤖 Artificial Intelligence"]
    ML["📊 Machine Learning"]
    DL["🧠 Deep Learning"]
    GenAI["✨ Generative AI"]

    AI --> ML
    ML --> DL
    DL --> GenAI

    subgraph Foundation["🏗️ 基础模型架构"]
        Transformer["Transformer"]
        CNN["CNN"]
        RNN["RNN / LSTM"]
        GAN["GAN"]
        Diff["Diffusion Models"]
    end

    subgraph LLM["🧩 大语言模型"]
        GPT["GPT 系列"]
        BERT["BERT"]
        Claude["Claude"]
        Gemini["Gemini"]
        LLaMA["LLaMA"]
    end

    subgraph Techniques["🔧 核心技术"]
        Attn["Attention 机制"]
        Embed["Embedding 向量嵌入"]
        FT["Fine-tuning 微调"]
        RLHF["RLHF 人类反馈强化学习"]
        RAG["RAG 检索增强生成"]
        PE["Prompt Engineering 提示工程"]
        CoT["Chain of Thought 思维链"]
    end

    Transformer --> GPT
    Transformer --> BERT
    Transformer --> Claude
    Transformer --> Gemini
    Transformer --> LLaMA
    Attn --> Transformer
    GPT --> FT
    GPT --> RLHF
    GPT --> RAG
    GPT --> PE
    CoT --> PE
```

---

## 一、基础层级

### 人工智能 (Artificial Intelligence)
让机器模拟人类智能的统称，是最外层的大概念。所有下列技术都属于 AI 的子领域。

### 机器学习 (Machine Learning, ML)
AI 的核心方法——不靠硬编码规则，而是**从数据中学习规律**。
- **监督学习**：带标签训练（分类、回归）
- **无监督学习**：无标签，发现隐藏结构（聚类、降维）
- **半监督 / 自监督学习**：少量标签 + 大量无标签数据

### 深度学习 (Deep Learning, DL)
机器学习的子集。用**多层神经网络**自动提取特征，解决传统 ML 难以处理的高维问题（图像、语音、文本）。

> **关系链**: AI ⊃ ML ⊃ DL

---

## 二、关键模型架构

| 架构 | 核心思想 | 典型用途 | 代表模型 |
|------|----------|----------|----------|
| **Transformer** | 自注意力机制，并行处理序列 | NLP、CV、多模态（基石） | GPT, BERT, ViT |
| **CNN** | 卷积核滑动提取空间特征 | 图像识别、目标检测 | ResNet, YOLO |
| **RNN / LSTM** | 循环结构处理时序依赖 | 时序预测、早期翻译（已被 Transformer 取代） | — |
| **GAN** | 生成器 vs 判别器对抗博弈 | 图像生成、风格迁移 | StyleGAN |
| **Diffusion Models** | 逐步去噪还原图像 | 图像生成（主流方案） | Stable Diffusion, DALL·E |

### Transformer — 当代 AI 的基石
2017 年论文《Attention Is All You Need》提出。用 **Self-Attention** 替代 RNN 的串行计算，实现并行训练，直接催生了整个 LLM 时代。

### Attention 机制
Transformer 的核心组件。让模型在处理每个词时**关注输入中所有相关位置**，而不是只看前后邻居。

详见：[[CNN, RNN ,Transformer]]

---

## 三、大语言模型 (LLM) 生态

LLM 是 **Transformer + 海量文本 + 自监督预训练** 的产物。

| 模型 | 公司 | 特点 |
|------|------|------|
| **GPT 系列** (GPT-3.5/4/4o) | OpenAI | Decoder-only，生成能力强 |
| **Claude** | Anthropic | 强调安全对齐，Constitutional AI |
| **Gemini** | Google | 原生多模态（文本+图像+音频） |
| **LLaMA** | Meta | 开源，推动本地部署生态 |

> 这些模型大多基于 Transformer 的 **Decoder-only** 架构，通过 **Next Token Prediction** 进行预训练。

---

## 四、核心技术（从训练到应用）

```
预训练 (Pre-training)       微调 (Fine-tuning)         对齐 (Alignment)
─────────────────────  →  ────────────────────  →  ──────────────────
海量互联网文本               特定任务数据               人类偏好 + RLHF
学语言、学知识               学格式、学任务              学「安全、有用、诚实」
```

### Embedding 向量嵌入
将文本/图像等**映射为高维空间中的向量**，语义相近的点距离近。是 RAG 的基础——把文档切片向量化存入向量数据库。

### RAG 检索增强生成
给大模型外挂"企业专属知识库"。把内部文档转成向量存到数据库，用户提问时先精准检索相关资料，再让大模型基于资料生成答案。

**检索 + 生成**：
1. 用户提问 → 在知识库中检索相关文档
2. 将检索结果注入 Prompt
3. LLM 基于检索到的上下文生成回答

解决 LLM 的幻觉问题和知识截止问题。

### RLHF 人类反馈强化学习
- 让人工标注员对模型输出打分
- 训练一个奖励模型 (Reward Model)
- 用强化学习（PPO）微调 LLM，最大化奖励

这是 ChatGPT 从 GPT-3 进化而来的关键步骤。

### Prompt Engineering 提示工程
设计和优化输入提示以引导 LLM 输出期望结果。
- **Zero-shot / Few-shot Prompting**：给 0 个或少量示例
- **Chain of Thought (CoT)**：要求模型逐步推理
- **结构化输出**：指定 JSON/Markdown 等格式

---

## 五、Agent 核心概念

### 大模型（LLM）
只懂知识、会推理、纯文本。

### Agent（智能体）

```
Agent = LLM + 联网 + 工具调用
Agent = LLM + tool
```

Agent 就是架在 User 和 LLM 中间的一层智能中间件。**Claude Code** 就是一个标准的、完整的 Agent。

让 LLM 具备**感知 → 推理 → 执行**的自主能力：
- 调用工具（搜索、代码执行、API）
- 多步规划与反思
- 记忆系统（短期 + 长期）

### Function Calling
大模型侧的结构化输出约定，Agent 对大模型回答的格式要求。

### Skill
把各类提示词、规则、能力说明统一写到 `SKILL.MD` 文件里，让 Agent **按需加载、按需启用**对应能力。本质是封装的动态能力单元，类似"独立 App"。

详见：[[Agent Skills]]

### SubAgent（子智能体）
核心是**上下文隔离**——新开独立的上下文窗口，各自用独立配置 / 文件，互不干扰。

### MCP（Model Context Protocol）
一种协议，连接 Agent ↔ 各类异构 Tools / 插件 / 外部服务。核心目的：**标准化/互操作性**（让不同 LLM 应用都能通过同一接口调同一个工具），不是安全机制。

MCP 主要用来给大模型「适配图形化复杂软件」——当软件本身没有文本原生的调用方式（如 GUI 软件），通过 MCP 给它包一层标准化的可调用接口。如果工具本身已经是 CLI 形态，Agent 可以直接调用，**不需要经过 MCP**。

### 上下文管理三大重点
1. **上下文隔离**
2. **按需注入**
3. **上下文压缩**

---

## 六、Agent 调用工具的两条路径：MCP vs CLI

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

### 常见误区：CLI 必须经过 MCP 调用才安全？

❌ **错误认知：** CLI 工具必须通过 MCP 协议来调用，以确保安全性。

✅ **实际情况：** MCP 的核心目的是**标准化**，不是安全。Agent 调用 CLI 的安全来自：Agent 自身的权限控制（白名单/黑名单）、操作系统级沙箱隔离、System Prompt 行为约束、用户审批/确认机制。MCP 本身并不提供安全保护。Claude Code 的 Bash 工具直接执行 shell 命令，不经过 MCP，安全靠的是权限控制 + 用户确认。

### 如果所有软件都支持 CLI，MCP 会被淘汰吗？

❌ **不会。** CLI 解决「能不能调」，MCP 解决「好不好调、能不能规模化地调」。

| 维度 | CLI（即便全面普及） | MCP |
|------|---------------------|-----|
| 输出格式 | 纯文本/字符串，各工具格式不同 | **结构化 JSON**，LLM 解析可靠 |
| 工具发现 | 没有统一发现机制（靠 man/文档） | Server 自描述（`tools/list`） |
| 跨 Agent 复用 | 每个 Agent 各自写调用适配 | 写一次，所有 MCP Agent 共用 |
| 远程调用 | 不直接支持 | SSE/Streamable HTTP，工具可部署远端 |
| 生态互通 | 各家 CLI 是孤立的 | 不同 Agent、不同工具讲同一门语言 |

**结论：** 全面 CLI 化之后，简单场景 CLI 直调更快，复杂场景 MCP 更好。两者不是谁淘汰谁，而是**分工不同、长期共存**。

---

## 七、Harness & Hooks（Agent 工程约束层）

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

| 事件 | 触发时机 | 典型用途 |
|------|----------|----------|
| `PreToolUse` | 工具调用**前** | 拦截危险命令（force push、.env 提交） |
| `PostToolUse` | 工具调用**后** | 审计日志、结果校验 |
| `SessionStart` | 会话启动时 | 环境检查、上下文注入 |
| `PreCompact` | 上下文压缩前 | 保存关键信息防止被压缩丢弃 |

### Harness 的分层防御

```
Layer 1: CLAUDE.md          → 文字约束（Agent 自觉遵守）
Layer 2: .harness/agents/   → 角色边界（architect/engineer/tester 各司其职）
Layer 3: hooks/             → 硬拦截（exit 2 直接阻止危险命令）
Layer 4: settings.json      → 权限白名单（只允许列表内的操作）
```

四层从软到硬，从建议到强制。

详见：[[AI 编码规范化落地实践]] | [[Claude Code Memory 系统详解]]

---

## 八、工具 & 框架

### LangChain
大模型开发中用来**编程编排工作流**的框架。

### Workflow
低代码版的 LangChain，不用写代码就能搭建大模型任务流程。

### OpenClaw（龙虾）
底层本质：**Agent + 定时任务 + 条件触发**，实现大模型任务自动调度、自动运行。

### Coze vs Dify

| | Coze（字节） | Dify（开源） |
|------|-------------|-------------|
| 定位 | 偏「零代码聊天机器人 / Agent 快速搭建」 | 偏「企业级 LLMOps + 工作流编排」 |
| 适用场景 | 快速做对话类应用，内置插件、RAG、工作流，点点就能用 | 复杂业务流程、私有化部署、RAG 知识库、多模型串联 |
| 工程化程度 | 轻 | 更贴近 Harness Engineering |

共同点：
- 都是给 Agent / 大模型应用用的"可视化开发工具"
- 都内置 RAG、Prompt 管理、插件（Skill）、工作流
- 都能调用 Claude / GPT / 本地模型
- 都把 Skill、MCP、CLI、RAG、Harness 做成了"可直接用的功能"

---

## 九、前沿方向

### 多模态 AI
同时理解**文本、图像、音频、视频**多种模态。GPT-4o、Gemini 已实现端到端多模态。

### AI Alignment（AI 对齐）
确保 AI 系统的目标与人类价值观一致。Anthropic 的 **Constitutional AI** 是代表方案。

### AI 安全
涵盖对抗攻击防御、越狱防护、公平性、隐私保护等领域。

### World Model（世界模型）
让 AI 不仅处理数据，而是构建对世界运行规律的**内部表征**，被视为通向 AGI 的关键路径。

---

> **一句话核心关系**：
> **Transformer** 奠定了 **LLM** 的架构基础，**RLHF** 让它对齐人类偏好，**RAG** 补充了外部知识，**Agent** 则让 LLM 从对话走向行动。
> 工程侧：**Harness** 约束 Agent 行为，**Hook** 强制执行，**MCP + CLI** 双路径调用工具，**Skill** 封装领域能力，**SubAgent** 隔离上下文。

---

## 相关笔记

- [[Agent Skills]] — Agent Skills 的演进、本质与工作流程
- [[AI Agent 从基础搭建到落地闭环的全流程、核心逻辑及实操避坑方法]] — Agent 架构实战
- [[AI 编码规范化落地实践]] — Harness 工程化在团队中的落地
- [[Claude Code Memory 系统详解]] — Claude Code 的文件级持久记忆系统
- [[CNN, RNN ,Transformer]] — 模型架构详解
- [[AI 对就业市场的影响]] — AI 对职业生态的影响分析
- [[关于 AI 对就业市场的影响]] — AI 对就业的影响分析
- [[本地 Ollama LLM 部署全记录]] — 本地 LLM 实战部署
