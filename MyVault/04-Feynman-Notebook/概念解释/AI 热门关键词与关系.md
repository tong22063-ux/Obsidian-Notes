---
title: AI 热门关键词与关系
date: 2026-05-03
tags:
  - AI
  - 知识图谱
  - 学习笔记
aliases:
  - AI Keywords Map
created: 2026-05-03
---

# AI 热门关键词与关系

## 关系总览

```mermaid
graph TD
    AI["🤖 Artificial Intelligence"]
    ML["📊 Machine Learning"]
    DL["🧠 Deep Learning"]
    RL["🎮 Reinforcement Learning"]
    NLP["📝 Natural Language Processing"]
    CV["👁️ Computer Vision"]
    GenAI["✨ Generative AI"]

    AI --> ML
    AI --> NLP
    AI --> CV
    AI --> RL
    ML --> DL
    DL --> GenAI
    NLP --> GenAI
    CV --> GenAI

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
    Embed --> NLP
    GPT --> FT
    GPT --> RLHF
    GPT --> RAG
    GPT --> PE
    CoT --> PE
```

---

## 一、基础层级

### [[人工智能]] (Artificial Intelligence)
让机器模拟人类智能的统称，是最外层的大概念。所有下列技术都属于 AI 的子领域。

### [[机器学习]] (Machine Learning, ML)
AI 的核心方法——不靠硬编码规则，而是**从数据中学习规律**。
- **监督学习**：带标签训练（分类、回归）
- **无监督学习**：无标签，发现隐藏结构（聚类、降维）
- **半监督 / 自监督学习**：少量标签 + 大量无标签数据

### [[深度学习]] (Deep Learning, DL)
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

### [[Transformer]] — 当代 AI 的基石
2017 年论文《Attention Is All You Need》提出。用 **Self-Attention** 替代 RNN 的串行计算，实现并行训练，直接催生了整个 LLM 时代。

### [[Attention 机制]]
Transformer 的核心组件，让模型在处理每个词时**关注输入中所有相关位置**，而不是只看前后邻居。Vaswani 等人提出 Scaled Dot-Product Attention 及 Multi-Head Attention。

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

### [[预训练]] → [[微调]] → [[对齐]]

```
预训练 (Pre-training)       微调 (Fine-tuning)         对齐 (Alignment)
─────────────────────  →  ────────────────────  →  ──────────────────
海量互联网文本               特定任务数据               人类偏好 + RLHF
学语言、学知识               学格式、学任务              学「安全、有用、诚实」
```

### [[Embedding 向量嵌入]]
将文本/图像等**映射为高维空间中的向量**，语义相近的点距离近。是 RAG 的基础——把文档切片向量化存入向量数据库。

### [[RAG 检索增强生成]]

RAG 就是给大模型外挂一个 “企业专属知识库”。它把公司的内部文档、数据都转成向量存到数据库里，用户提问时，先从库里精准找到相关资料，再让大模型基于这些资料生成答案，
**检索 + 生成** 组合模式：
1. 用户提问 → 在知识库中检索相关文档
2. 将检索结果注入 Prompt
3. LLM 基于检索到的上下文生成回答

解决 LLM 的幻觉问题和知识截止问题。

### [[RLHF 人类反馈强化学习]]
- 让人工标注员对模型输出打分
- 训练一个奖励模型 (Reward Model)
- 用强化学习（PPO）微调 LLM，最大化奖励

这是 ChatGPT 从 GPT-3 进化而来的关键步骤。

### [[Prompt Engineering 提示工程]]
设计和优化输入提示以引导 LLM 输出期望结果。包含：
- **Zero-shot / Few-shot Prompting**：给 0 个或少量示例
- **Chain of Thought (CoT)**：要求模型逐步推理
- **结构化输出**：指定 JSON/Markdown 等格式

### [[Agent AI 智能体]]
让 LLM 具备**感知 → 推理 → 执行**的自主能力：
- 调用工具（搜索、代码执行、API）
- 多步规划与反思
- 记忆系统（短期 + 长期）

---

## 五、前沿方向

### [[多模态 AI]]
同时理解**文本、图像、音频、视频**多种模态。GPT-4o、Gemini 已实现端到端多模态。

### [[AI Alignment AI 对齐]]
确保 AI 系统的目标与人类价值观一致。Anthropic 的 **Constitutional AI** 是代表方案。

### [[AI 安全]]
涵盖对抗攻击防御、越狱防护、公平性、隐私保护等领域。

### [[World Model 世界模型]]
让 AI 不仅处理数据，而是构建对世界运行规律的**内部表征**，被视为通向 AGI 的关键路径。

---

> **一句话核心关系**：
> **Transformer** 奠定了 **LLM** 的架构基础，**RLHF** 让它对齐人类偏好，**RAG** 补充了外部知识，**Agent** 则让 LLM 从对话走向行动。



![[Pasted image 20260505151138.png]]![[Pasted image 20260505152951.png]]
