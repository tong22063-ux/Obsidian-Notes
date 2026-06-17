# GoRouter 详解

> **GoRouter** 是 Flutter 官方推荐的 **Router 2.0 声明式路由**封装库：用 **URL / 路由状态** 驱动页面，而不是手动 `push/pop`。

相关笔记：[[07-路由-导航-工程化]] · [[Bloc与Riverpod详细对比]] · [[03-Widget体系与状态管理]]

---

## 问题目录

- [[#一、为什么需要 GoRouter]]
- [[#二、与 Navigator 1.0 的关系]]
- [[#三、核心概念]]
- [[#四、最小可用示例]]
- [[#五、路径参数与查询参数]]
- [[#六、redirect 路由守卫]]
- [[#七、与 Riverpod 集成]]
- [[#八、嵌套路由与底部 Tab]]
- [[#九、深链接与 Web]]
- [[#十、错误页与路由监听]]
- [[#十一、常见坑]]
- [[#十二、与其他方案对比]]
- [[#十三、面试话术]]

---

## 一、为什么需要 GoRouter

### Navigator 1.0 的局限

```dart
Navigator.push(context, MaterialPageRoute(builder: (_) => DetailPage()));
Navigator.pop(context);
```

- **命令式**：人指挥栈，状态和 URL 容易不一致
- 深链接、Web URL、**路由恢复** 要自己拼
- 复杂 Tab + 内层栈难维护

### Router 2.0 + GoRouter

- **声明式**：配置「路径 → 页面」表，**当前 URL 决定显示什么**
- 开箱：**redirect**（登录守卫）、**嵌套**、**ShellRoute**（Tab 壳）、**深链接**
- 官方维护，和 Flutter 版本同步

**一句话**：中大型 / Web / 金融 App 需要外部跳转、权限守卫时，用 **GoRouter**，不要自研路由栈。

---

## 二、与 Navigator 1.0 的关系

```
                    MaterialApp.router
                           │
                    GoRouter (配置)
                           │
              RouterDelegate + RouteInformationParser
                           │
                    Navigator 2.0 底层仍操作页面栈
```

GoRouter **不是替代 Navigator**，而是在 Router 2.0 之上提供：

| 能力 | 1.0 手写 | GoRouter |
|------|----------|----------|
| push/pop | ✅ 简单 | 通过 `context.go` / `push` |
| URL 同步 | ❌ | ✅ |
| 深链接 | 难 | ✅ `initialLocation` |
| 登录 redirect | 自己写 | ✅ `redirect` |
| Tab 嵌套 | 极易乱 | ✅ `ShellRoute` / `StatefulShellRoute` |

---

## 三、核心概念

| 概念 | 含义 |
|------|------|
| **location** | 当前完整路径，如 `/user/123/order?from=home` |
| **path** | 路由模式，如 `/user/:id` |
| **name** | 路由名，用 `goNamed` 跳转，避免硬编码路径 |
| **redirect** | 跳转前拦截，返回新路径或 `null` 放行 |
| **refreshListenable** | 监听对象变化后重新跑 `redirect`（如登录态） |
| **ShellRoute** | 外层壳（如 Scaffold + BottomNav）不变，内层子路由切换 |
| **StatefulShellRoute** | 每个 Tab 独立导航栈（最常见底部 Tab） |
| **extra** | 非 URL 可序列化的对象参数（大对象、回调慎用） |

### 跳转 API 区别（面试常问）

| API | 行为 |
|-----|------|
| `context.go('/home')` | **替换**当前栈到目标（类似清栈再进） |
| `context.push('/detail')` | **压栈**，可 `pop` 返回 |
| `context.replace('/x')` | 替换栈顶 |
| `context.pop()` | 弹出 |
| `goNamed('detail', pathParameters: {...})` | 按 name 跳，类型更安全 |

**金融 App 注意**：支付结果页、登录后首页常用 **`go`** 防止用户返回到敏感页；详情页用 **`push`**。

---

## 四、最小可用示例

```dart
final _rootNavigatorKey = GlobalKey<NavigatorState>();

final goRouter = GoRouter(
  navigatorKey: _rootNavigatorKey,
  initialLocation: '/',
  routes: [
    GoRoute(
      path: '/',
      name: 'home',
      builder: (context, state) => const HomePage(),
      routes: [
        GoRoute(
          path: 'detail/:id', // 实际路径 /detail/:id
          name: 'detail',
          builder: (context, state) {
            final id = state.pathParameters['id']!;
            return DetailPage(id: id);
          },
        ),
      ],
    ),
    GoRoute(
      path: '/login',
      name: 'login',
      builder: (context, state) => const LoginPage(),
    ),
  ],
);

// MaterialApp
MaterialApp.router(
  routerConfig: goRouter,
);
```

---

## 五、路径参数与查询参数

```dart
GoRoute(
  path: '/product/:productId',
  builder: (context, state) {
    final productId = state.pathParameters['productId']!;
    final from = state.uri.queryParameters['from']; // ?from=banner
    return ProductPage(id: productId, from: from);
  },
);

// 跳转
context.goNamed(
  'product',
  pathParameters: {'productId': '42'},
  queryParameters: {'from': 'banner'},
);
```

### 参数传递选型

| 方式 | 适用 | 注意 |
|------|------|------|
| **pathParameters** | id 等短标识 | 会出现在 URL，适合深链接 |
| **queryParameters** | 来源、tab 索引 | 字符串，需解析 |
| **extra** | 复杂对象 | **不能**深链接恢复；Web 刷新丢失 |
| **全局状态** | 用户信息 | Riverpod / Bloc，路由只传 id |

**最佳实践**：路由只传 **id**，详情数据用 Provider 按 id 拉取。

---

## 六、redirect 路由守卫

```dart
GoRouter(
  redirect: (BuildContext context, GoRouterState state) {
    final isLoggedIn = /* 读登录态 */;
    final loggingIn = state.matchedLocation == '/login';

    if (!isLoggedIn && !loggingIn) {
      return '/login?redirect=${Uri.encodeComponent(state.uri.toString())}';
    }
    if (isLoggedIn && loggingIn) {
      return '/';
    }
    return null; // 不拦截
  },
  refreshListenable: authListenable, // 登录态变化时重算 redirect
  routes: [...],
);
```

### redirect 执行时机

- 每次路由变化（`go` / `push` / 深链接进入）
- `refreshListenable` 通知时 **重新执行**

### 常见守卫场景

| 场景 | 做法 |
|------|------|
| 未登录 | redirect → `/login` |
| 无权限 | redirect → `/403` |
| KYC 未完成 | redirect → `/kyc` |
| 维护模式 | 全局 redirect → `/maintenance` |

---

## 七、与 Riverpod 集成

推荐：**GoRouter 作为 Provider**，登录态变化时重建或 refresh。

```dart
@riverpod
GoRouter appRouter(AppRouterRef ref) {
  final auth = ref.watch(authProvider);

  return GoRouter(
    initialLocation: '/',
    refreshListenable: auth, // auth 实现 Listenable，登录变化触发 redirect
    redirect: (context, state) {
      final loggedIn = ref.read(authProvider).isLoggedIn;
      if (!loggedIn && state.matchedLocation != '/login') {
        return '/login';
      }
      return null;
    },
    routes: [...],
  );
}

// MaterialApp.router
class App extends ConsumerWidget {
  @override
  Widget build(BuildContext context, WidgetRef ref) {
    final router = ref.watch(appRouterProvider);
    return MaterialApp.router(routerConfig: router);
  }
}
```

**要点**：

- `redirect` 里用 `ref.read` 读最新状态
- 登录成功后 `ref.invalidate` 或 `Listenable.notifyListeners()` 触发 redirect 重算
- 避免在 `redirect` 里做 **耗时异步**（应同步读缓存态）

### 与 BLoC 集成

```dart
refreshListenable: GoRouterRefreshStream(authBloc.stream),
```

`AuthBloc` 状态变化 → 触发 redirect，思路相同。

---

## 八、嵌套路由与底部 Tab

### ShellRoute（共享外壳）

```dart
ShellRoute(
  builder: (context, state, child) {
    return ScaffoldWithNavBar(child: child); // child 是当前子路由页面
  },
  routes: [
    GoRoute(path: '/a', builder: ...),
    GoRoute(path: '/b', builder: ...),
  ],
),
```

### StatefulShellRoute（每 Tab 独立栈）— 主流

```dart
StatefulShellRoute.indexedStack(
  builder: (context, state, navigationShell) {
    return Scaffold(
      body: navigationShell,
      bottomNavigationBar: BottomNav(
        currentIndex: navigationShell.currentIndex,
        onTap: navigationShell.goBranch,
      ),
    );
  },
  branches: [
    StatefulShellBranch(routes: [GoRoute(path: '/home', ...)]),
    StatefulShellBranch(routes: [GoRoute(path: '/trade', ...)]),
    StatefulShellBranch(routes: [GoRoute(path: '/mine', ...)]),
  ],
),
```

| 场景 | 选型 |
|------|------|
| 仅切换 Tab、无各自返回栈 | `ShellRoute` |
| 每 Tab 内可 push 多级 | **`StatefulShellRoute`** |
| 金融 App 交易 Tab 多层级 | StatefulShellRoute |

---

## 九、深链接与 Web

### 深链接

```dart
GoRouter(
  initialLocation: '/',
  // Android: AndroidManifest intent-filter
  // iOS: Info.plist URL Types / Universal Links
);
```

外部 `myapp://product/123` 或 `https://app.com/product/123` → 匹配 `GoRoute` → 打开对应页。

### Web

- 浏览器地址栏与 `location` **自动同步**
- `go` 会改 URL；刷新页面需路由表能解析该 path
- **不要用 extra 传刷新后必需的数据**

---

## 十、错误页与路由监听

```dart
GoRouter(
  errorBuilder: (context, state) => NotFoundPage(uri: state.uri),
  routes: [...],
);

// 全局埋点
GoRouter(
  observers: [MyRouteObserver()], // 实现 NavigatorObserver
);
```

`GoRouter.of(context).routerDelegate` 可拿当前配置做调试。

---

## 十一、常见坑

| 坑 | 原因 | 解决 |
|----|------|------|
| redirect 死循环 | 未登录跳 login，login 又 redirect | login 路由排除在守卫外 |
| `go` 后无法返回 | `go` 替换栈 | 需要返回用 `push` |
| extra 刷新丢失 | Web 无 extra | 只传 id，数据走 Provider |
| Tab 状态乱 | 共用单栈 | 用 StatefulShellRoute |
| redirect 里 await | 阻塞导航 | 同步读内存登录态 |
| 子路由 path 写错 | 子 route 不以 `/` 开头 | 父子拼接成完整 path |

---

## 十二、与其他方案对比

| | Navigator 1.0 | GoRouter | GetX 路由 |
|--|---------------|----------|-----------|
| 范式 | 命令式 | 声明式 | 命令式 + 魔法 |
| 深链接 | 弱 | 强 | 一般 |
| URL/Web | 弱 | 强 | 一般 |
| 类型安全 | 中 | 高（name + 参数） | 低 |
| 与 Riverpod | 需胶水 | 天然 | 耦合 GetX |
| 金融大型项目 | 不推荐 | **推荐** | 慎用 |

---

## 十三、面试话术

### 30 秒

> 我们项目用 GoRouter 做声明式路由，基于 Router 2.0，URL 驱动页面。用 redirect 做登录和权限守卫，StatefulShellRoute 做底部 Tab 每栏独立栈，路径参数传 id，详情数据走 Riverpod。比 Navigator 1.0 更适合深链接和 Web，也比自研路由省维护成本。

### 常追问速答

| 问题 | 答 |
|------|-----|
| go 和 push 区别？ | go 替换栈；push 压栈可 pop |
| 怎么做登录守卫？ | redirect + refreshListenable |
| 参数怎么传？ | path/query 可深链接；大对象用 id + Provider |
| 和 Navigator 2.0 关系？ | GoRouter 是上层封装，底层仍是 2.0 |
| 为什么不用 GetX 路由？ | 与状态强耦合、大型项目难统一规范 |

### 结合简历

> 清铢 / 企业办公、金融模块：统一路由表、登录 redirect、模块化按 **name** 注册路由，和 Riverpod 登录态联动。
