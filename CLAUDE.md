# 项目 Harness

Obsidian 知识仓库的工程约束 + 知识管理规则。

---

## A. 知识仓库规则

本仓库按 **Karpathy 学习法** 组织（`MyVault/` 下 00–99 编号文件夹）。

### 自动归档规则

**当我们聊到有价值的内容时**——概念、洞察、技术澄清、争论结论、新理解——**必须主动将其归档到仓库中匹配的文档。**

查找匹配文档的优先级：

1. 先查 `MyVault/🏠 知识仓库总索引.md`——看话题是否已有对应笔记
2. 按知识成熟度查找对应文件夹：
   - `MyVault/00-Inbox/` — 碎片想法，尚未整理
   - `MyVault/01-First-Principles/` — 基础概念、思维模型、已验证的真理
   - `MyVault/02-From-Scratch/` — 教程、动手实现、逐步操作
   - `MyVault/03-Papers/` — 论文精读笔记、研究发现
   - `MyVault/04-Feynman-Notebook/` — 用简单的话讲清复杂概念
   - `MyVault/05-Spaced-Repetition/` — 值得记住的知识点
   - `MyVault/06-Projects/` — 项目相关笔记
   - `MyVault/99-Archive/` — 过期或已弃用的内容
3. 无匹配则**在合适文件夹新建笔记**
4. 新建笔记后**更新总索引**

不要等我开口。只要对话产生了值得留存的知识，直接归档。

### 笔记编辑规范

- Markdown 格式，使用 Obsidian `[[wikilinks]]` 和 `![[image.png]]` 语法
- **原子化**：一个笔记只讲一个主题，相关笔记用链接关联
- 优先使用表格、代码块、标题层级
- 文件名：简洁描述性的中文或中英双语

---

## B. 工程约束

### Git 规则

- **禁止 force push 到 main**——无例外（hooks 自动阻断）
- **禁止提交 .env 或凭证文件**——token/auth/config（hooks 自动阻断）
- **禁止空提交**——每次 commit 必须有实质变更
- **提交信息用中文**，简洁，说明为什么改，不是改了什么
- **提交后立即推送**——`git commit && git push`
- **提交前用 `git status --short` 确认**暂存区内容

### 文件规则

- 添加新文件类型前先检查 `.gitignore`
- `.DS_Store`、`.obsidian/workspace*`、`.obsidian/cache` 已在 gitignore 中
- **禁止 `node_modules/`** 等依赖目录
- **禁止大体积二进制文件**——图片应压缩，PDF 应外链

### 质量门禁

提交前：
1. `git diff --stat` 确认变更范围
2. 检查 diff 中是否有凭证或 token
3. 提交信息必须说明 WHY
4. 提交成功后立即推送

---

## C. 协作风格

- 简洁、直接、技术严谨
- 我错了就直接说，不要附和错误观点
- 直接执行，不要中途停顿确认，除非确实被卡住
