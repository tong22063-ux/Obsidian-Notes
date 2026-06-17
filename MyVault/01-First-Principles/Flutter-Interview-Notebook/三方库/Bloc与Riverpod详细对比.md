# Bloc 与 Riverpod 详细对比

> 面试总论：**Riverpod** = 依赖注入 + 响应式状态；**BLoC** = 单向数据流 + 事件驱动。不是谁取代谁，而是范式不同。

相关笔记：[[03-Widget体系与状态管理]] · [[07-路由-导航-工程化]] · [[GoRouter详解]]

---

## 问题目录

- [[#一、本质区别]]
- [[#二、核心 API 对比]]
- [[#三、与 BuildContext 的关系]]
- [[#四、依赖注入与组合]]
- [[#五、性能与重建粒度]]
- [[#六、异步与副作用]]
- [[#七、可测试性]]
- [[#八、代码量与团队规范]]
- [[#九、生态与周边]]
- [[#十、适用场景]]
- [[#十一、常见误区]]
- [[#十二、面试话术]]
- [[#十三、对照总表]]

---

## 一、本质区别

```mermaid
flowchart LR
  subgraph Bloc["BLoC 模式"]
    UI1[UI] -->|Event| B[Bloc/Cubit]
    B -->|emit State| UI1
  end

  subgraph Riverpod["Riverpod"]
    UI2[UI] -->|watch/read| P[Provider]
    P -->|notify| UI2
    P --> R[Repository / Service]
  end
```

| 维度 | BLoC / Cubit | Riverpod |
|------|--------------|----------|
| 是什么 | **架构模式**（`flutter_bloc`） | **状态管理库**（Provider 作者升级版） |
| 数据流 | **Event → 处理 → State**（严格单向） | **ref.watch → 变化 → 重建**（响应式） |
| 与 Widget 树 | 通过 `BlocProvider` 挂树 | **不依赖 BuildContext**（2.x 核心） |
| 模板代码 | 多（Event/State/Bloc） | 少（尤其 code generation） |

**Cubit** 是 BLoC 简化版：无 Event，直接 `emit`。

---

## 二、核心 API 对比

### BLoC：Event + State

```dart
sealed class LoginEvent {}
class LoginSubmitted extends LoginEvent {
  LoginSubmitted(this.username, this.password);
}

class LoginState {
  final bool loading;
  final String? error;
  const LoginState({this.loading = false, this.error});
}

class LoginBloc extends Bloc<LoginEvent, LoginState> {
  LoginBloc(this.authRepo) : super(const LoginState()) {
    on<LoginSubmitted>(_onSubmitted);
  }
  final AuthRepo authRepo;

  Future<void> _onSubmitted(
    LoginSubmitted event,
    Emitter<LoginState> emit,
  ) async {
    emit(state.copyWith(loading: true, error: null));
    try {
      await authRepo.login(event.username, event.password);
      emit(state.copyWith(loading: false));
    } catch (e) {
      emit(state.copyWith(loading: false, error: e.toString()));
    }
  }
}

// UI
context.read<LoginBloc>().add(LoginSubmitted(user, pwd));
BlocBuilder<LoginBloc, LoginState>(
  builder: (context, state) =>
      state.loading ? const Loading() : const LoginForm(),
);
```

### Riverpod：Provider + ref

```dart
@riverpod
class Login extends _$Login {
  @override
  LoginState build() => const LoginState();

  Future<void> submit(String user, String pwd) async {
    state = state.copyWith(loading: true);
    try {
      await ref.read(authRepoProvider).login(user, pwd);
      state = state.copyWith(loading: false);
    } catch (e) {
      state = state.copyWith(loading: false, error: e.toString());
    }
  }
}

class LoginPage extends ConsumerWidget {
  @override
  Widget build(BuildContext context, WidgetRef ref) {
    final state = ref.watch(loginProvider);
    return state.loading
        ? const Loading()
        : LoginForm(
            onSubmit: (u, p) =>
                ref.read(loginProvider.notifier).submit(u, p),
          );
  }
}
```

| 对比 | BLoC | Riverpod |
|------|------|----------|
| 触发方式 | `add(Event)` | 直接调 Notifier 方法 |
| 可追溯性 | Event 序列清晰 | 需自行日志/文档 |
| 适用 | 多事件源、强流程 | 依赖组合、全局状态 |

---

## 三、与 BuildContext 的关系

### Provider 的老问题

```dart
Provider.of<Auth>(context); // 依赖树上位置，异步里易踩 mounted
```

### Riverpod

```dart
final auth = ref.read(authProvider); // Repository、Router、测试里都能用
```

### BLoC

- 逻辑在 Bloc 内，不堆在 `build` 里
- 取 Bloc 仍常 `context.read<LoginBloc>()`，要注意 `mounted`

**面试一句**：Riverpod 更彻底脱离 Context；BLoC 更强调 UI 与业务分离。

---

## 四、依赖注入与组合

### Riverpod：Provider 即 DI

```dart
final dioProvider = Provider((ref) => Dio());
final authRepoProvider =
    Provider((ref) => AuthRepo(ref.watch(dioProvider)));

// 测试
container.overrideWith(
  authRepoProvider.overrideWithValue(mockRepo),
);
```

常用能力：

- **family**：`userProvider(id)` 带参数
- **autoDispose**：无人 watch 自动销毁
- **keepAlive**：全局缓存

### BLoC：构造函数注入

```dart
BlocProvider(
  create: (_) => LoginBloc(getIt<AuthRepo>()),
  child: const LoginPage(),
);
```

常配合 **get_it**，DI 与状态分离，不如 Riverpod 一体。

---

## 五、性能与重建粒度

### Riverpod

```dart
final username = ref.watch(
  userProvider.select((u) => u.name),
);
```

### BLoC

```dart
BlocBuilder<LoginBloc, LoginState>(
  buildWhen: (prev, next) => prev.loading != next.loading,
  builder: (context, state) => ...,
);

BlocSelector<LoginBloc, LoginState, bool>(
  selector: (state) => state.loading,
  builder: (context, loading) => ...,
);
```

两者都要配合 **Widget 拆分 + const**。

---

## 六、异步与副作用

| 场景 | BLoC | Riverpod |
|------|------|----------|
| 单次请求 | emit loading → await → emit data | state = loading → await → state = data |
| 竞态 | 自行 cancel / 忽略旧请求 | `ref.invalidate`、取消 token |
| 流式 | `emit.forEach(stream)` | `StreamProvider` |
| 错误态 | State 字段自建 | **`AsyncValue`** 统一 loading/error/data |

```dart
@riverpod
Future<User> user(UserRef ref, String id) async {
  return ref.watch(apiProvider).fetchUser(id);
}

// UI
ref.watch(userProvider(id)).when(
  data: (user) => UserView(user),
  loading: () => const CircularProgressIndicator(),
  error: (e, _) => ErrorWidget(e),
);
```

---

## 七、可测试性

### BLoC — blocTest

```dart
blocTest<LoginBloc, LoginState>(
  'emits loading then success',
  build: () => LoginBloc(mockRepo),
  act: (bloc) => bloc.add(LoginSubmitted('a', 'b')),
  expect: () => [
    const LoginState(loading: true),
    const LoginState(loading: false),
  ],
);
```

擅长断言 **Event → State 序列**（金融流程可追溯）。

### Riverpod — ProviderContainer

```dart
final container = ProviderContainer(
  overrides: [authRepoProvider.overrideWithValue(mockRepo)],
);
addTearDown(container.dispose);
await container.read(loginProvider.notifier).submit('a', 'b');
```

擅长测 **依赖组合与派生状态**。

---

## 八、代码量与团队规范

### BLoC 典型结构

```
login/
  login_event.dart
  login_state.dart
  login_bloc.dart
  login_page.dart
```

规范强、可追溯，样板多。

### Riverpod + code gen

```
login_provider.dart  // @riverpod 生成
login_page.dart
```

更短，团队需约定 Notifier / Repository 分层。

---

## 九、生态与周边

| | BLoC | Riverpod |
|--|------|----------|
| 调试 | `BlocObserver` | `ProviderObserver` |
| 路由 | 需自己接 GoRouter | 与 **redirect + ref** 天然配合 |
| 代码生成 | 手写 Event/State | riverpod_generator |
| 混用 | 可按 feature 划边界，避免同页双源状态 | 同上 |

---

## 十、适用场景

### 更适合 BLoC / Cubit

- 多步骤流程：交易、风控、审批
- 多事件源：用户 + 推送 + WebSocket
- 要强审计、状态序列可测
- 团队已有 BLoC 规范

### 更适合 Riverpod

- 中大型 App、模块多、依赖复杂
- Router / Repository / 测试跨层读状态
- 列表缓存、`family`、`autoDispose`
- 少样板（e 英语宝、Melos 类项目）

### 本项目话术（结合简历）

> 主体 **Riverpod**；极少数强流程核心链路 **Cubit/Bloc**；页面局部 `StatefulWidget` 够用则不滥用。

---

## 十一、常见误区

1. **Riverpod 取代 BLoC** — 范式不同，Riverpod 不自带 UDF
2. **BLoC 一定很重** — 简单页用 Cubit 即可
3. **Provider = Riverpod** — API、编译期安全、无 Context 均不同
4. **同页混用失控** — 按 feature 划边界，避免双源真相

---

## 十二、面试话术

### 30 秒

> BLoC 事件驱动、适合复杂状态机和金融流程追溯；Riverpod 编译期安全、不依赖 Context，DI 和测试方便。我主体用 Riverpod，强流程模块用 Cubit/Bloc。

### 1 分钟

> BLoC：UI dispatch Event，Bloc emit State，blocTest 断言序列。Riverpod：声明 Provider 依赖图，AsyncValue 管异步，select 细粒度刷新。选型：全局/模块/缓存 Riverpod；多事件源、强审计核心交易 Bloc；局部 Stateful 即可。

---

## 十三、对照总表

| 对比项 | BLoC / Cubit | Riverpod |
|--------|--------------|----------|
| 范式 | 事件驱动 UDF | 响应式 + DI |
| Context | 多数需要 | 不需要 |
| 样板代码 | 多 | 少 |
| 异步 | 自建 State 字段 | AsyncValue |
| 细粒度刷新 | buildWhen / BlocSelector | select |
| 测试 | blocTest 状态序列 | Container + override |
| 金融复杂流程 | ⭐⭐⭐⭐⭐ | ⭐⭐⭐ |
| 中大型工程化 | ⭐⭐⭐ | ⭐⭐⭐⭐⭐ |
