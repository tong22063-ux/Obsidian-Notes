---
tags: [Claude Code, Harness, 工程化]
---

# 如何写一个高质量的 CLAUDE.md

> 来源：Anthropic 官方实践 + Claude Code 文档。CLAUDE.md 是项目的"常驻指令"，Claude 每次会话自动加载——相当于给 AI 看的入职手册。

## 核心原则

**精简。** 假设 Claude 已经很聪明了，只写它不知道的事。每行都要问自己：这行值不值它占的 token？

- 一般建议控制在 **300 行以内**
- 如果不确定某条规则要不要写，**先不加**——碰到 Claude 做错了再加
- 能用一个例子说清的，不要写三段描述

## 结构要素

1. **项目一句话概述** — 什么技术栈、干什么的
2. **代码风格** — 具体可执行（如"禁用 `dynamic`"，不是"写干净的代码"）
3. **关键命令** — 构建、测试、lint 的精确命令（直接可复制粘贴执行）
4. **目录结构** — 关键目录和用途
5. **坑/注意事项** — 项目特有的雷区，触发条件要写清楚

## 自由度分层

根据操作风险和复杂度，给不同粒度的指令：

| 风险等级 | 示例 | 指令粒度 |
|----------|------|----------|
| 危险操作 | 数据库迁移、生产部署 | 精确命令，逐步确认 |
| 常规操作 | 代码重构、测试修复 | 方向性指引，给原则 |
| 开放任务 | 代码审查、Bug 排查 | 只给约束和禁区 |

## 进阶组织

- **`@path/to/file` 语法** — 引用外部文件，避免 CLAUDE.md 过长
- **`.claude/rules/` 目录** — 按主题拆分规则，按需加载
- **子目录 CLAUDE.md** — Claude 工作到哪个目录，自动加载该目录的 CLAUDE.md

## 维护方式

> CLAUDE.md 不是一次性写好的，而是在工作中逐步长出来的。

- 每次 Claude 做错了 → 补一条规则
- 规则从未触发过 → 考虑删掉
- 定期让 Claude 自己 review 优化（"看看我的 CLAUDE.md，有什么可以精简的？"）

---

## Flutter 项目示例

```markdown
# MyFlutterApp

Flutter 3.x 电商 App，使用 Riverpod 状态管理、GoRouter 路由、Dio 网络请求。

## 代码风格
- Dart 3 strict mode，禁用 `dynamic`，用具体类型
- Widget 用 `const` 构造函数，能 const 就 const
- 一个文件一个 Widget 类（私有 helper 除外）
- 命名规范：文件名 snake_case，类名 PascalCase

## 命令
- `flutter run` — 启动开发
- `flutter test` — 运行单元/Widget 测试
- `flutter test integration_test` — 运行集成测试
- `flutter analyze` — 静态分析
- `flutter build apk --release` — Android 发布包
- `flutter build ios --release` — iOS 发布包
- `dart run build_runner build --delete-conflicting-outputs` — 生成代码

## 目录结构
- `lib/features/` — 按功能模块拆分，每个模块含 models/ providers/ screens/ widgets/
- `lib/core/` — 共享工具、常量、主题
- `lib/core/network/` — Dio 拦截器、API 封装
- `lib/core/router/` — GoRouter 配置
- `lib/core/theme/` — ThemeData 定义
- `assets/` — 图片、字体、JSON

## 注意事项
- API base URL 从 `.env` 读取，不同 flavor 加载不同文件
- `pubspec.yaml` 依赖锁版本，不要用 `^`
- Dio 拦截器会自动刷新 token，不要在业务层手动处理 401
- 列表分页统一用 `PagingController`，offset/cursor 二选一
- NEVER 提交 `*.g.dart`、`*.freezed.dart` 到版本库
```
