# FlutterBoost 详解

> **FlutterBoost** 是阿里开源的混合栈导航方案：把原生页面和 Flutter 页面放进同一个统一导航栈管理，用户感觉不到页面是原生还是 Flutter。

相关笔记：[[07-路由-导航-工程化]] · [[08-平台通信与插件开发]] · [[GoRouter详解]]

---

## 问题目录

- [[#一、为什么要用 FlutterBoost]]
- [[#二、核心架构]]
- [[#三、初始化配置]]
- [[#四、Android 侧接入]]
- [[#五、iOS 侧接入]]
- [[#六、Flutter 侧路由注册]]
- [[#七、页面跳转 API]]
- [[#八、生命周期管理]]
- [[#九、共享 Engine 的坑与隔离方案]]
- [[#十、与 go_router 的对比与选择]]
- [[#十一、面试高频追问]]

---

## 一、为什么要用 FlutterBoost

### 纯 Flutter 路由的死角

Navigator 1.0/2.0 和 go_router 都只管理 Flutter 自己的页面。当一个 App 是 **Native + Flutter 混合**（存量 App 渐进式迁移）时：

```
原生 Activity（首页）
    │ push
    ▼
Flutter 页面 A（商品详情）
    │ push
    ▼
原生 Activity（支付页）  ← Navigator 管不了这一步
```

两套导航栈各管各的，会出现：
- 原生 push 到 Flutter，返回时回不到正确的原生页面
- Flutter 侧生命周期（onResume/onPause）和原生不同步
- 每个 Flutter 页面独立创建 Engine，内存爆炸

### FlutterBoost 的解法

接管整个 App 的导航栈，原生和 Flutter 统一管理：

```
┌──────────────────────────────────┐
│        App 统一导航栈              │
│  Native → Flutter → Native → ... │
│          ↑ FlutterBoost 接管      │
│    ┌───────────────────────┐     │
│    │ 唯一 Container（Activity/VC）│
│    │ 唯一 Flutter Engine         │
│    │ BoostNavigator（替代 Navigator）│
│    └───────────────────────┘     │
│          ↑ MethodChannel          │
│    ┌──────────────────┐          │
│    │ 原生路由代理层     │          │
│    └──────────────────┘          │
└──────────────────────────────────┘
```

---

## 二、核心架构

### 三层结构

| 层 | 职责 | 关键类 |
|------|------|--------|
| **原生路由层** | 拦截原生跳转请求，转发给 Flutter | `FlutterBoostDelegate`（Android）/ `FLBFlutterBoostDelegate`（iOS） |
| **通信层** | 原生与 Dart 双向传递导航指令 | `MethodChannel`，消息协议内置在 Boost 中 |
| **Flutter 路由层** | 替代默认 Navigator，响应原生导航指令 | `BoostNavigator`，拦截 `push`/`pop` 并通过 Channel 同步原生 |

### 核心流程

```
原生 push Flutter 页面：
  Android: FlutterBoost.instance().open("pageA", params)
      → MethodChannel → Dart: BoostNavigator.push("pageA")
      → 创建 Widget 并推入 Flutter 内部栈

Flutter pop 回原生：
  Dart: BoostNavigator.pop()
      → MethodChannel → Android: FlutterBoostDelegate.popRoute()
      → 原生关闭 Container Activity/VC
```

### 关键设计：单 Engine 复用

所有 Flutter 页面**共享同一个 Flutter Engine**，运行在同一个 Isolate 中。好处是内存节省（避免多次创建 Engine），代价是全局状态污染风险（见第九节）。

---

## 三、初始化配置

### pubspec.yaml

```yaml
dependencies:
  flutter_boost: ^4.5.0  # 3.0+ 适配空安全，4.0+ 适配 Flutter 3.22+
```

### Flutter 侧入口改造

```dart
// main.dart
import 'package:flutter_boost/flutter_boost.dart';

void main() {
  // 1. 注册路由表
  final router = FlutterRouter.init();

  // 2. 创建 BoostNavigator，替代默认 Navigator
  runApp(MyApp(router: router));
}

class FlutterRouter {
  static BoostNavigator init() {
    return BoostNavigator(
      routeFactory: (settings) {
        // settings.name = "pageA", settings.arguments = params
        switch (settings.name) {
          case 'pageA':
            return PageRouteBuilder(pageBuilder: (_, __, ___) => PageA());
          case 'pageB':
            return PageRouteBuilder(pageBuilder: (_, __, ___) => PageB(arguments: settings.arguments));
          default:
            return PageRouteBuilder(pageBuilder: (_, __, ___) => NotFoundPage());
        }
      },
    );
  }
}

class MyApp extends StatelessWidget {
  final BoostNavigator router;
  const MyApp({required this.router});

  @override
  Widget build(BuildContext context) {
    return MaterialApp.router(
      routerDelegate: router.routerDelegate,
      routeInformationParser: router.routeInformationParser,
    );
  }
}
```

---

## 四、Android 侧接入

### Application 初始化

```kotlin
// MyApplication.kt
class MyApplication : Application() {
    override fun onCreate() {
        super.onCreate()
        // 1. 设置代理
        FlutterBoost.instance().setup(this, BoostDelegate(), null)
    }
}
```

### 实现 FlutterBoostDelegate

```kotlin
class BoostDelegate : FlutterBoostDelegate {
    override fun pushNativeRoute(path: String, arguments: Map<String, Any>?) {
        // Flutter 触发跳转原生页面
        when (path) {
            "nativePay" -> {
                context.startActivity(Intent(context, PayActivity::class.java))
            }
        }
    }

    override fun pushFlutterRoute(path: String, arguments: Map<String, Any>?) {
        // 原生触发跳转 Flutter 页面 → 打开 Container
        val intent = FlutterBoostActivity
            .createWithBoostParams(path, arguments, context)
        context.startActivity(intent)
    }

    override fun popRoute(uniqueId: String) {
        // Flutter pop 时通知原生关闭 Container
        FlutterBoost.instance().currentActivity?.finish()
    }
}
```

### Container Activity

```kotlin
// FlutterBoostActivity.kt — 承载所有 Flutter 页面的统一容器
class FlutterBoostActivity : FlutterBoostFragmentActivity() {
    companion object {
        fun createWithBoostParams(
            url: String, params: Map<String, Any>?, context: Context
        ): Intent {
            return CachedEngineIntentBuilder
                .createWithBoostParams(FlutterBoostActivity::class.java)
                .url(url)
                .params(params as Map<String, Any>?)
                .build(context)
        }
    }
}
```

---

## 五、iOS 侧接入

### AppDelegate 设置

```swift
// AppDelegate.swift
@main
class AppDelegate: FlutterAppDelegate {
    override func application(
        _ application: UIApplication,
        didFinishLaunchingWithOptions launchOptions: [UIApplication.LaunchOptionsKey: Any]?
    ) -> Bool {
        // 设置代理
        FlutterBoost.instance().setup(application, delegate: BoostDelegate())
        return super.application(application, didFinishLaunchingWithOptions: launchOptions)
    }
}
```

### 实现 FLBFlutterBoostDelegate

```swift
class BoostDelegate: NSObject, FLBFlutterBoostDelegate {
    func pushNativeRoute(_ path: String, arguments: [String: Any]?) {
        // Flutter 触发跳转原生
        if path == "nativePay" {
            let vc = PayViewController()
            navigationController?.pushViewController(vc, animated: true)
        }
    }

    func pushFlutterRoute(_ path: String, uniqueId: String, arguments: [String: Any]?) {
        // 原生触发跳转 Flutter
        let vc = FlutterBoostContainerViewController.create(
            withPath: path, uniqueId: uniqueId, arguments: arguments
        )
        navigationController?.pushViewController(vc, animated: true)
    }

    func popRoute(_ uniqueId: String) {
        // Flutter pop → 关闭 Container
        navigationController?.popViewController(animated: true)
    }
}
```

---

## 六、Flutter 侧路由注册

### 完整的路由表

```dart
class AppRouter {
  static final Map<String, PageBuilder> routes = {
    'home': (settings, uniqueId) {
      return PageRouteBuilder(
        pageBuilder: (_, __, ___) => HomePage(),
        settings: settings,
      );
    },
    'detail': (settings, uniqueId) {
      final args = settings.arguments as Map<String, dynamic>;
      return PageRouteBuilder(
        pageBuilder: (_, __, ___) => DetailPage(productId: args['id']),
        settings: settings,
      );
    },
  };

  static BoostNavigator init() {
    return BoostNavigator(routeFactory: (settings) {
      final builder = routes[settings.name];
      if (builder != null) {
        return builder(settings, settings.name);
      }
      return PageRouteBuilder(
        pageBuilder: (_, __, ___) => const NotFoundPage(),
      );
    });
  }
}
```

**关键规则**：
- `settings.name` 必须与原生侧 `open("pageName")` 一致
- 路由参数通过 `settings.arguments` 传递，原生侧 `params` 会自动序列化为 Dart Map
- 不要使用 `Navigator.of(context).push()`——必须通过 `BoostNavigator` 或 FlutterBoost API

---

## 七、页面跳转 API

### 原生 → Flutter

```kotlin
// Android
FlutterBoost.instance().open("detail", mapOf("id" to "123"))

// 带结果回调
FlutterBoost.instance().open("detail", mapOf("id" to "123"))
    .then { result -> Log.d("Result", result.toString()) }
```

```swift
// iOS
FlutterBoost.instance().open("detail", arguments: ["id": "123"])
```

### Flutter → 原生

```dart
// 跳转原生页面
FlutterBoost.instance().open("nativePay", arguments: {"amount": 100});

// 关闭当前 Flutter 页面并传结果
FlutterBoost.instance().close(result: {"status": "paid"});
```

### Flutter → Flutter

```dart
// 推送新 Flutter 页面
BoostNavigator.of().push("detail", arguments: {"id": "123"});

// 返回
BoostNavigator.of().pop(result: {"selected": true});
```

---

## 八、生命周期管理

### FlutterBoost 的生命周期映射

| 原生生命周期 | Flutter 侧回调 | 说明 |
|-------------|---------------|------|
| `onCreate` | `ContainerNavigatorObserver.didPush` | 页面首次创建 |
| `onResume` | `AppLifecycleState.resumed` | 页面回到前台 |
| `onPause` | `AppLifecycleState.paused` | 跳转其他页面 |
| `onStop` | `AppLifecycleState.inactive` | 页面不可见 |
| `onDestroy` | `ContainerNavigatorObserver.didPop` | 页面销毁 |

### 在 Flutter Widget 中监听

```dart
class DetailPage extends StatefulWidget {
  @override
  State<DetailPage> createState() => _DetailPageState();
}

class _DetailPageState extends State<DetailPage> with WidgetsBindingObserver {
  @override
  void initState() {
    super.initState();
    WidgetsBinding.instance.addObserver(this);
  }

  @override
  void didChangeAppLifecycleState(AppLifecycleState state) {
    if (state == AppLifecycleState.resumed) {
      // 页面回到前台，恢复动画/音视频
    } else if (state == AppLifecycleState.paused) {
      // 页面进入后台，暂停动画/释放摄像头
    }
  }

  @override
  void dispose() {
    WidgetsBinding.instance.removeObserver(this);
    super.dispose();
  }
}
```

---

## 九、共享 Engine 的坑与隔离方案

### 三大经典坑

**1. 全局状态污染**

所有 Flutter 页面共享同一个 Isolate → 路由表、全局变量、DI 容器（Provider/Riverpod）全部共享：

```dart
// 这个变量在所有 Flutter 页面间共享
int globalCounter = 0;

// 页面 A 改了它，页面 B 读到的也是改后的值
```

**隔离方案**：

```dart
// 每个页面用独立的 ProviderScope（Riverpod）
class PageA extends StatelessWidget {
  @override
  Widget build(BuildContext context) {
    return ProviderScope(
      overrides: [pageACounterProvider.overrideWith((ref) => 0)],
      child: PageAContent(),
    );
  }
}
```

**2. 路由表冲突**

FlutterBoost 和 go_router / Navigator 2.0 的路由表不能共存。FlutterBoost 的 `routeFactory` 和 go_router 的 `GoRouter` 同时注册会导致导航行为异常。

**结论**：用了 FlutterBoost 就别再用 go_router，路由统一由 Boost 管理。

**3. 后台页面仍在运行**

原生页面 A → Flutter 页面 B → 原生页面 C。此时页面 B 的 Flutter Widget 仍在 Isolate 中存活——动画还在跑、Timer 还在计时、网络请求还在回调。

**防御**：
```dart
// 在 didChangeAppLifecycleState 中主动暂停
@override
void didChangeAppLifecycleState(AppLifecycleState state) {
  if (state == AppLifecycleState.paused) {
    _animationController?.stop();
    _timer?.cancel();
  }
}
```

### 什么时候该用多 Engine？

如果隔离需求极强（比如不同 Flutter 页面属于不同业务团队），可以考虑多 Engine：

```dart
// 创建独立 Engine
FlutterEngine engine = FlutterEngine(context);
engine.dartExecutor.executeDartEntrypoint(DartExecutor.DartEntrypoint.createDefault());
```

代价：每个 Engine 额外 19MB+ 内存，Android 上 Engine 总数建议不超过 3 个。

---

## 十、与 go_router 的对比与选择

| 维度 | FlutterBoost | go_router |
|------|-------------|-----------|
| 用途 | 混合栈（Native + Flutter） | 纯 Flutter 路由 |
| 导航范围 | 原生页面 + Flutter 页面 | 仅 Flutter 页面 |
| Engine | 共享一个 | 无需关心 |
| 学习成本 | 高（需理解三端交互） | 低 |
| 生态 | 阿里维护，社区中等 | 官方推荐，生态最好 |
| 适用 | Native App 渐进迁移 Flutter | 纯 Flutter 新项目 |

**选择决策树**：

```
项目有原生页面需要和 Flutter 共存？
  ├─ 是 → FlutterBoost
  └─ 否 → 纯 Flutter？
            ├─ 是 → go_router
            └─ 想用 Router 2.0 但不想手写 → go_router
```

> 更多 go_router 细节 → 见 [[GoRouter详解]]

---

## 十一、面试高频追问

### 1. "FlutterBoost 和 go_router 能一起用吗？"

**不能**。两者都会接管路由栈，同时注册会造成导航行为混乱。选了 FlutterBoost 就统一用它管理所有跳转。

### 2. "共享 Engine 不会内存泄漏吗？"

**会，如果不注意的话**。共享 Engine 意味着 Flutter 页面 pop 后，Widget 从树中移除但 Isolate 仍在运行。必须主动在生命周期回调中释放资源——动画暂停、Timer 取消、Stream 关闭。

### 3. "FlutterBoost 的 MethodChannel 通信和普通 Plugin 有什么不同？"

本质相同，都是 MethodChannel。但 FlutterBoost 的 Channel 是框架内置的，不需要开发者自己注册——导航指令、页面入栈出栈、参数传递全由 Boost 内部 Channel 自动完成。开发者只需实现 `routeFactory` 和原生的 `BoostDelegate`。

### 4. "什么时候不该用 FlutterBoost？"

- 纯 Flutter 新项目 → 直接用 go_router
- 只有 1-2 个 Flutter 页面 → 直接用 `MethodChannel` 手动管理，不需要 Boost 这么重
- 团队没有原生开发经验 → Boost 要求 Android/iOS 侧都写代码

### 5. "FlutterBoost 有什么已知问题？"

- 4.x 版本和 Flutter 3.22+ 偶有兼容性问题，升级前查看 changelog
- 复杂嵌套路由场景（Tab 内嵌 Flutter 页面 + 各自独立导航栈）需要额外处理
- 社区活跃度不如 go_router，遇到冷门 Bug 修复周期较长
- 共享 Engine 导致的内存和状态管理需要额外编码规范约束

---

## 相关笔记

- [[07-路由-导航-工程化]] — FlutterBoost 入门版概述 + 面试题
- [[GoRouter详解]] — 纯 Flutter 路由方案对比
- [[08-平台通信与插件开发]] — MethodChannel 底层原理
- [[05-性能优化与内存治理]] — 多 Engine 内存管理
