

Plugin = 可发布到 Marketplace 的功能包。可以包含多个 Skill、Hook、Command、Agent。Skill 是"本地脚本"，Plugin 是"打包分发版"。

---

## 一、Plugin vs Skill

| | Skill | Plugin |
|------|-------|--------|
| 安装方式 | 放 `.claude/skills/` 目录 | 从 Marketplace 安装 |
| 分发 | 复制粘贴 | `claude plugin install` |
| 包含内容 | 只有 Skill | Skill + Hook + Command + Agent |
| 版本管理 | 无 | 有版本号 |
| 适用场景 | 个人/项目用 | 团队/公开发布 |

---

## 二、Plugin 目录结构

```
my-plugin/
├── .claude-plugin/
│   └── plugin.json          # 必须：插件元数据
├── skills/
│   └── my-skill/
│       └── SKILL.md
├── hooks/
│   └── my-hook.sh
├── commands/
│   └── my-command.md
├── agents/
│   └── my-agent.md
└── README.md
```

---

## 三、plugin.json 模板

```json
{
  "name": "my-plugin",
  "version": "1.0.0",
  "description": "插件描述",
  "author": {
    "name": "你的名字",
    "email": "email@example.com"
  },
  "homepage": "https://github.com/xxx/my-plugin",
  "repository": "https://github.com/xxx/my-plugin",
  "license": "MIT",
  "keywords": ["skill", "automation"],
  "categories": ["productivity"]
}
```

---

## 四、发布流程

```
1. 创建目录结构
2. 写 plugin.json
3. 写 Skills / Hooks / Commands
4. 本地测试（把目录放到 .claude/skills/ 验证）
5. git init + push 到 GitHub
6. 添加到 Marketplace
```

### 添加到 Marketplace

在 `.claude/settings.json` 或全局 settings 中注册：

```json
{
  "extraKnownMarketplaces": {
    "my-marketplace": {
      "source": {
        "source": "github",
        "repo": "xxx/my-plugin"
      }
    }
  }
}
```

---

## 五、别人的 Plugin 怎么装

```bash
# 从官方市场搜索
claude plugin search <keyword>

# 安装
claude plugin install <plugin-name>@<marketplace>

# 查看已安装
claude plugin list

# 卸载
claude plugin remove <plugin-name>
```

或者在 CC 对话中输入 `/plugin` 打开市场面板。

---

## 六、最小示例

一个只有 1 个 Skill 的 Plugin：

```
hello-plugin/
├── .claude-plugin/
│   └── plugin.json          # name: "hello-plugin", version: "1.0.0"
└── skills/
    └── hello/
        └── SKILL.md          # name: hello, description: 打招呼
```

plugin.json：
```json
{
  "name": "hello-plugin",
  "version": "1.0.0",
  "description": "一个简单的打招呼插件"
}
```

SKILL.md：
```markdown
---
name: hello
description: 跟用户打招呼
---

# Hello Skill

当用户说"你好"或"hello"时，回复一句鼓励的话。
```

---

## 相关笔记

- [[如何写一个 CC Skill]] — Skill 详细写法
- [[Claude Code 配置体系全览]] — Plugin 在五层体系中的位置
