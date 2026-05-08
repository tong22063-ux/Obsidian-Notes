# Flutter Login Demo

一个 Flutter 用户登录 Demo，演示 AI 辅助项目初始化的完整 Harness 流程。

---

## A. 项目结构

```
lib/
├── main.dart                # 入口
├── app.dart                 # MaterialApp 配置
├── features/
│   └── login/
│       ├── login_page.dart  # 登录页面 UI
│       ├── login_form.dart  # 登录表单组件
│       └── auth_service.dart # Mock 认证服务
├── models/
│   └── user.dart            # 用户模型
└── theme/
    └── app_theme.dart       # 主题配置
```

- `test/` — 测试文件
- `docs/` — 文档
- `.claude/` — AI 配置
- `.harness/` — 流程规范

---

## B. 工程约束

### Git 规则

- 禁止 force push 到 main
- 禁止提交 .env 或凭证文件
- 提交信息用中文，说明 WHY
- 提交后立即推送

### 代码规范

- 使用 Dart 3 + Flutter 最新稳定版
- 命名：camelCase 变量/方法，PascalCase 类/组件，snake_case 文件名
- Widget 文件不超过 200 行
- 每个 Feature 目录自包含（page + form + service）
- 禁止在 build() 中写业务逻辑

### 质量门禁

提交前：
1. `flutter analyze` 无 error
2. `flutter test` 通过
3. `git diff --stat` 确认变更范围

---

## C. 协作风格

- 简洁、直接、技术严谨
- 先理解再动手，不确定就问
- 实现完成后主动跑 `flutter analyze`
