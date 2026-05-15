# Flutter Login Demo

基于 LeanCloud (Bmob) 的用户登录 App，使用 2026 年最受欢迎的 Flutter 框架栈。

---

## A. 技术栈

| 层 | 框架 | 选型理由 |
|----|------|---------|
| 状态管理 | Riverpod 2.x | 2026 年 Flutter 社区默认选择，编译安全 |
| 路由 | go_router | Flutter 官方推荐，声明式路由 + auth guard |
| 网络 | Dio | 拦截器链、自动 JSON、超时/取消支持 |
| 数据模型 | freezed + json_serializable | 不可变模型 + 代码生成 |
| 存储 | flutter_secure_storage | Keychain/Keystore 级别安全存储 |

---

## B. 项目结构（Clean Architecture）

```
lib/
├── main.dart                          # 入口
├── app.dart                           # ProviderScope + MaterialApp.router
├── core/
│   ├── api/
│   │   ├── bmob_client.dart           # Dio HTTP 客户端 + 拦截器
│   │   └── api_exception.dart         # 类型化异常
│   ├── constants.dart                 # Bmob 凭证
│   ├── router/
│   │   └── app_router.dart            # go_router 配置 + auth guard
│   └── session/
│       └── session_manager.dart       # Secure storage 封装
├── features/
│   ├── auth/
│   │   ├── data/
│   │   │   └── auth_repository.dart   # 数据层：Bmob API 调用
│   │   ├── domain/
│   │   │   └── user.dart              # freezed 模型
│   │   └── presentation/
│   │       ├── providers/
│   │       │   └── auth_provider.dart # Riverpod StateNotifier
│   │       ├── login/
│   │       │   ├── login_page.dart    # ConsumerStatefulWidget
│   │       │   └── login_form.dart    # 表单组件
│   │       └── register/
│   │           └── register_page.dart # ConsumerStatefulWidget
│   └── home/
│       └── presentation/
│           └── home_page.dart         # ConsumerWidget
└── theme/
    └── app_theme.dart                 # 多邻国风格主题
```

---

## C. 核心设计

### 状态管理（Riverpod）

```
authProvider (StateNotifierProvider)
  → AuthNotifier (StateNotifier<AuthState>)
    → AuthState { status, user, error }
      ├─ initial        → 启动中
      ├─ loading        → 请求中
      ├─ authenticated  → 已登录（跳转 /home）
      └─ unauthenticated → 未登录（显示登录页）
```

### 路由守卫

```
任何需要认证的页面
  → go_router redirect
    → 检查 SessionManager
      → 有 token → 验证 session → 有效放行 / 无效跳 /login
      → 无 token → 跳 /login
```

### 网络层（Dio 拦截器链）

```
请求 → BmobSessionInterceptor（注入 Token）
     → BmobErrorInterceptor（错误码 → ApiException）
     → 响应
```

---

## D. 工程约束

### Git 规则

- 禁止 force push 到 main
- 禁止提交 .env 或凭证文件
- 提交信息用中文，说明 WHY
- 提交后立即推送

### 代码规范

- Dart 3 + Flutter 最新稳定版
- 命名：camelCase 变量/方法，PascalCase 类/组件，snake_case 文件名
- Widget 文件不超过 200 行
- 按 Clean Architecture 分层：domain → data → presentation
- 禁止在 build() 中写业务逻辑

### 质量门禁

提交前：
1. `flutter analyze` 无 error
2. `flutter test` 通过
3. `git diff --stat` 确认变更范围
