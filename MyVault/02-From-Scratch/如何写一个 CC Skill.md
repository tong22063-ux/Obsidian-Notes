Skill = 可复用的领域知识包。本质是一个带 frontmatter 的 Markdown 文件，告诉 LLM"遇到什么事该怎么处理"。

---

## 一、什么时候该写 Skill

| 场景 | 写 Skill | 不写 |
|------|----------|------|
| 一个操作你做 ≥ 3 次 | ✅ | |
| 想约束 LLM 按你的方式做事 | ✅ | |
| 想给团队复用 | ✅ | |
| 一次性的临时需求 | | ❌ |

---

## 二、最小结构

```
.claude/skills/<skill-name>/
├── SKILL.md          # 必须：核心指令
├── scripts/          # 可选：辅助脚本
│   └── helper.sh
└── references/       # 可选：模板、参考资料
    └── template.md
```

---

## 三、SKILL.md 模板

```markdown
---
name: my-skill
description: 一句话描述，告诉 LLM 什么时候该用这个 Skill
tools: Glob, Read, Grep, Bash, Write
---

# Skill 标题

简要说明这个 Skill 做什么。

## 触发

以下任一方式触发：
- `/my-skill` 斜杠命令
- 用户说"关键词A""关键词B"

## 工作流

### Phase 1: 收集信息
[做什么，用什么工具]

### Phase 2: 处理
[核心逻辑]

### Phase 3: 输出
[输出格式]
```

---

## 四、实际例子：vault-doctor

路径：`.claude/skills/vault-doctor/SKILL.md`

```markdown
---
name: vault-doctor
description: Scan an Obsidian vault for broken wikilinks, orphan notes...
tools: Glob, Read, Grep, Bash, Write, Edit
---

# Vault Doctor

扫描 Obsidian 仓库，诊断断链、孤岛、目录失衡。

## 触发

- `/vault-doctor`
- "检查仓库健康""仓库体检"

## 工作流

### Phase 1: 扫描
```bash
find "$V" -name "*.md" | sort > /tmp/all_notes.txt
```

### Phase 2: 诊断
运行 `scripts/analyze.sh` 分析 wikilink

### Phase 3: 报告
输出健康评分 + 断链列表 + 孤岛列表

### Phase 4: 修复（确认后）
- 修复断链
- 生成 MOC 导航页
- 生成 START_HERE.md
```

---

## 五、关键规则

1. **frontmatter 必须准确** — `name` 是斜杠命令，`description` 决定 LLM 何时触发
2. **tools 只列实际用到的** — 多列了浪费 token
3. **Phase 分步骤** — 每步说清楚用什么工具、输入什么、期望什么输出
4. **脚本用 Bash** — 比 Python 少依赖，跨平台
5. **模板放 references/** — 保持 SKILL.md 简洁

---

## 六、调试

```bash
# 1. 检查 SKILL.md 格式
cat .claude/skills/my-skill/SKILL.md

# 2. 单独测试脚本
bash .claude/skills/my-skill/scripts/helper.sh

# 3. 新会话触发 Skill
/clear  # 开新会话（Skills 在启动时加载）
/my-skill
```

---

## 相关笔记

- [[Claude Code 配置体系全览]] — Skills 在五层体系中的位置
- [[Agent Skills]] — Skills 从 Prompt 到可执行代理的演进
- [[Claude Code Harness 架构详解]] — Harness 完整架构
