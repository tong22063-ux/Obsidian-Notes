# Plan: 用户登录功能

## 需求理解
实现一个 Flutter 登录页面：用户名+密码输入，表单验证，Mock 认证服务，登录成功/失败状态展示。

## 领域模型

**User** — 用户实体
- username: String
- (password 不存储，仅传输)

## Widget 树设计

```
MaterialApp
 └── LoginPage (Scaffold)
      ├── AppBar (标题)
      └── LoginForm (Form)
           ├── TextFormField (用户名)
           ├── TextFormField (密码)
           ├── ElevatedButton (登录)
           └── 结果提示 (SnackBar / Text)
```

## Feature 划分

```
lib/features/login/
├── login_page.dart      # 页面容器 + 状态管理
├── login_form.dart      # 表单 UI + 验证逻辑
└── auth_service.dart    # Mock 认证（模拟 1.5s 延迟）

lib/models/
└── user.dart            # 用户数据模型

lib/theme/
└── app_theme.dart       # Material 3 主题配置
```

## 技术选型与理由

| 选择 | 理由 |
|------|------|
| StatefulWidget | 简单场景不需要状态管理框架 |
| Form + GlobalKey<FormState> | 内置表单验证，无需第三方库 |
| Mock AuthService | 演示用，不依赖后端 |
| Material 3 | 最新 Material Design |

## 状态机

```
IDLE → LOADING → SUCCESS (→ 自动回到 IDLE)
      → LOADING → FAILURE (→ 显示错误)
```

## 验收标准
- [ ] 用户名和密码为空时显示验证错误
- [ ] 用户名少于 3 个字符时显示验证错误
- [ ] 密码少于 6 个字符时显示验证错误
- [ ] 输入 admin/admin123 登录成功，显示欢迎信息
- [ ] 输入其他凭据登录失败，显示错误信息
- [ ] 登录过程中显示加载动画，按钮禁用
