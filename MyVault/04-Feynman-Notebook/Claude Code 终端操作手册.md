# Claude Code 终端操作手册

CC 终端内的常用命令和操作技巧。

---

## 一、模型切换

| 命令 | 效果 |
|------|------|
| `/model` | 交互式列出可用模型，选一个切 |
| 直接说「切成 Opus」「换 Sonnet」 | AI 调 `/model` 切换 |

Anthropic 系模型：
- `claude-sonnet-4` — 主力，速度质量均衡
- `claude-opus-4` — 最强推理
- `claude-haiku-4` — 最快最便宜

第三方模型取决于 API key 供应商权限。

---

## 二、会话管理

一个项目可以有多个对话会话并存。

| 命令 | 效果 |
|------|------|
| `/resume` | 列出历史会话，选一个切过去 |
| `/sessions` | 查看所有会话摘要 |
| `/clear` | 清除当前上下文，重新开始 |
| 新终端 tab + `claude` | 启动全新会话 |

**存储位置：** `~/.claude/sessions/<id>.json`（会话元数据），完整记录存在 `~/.claude/projects/<hash>/` 下。

---

## 三、输入框自动补全

CC 终端输入框有一条**半透明的灰色提示文字**（ghost text suggestion），用于快速补全你的意图。

| 操作 | 效果 |
|------|------|
| **Tab** | 接受整条建议 |
| `Ctrl+→` / `Ctrl+←` | 逐词接受 |
| 直接打字 | 建议自动消失，触发新的 |
| 退格修改 | 触发新建议 |
| 不支持循环切换 | 只有当前一条，没有"下一个建议" |

**开关：**

```bash
/config
```

在配置菜单中找到 **Autocomplete** 选项：
- `v2` — 智能补全（默认，基于上下文的 ghost text）
- `v1` — 简易补全（只补文件名和命令）
- `false` — 完全关闭

---

## 四、其他常用命令

| 命令 | 效果 |
|------|------|
| `/config` | 打开配置菜单 |
| `/memory` | 管理持久化记忆 |
| `/plugin` | 打开插件市场 |
| `/hooks` | 查看 hook 配置 |
| `/init` | 初始化项目 CLAUDE.md |
| `/status` | 查看当前状态 |
| `/help` | 帮助 |

---

## 相关笔记

- [[Claude Code Memory 系统详解]] — Memory 深入
- [[Claude Code 配置体系全览]] — MCP/Plugin/Hook/Skill/Memory 五层
- [[AI 辅助项目初始化：新项目启动全流程]] — 从零搭 CC 项目
