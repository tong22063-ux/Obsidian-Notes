# KMP vs Flutter 对比学习路线

> 同一个项目用两套技术栈各写一遍，对比着学。不是看完文档再写，是边写边对比。

---

## 学习策略

**不是先学完一个再学另一个。同一个概念同时在两边写一遍，对比差异。**

```
Dart 异步 (Future/Stream)  ←→  Kotlin 异步 (suspend/Flow)
Flutter Widget 树           ←→  Compose Composable 树
Riverpod 状态管理            ←→  Koin + ViewModel
Drift SQLite               ←→  SQLDelight
Dio 网络请求                ←→  Ktor
GoRouter 路由               ←→  Compose Navigation
```

每学一个概念，两边各写 50 行代码，放在同一个笔记里对比。

---

## 项目：养殖记录本（Feed Logger）

> 神农 U 宝的「饲料业务」模块简化版——一个离线优先的饲料投喂记录 App。

**功能清单**：

1. 登录/鉴权
2. 饲料记录列表（分页、下拉刷新）
3. 新建饲料记录（表单、校验）
4. 离线提交（断网时暂存，恢复后自动同步）
5. 数据统计图表（本月饲料消耗趋势）

**两个版本都实现这 5 个功能，每个功能写完后对比。**

---

## 阶段 0：环境搭建

### Flutter

```bash
flutter create feed_logger_flutter
cd feed_logger_flutter
flutter pub add riverpod dio drift go_router freezed json_serializable fl_chart
flutter pub add --dev build_runner riverpod_generator
```

### KMP

用 IntelliJ IDEA 或 Android Studio 的 KMP 向导创建项目，选 Compose Multiplatform。

```kotlin
// build.gradle.kts 加依赖
// Ktor, SQLDelight, Koin, kotlinx-serialization
```

**对比点**：Flutter 一条 CLI 命令搞定，KMP 要配 Gradle + 多 source set。

---

## 阶段 1：语言基础对比

### Dart vs Kotlin 语法速查

| 概念 | Dart | Kotlin |
|------|------|--------|
| 变量 | `var x = 1` / `final y = 2` / `const z = 3` | `var x = 1` / `val y = 2` / `const val z = 3` |
| 可空 | `String? name` | `String? name` |
| 空安全调用 | `name?.length` | `name?.length` |
| 空值默认 | `name ?? 'unknown'` | `name ?: "unknown"` |
| 非空断言 | `name!` | `name!!` |
| 数据类 | `@freezed` 或手写 | `data class` 关键字 |
| 扩展函数 | `extension on String {}` | `fun String.isEmail(): Boolean` |
| 列表 | `[1, 2, 3]` | `listOf(1, 2, 3)` |
| 不可变列表 | `const [1, 2, 3]` | `listOf(1, 2, 3)` |
| Map | `{'a': 1}` | `mapOf("a" to 1)` |
| 解构 | `var (a, b) = record` | `val (a, b) = pair` |

### 异步对比

```dart
// Dart: async/await + Stream
Future<String> fetchData() async {
  final response = await dio.get('/api/data');
  return response.data.toString();
}

Stream<int> countStream() async* {
  for (var i = 0; i < 10; i++) {
    await Future.delayed(Duration(seconds: 1));
    yield i;
  }
}
```

```kotlin
// Kotlin: suspend + Flow
suspend fun fetchData(): String {
    val response = httpClient.get("/api/data")
    return response.bodyAsText()
}

fun countFlow(): Flow<Int> = flow {
    for (i in 0..9) {
        delay(1000)
        emit(i)
    }
}
```

**关键差异**：Dart 的 `async*` 生成 Stream，Kotlin 的 `flow {}` 构建器生成 Flow。语义几乎一样，写法不同。

### 动手写

**练习 1**：两边各写一个函数，从"网络"获取饲料类型列表，失败时返回本地缓存的默认列表。

---

## 阶段 2：UI 框架对比

### 声明式 UI 的共同思想

```
UI = f(state)

Flutter:  Widget build(BuildContext context) { ... }
Compose:  @Composable fun Screen() { ... }
```

都是声明式：你描述 UI 应该长什么样，框架负责在 state 变化时重新渲染。

### Widget vs Composable

```dart
// Flutter — 万物皆 Widget
class FeedCard extends StatelessWidget {
  final FeedRecord record;
  const FeedCard({required this.record});

  @override
  Widget build(BuildContext context) {
    return Card(
      child: Padding(
        padding: EdgeInsets.all(16),
        child: Column(
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [
            Text(record.feedType, style: Theme.of(context).textTheme.titleMedium),
            SizedBox(height: 8),
            Text('${record.quantity} kg'),
          ],
        ),
      ),
    );
  }
}
```

```kotlin
// Compose — 万物皆 Composable 函数
@Composable
fun FeedCard(record: FeedRecord) {
    Card {
        Column(
            modifier = Modifier.padding(16.dp),
            horizontalAlignment = Alignment.Start,
        ) {
            Text(record.feedType, style = MaterialTheme.typography.titleMedium)
            Spacer(Modifier.height(8.dp))
            Text("${record.quantity} kg")
        }
    }
}
```

**关键差异**：
- Flutter 的 Widget 是类，Compose 的 Composable 是函数——没有 `this`，更简洁
- Flutter 用 `Padding(child: ...)`，Compose 用 `Modifier.padding()`
- Flutter 的样式来自 `Theme.of(context)`，Compose 的样式来自 `MaterialTheme`

### 状态在 UI 中的使用

```dart
// Flutter — Consumer + ref.watch
Consumer(builder: (context, ref, _) {
  final state = ref.watch(feedListProvider);
  return switch (state) {
    AsyncLoading() => const CircularProgressIndicator(),
    AsyncData(:final value) => ListView.builder(/* value */),
    AsyncError(:final error) => Text('$error'),
    _ => const SizedBox(),
  };
});
```

```kotlin
// Compose — collectAsStateWithLifecycle
@Composable
fun FeedListScreen(viewModel: FeedViewModel = koinViewModel()) {
    val state by viewModel.feedListState.collectAsStateWithLifecycle()

    when (state) {
        is UiState.Loading -> CircularProgressIndicator()
        is UiState.Success -> LazyColumn { items((state as UiState.Success).data) { FeedCard(it) } }
        is UiState.Error -> Text((state as UiState.Error).message)
    }
}
```

**关键差异**：
- Flutter 的 `ref.watch` 返回 AsyncValue（自动三态），Compose 的 `collectAsStateWithLifecycle` 手动处理三态
- Flutter 的 Riverpod 是框架层管理状态，Compose 的 ViewModel 是 Android 架构组件

### 动手写

**练习 2**：两边各写一个 FeedListScreen——显示饲料记录列表，带下拉刷新。

---

## 阶段 3：状态管理对比

### Flutter (Riverpod)

```dart
// 1. 声明 Provider
final feedRepoProvider = Provider<FeedRepository>((ref) => FeedRepositoryImpl(
  ref.read(feedRemoteDSProvider),
  ref.read(feedLocalDSProvider),
));

// 2. AsyncNotifier 管理数据流
final feedListProvider = AsyncNotifierProvider<FeedListNotifier, List<FeedRecord>>(
  FeedListNotifier.new,
);

class FeedListNotifier extends AsyncNotifier<List<FeedRecord>> {
  @override
  Future<List<FeedRecord>> build() async {
    final local = await ref.read(feedLocalDSProvider).getAll();
    if (local.isNotEmpty) return local;
    return ref.read(feedRemoteDSProvider).fetchAll();
  }

  Future<void> submit(FeedRecord record) async {
    await ref.read(feedRepoProvider).submit(record);
    ref.invalidateSelf();
  }
}
```

### KMP (ViewModel + StateFlow)

```kotlin
// 1. Koin 注入
val feedModule = module {
    single<FeedRepository> { FeedRepositoryImpl(get(), get()) }
    viewModelOf(::FeedListViewModel)
}

// 2. ViewModel 管理数据流
class FeedListViewModel(
    private val repo: FeedRepository,
) : ViewModel() {

    private val _feedListState = MutableStateFlow<UiState<List<FeedRecord>>>(UiState.Loading)
    val feedListState: StateFlow<UiState<List<FeedRecord>>> = _feedListState.asStateFlow()

    init { loadFeedList() }

    private fun loadFeedList() {
        viewModelScope.launch {
            val local = repo.getLocalRecords()
            if (local.isNotEmpty()) {
                _feedListState.value = UiState.Success(local)
            }
            try {
                val remote = repo.fetchRemote()
                _feedListState.value = UiState.Success(remote)
            } catch (e: Exception) {
                _feedListState.value = UiState.Error(e.message ?: "Unknown")
            }
        }
    }

    fun submit(record: FeedRecord) {
        viewModelScope.launch {
            repo.submit(record)
            loadFeedList()
        }
    }
}
```

**关键差异**：
- Riverpod 的 `build()` 自动处理异步，StateFlow 要手动在 `init` 里调
- Riverpod 的 `ref.invalidateSelf()` 触发重建，ViewModel 要手动调 `loadFeedList()`
- Riverpod 的 AsyncNotifier 三态自动，ViewModel 要手动 `_state.value = UiState.XXX`
- KMP 的 ViewModel 依赖 `viewModelScope` 管理协程生命周期

### 动手写

**练习 3**：两边各实现饲料记录的增删查（CRUD），对比代码量。

---

## 阶段 4：网络层对比

### Flutter (Dio)

```dart
@RestApi(baseUrl: 'https://api.feed-logger.com')
abstract class FeedApi {
  factory FeedApi(Dio dio) = _FeedApi;

  @GET('/records')
  Future<List<FeedRecordDTO>> getRecords(
    @Query('cursor') String? cursor,
    @Query('limit') int limit,
  );

  @POST('/records')
  Future<void> createRecord(@Body() FeedRecordDTO record);
}
```

### KMP (Ktor)

```kotlin
class FeedApi(private val client: HttpClient) {
    suspend fun getRecords(cursor: String?, limit: Int): List<FeedRecordDTO> {
        return client.get("/records") {
            parameter("cursor", cursor)
            parameter("limit", limit)
        }.body()
    }

    suspend fun createRecord(record: FeedRecordDTO) {
        client.post("/records") {
            setBody(record)
        }
    }
}
```

**关键差异**：
- Dio + Retrofit 用注解生成代码（不用手写 URL），Ktor 在 Kotlin DSL 里手写
- Dio 的拦截器通过 `interceptors.add()`，Ktor 通过 `install(Plugin)`
- Ktor 的 `suspend` 函数天然支持 Kotlin 协程，Dio 返回 Future

### 动手写

**练习 4**：两边各加 Token 拦截器和日志拦截器。

---

## 阶段 5：本地存储对比

### Flutter (Drift)

```dart
// 表定义
class FeedRecords extends Table {
  IntColumn get id => integer().autoIncrement()();
  TextColumn get feedType => text()();
  RealColumn get quantity => real()();
  DateTimeColumn get feedTime => dateTime()();
  IntColumn get syncStatus => integer().withDefault(const Constant(0))();
}

// 流式查询——数据变 UI 自动更新
Stream<List<FeedRecord>> watchAll() {
  return (select(feedRecords)..orderBy([(t) => OrderingTerm.desc(t.feedTime)])).watch();
}
```

### KMP (SQLDelight)

```sql
-- src/commonMain/sqldelight/com/feedlogger/FeedDatabase.sq
CREATE TABLE feed_records (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  feed_type TEXT NOT NULL,
  quantity REAL NOT NULL,
  feed_time TEXT NOT NULL,
  sync_status INTEGER NOT NULL DEFAULT 0
);

selectAll:
SELECT * FROM feed_records ORDER BY feed_time DESC;

watchAll:
SELECT * FROM feed_records ORDER BY feed_time DESC;
```

```kotlin
// 流式查询——转成 Kotlin Flow
fun watchAll(): Flow<List<FeedRecord>> {
    return db.feedRecordsQueries.watchAll()
        .asFlow()
        .mapToList(Dispatchers.Default)
}
```

**关键差异**：
- Drift 用 Dart 定义表（编译期校验），SQLDelight 用 `.sq` 文件手写 SQL
- Drift 的 `watch()` 直接返回 Stream，SQLDelight 的 `watchAll()` 返回 Flow 但需要手动 `asFlow().mapToList()`
- Drift 的迁移更方便（Dart 代码里声明版本差异），SQLDelight 要手写 `.sqm` 迁移文件

### 动手写

**练习 5**：两边各实现离线队列——断网时操作入队，恢复后重放。

---

## 阶段 6：路由对比

### Flutter (GoRouter)

```dart
final router = GoRouter(
  redirect: (context, state) {
    final loggedIn = ref.read(authProvider).isLoggedIn;
    if (!loggedIn && state.matchedLocation != '/login') return '/login';
    return null;
  },
  routes: [
    GoRoute(path: '/login', builder: (_, __) => const LoginPage()),
    GoRoute(path: '/home', builder: (_, __) => const HomePage()),
    GoRoute(
      path: '/feed/:id',
      builder: (_, state) => FeedDetailPage(id: state.pathParameters['id']!),
    ),
  ],
);
```

### Compose Navigation

```kotlin
@Composable
fun AppNavHost(navController: NavHostController) {
    NavHost(navController, startDestination = "login") {
        composable("login") { LoginScreen(navController) }
        composable("home") { HomeScreen(navController) }
        composable("feed/{id}") { backStackEntry ->
            FeedDetailScreen(backStackEntry.arguments?.getString("id") ?: "")
        }
    }
}
```

**关键差异**：
- GoRouter 声明式集中管理，Compose Navigation 用 `NavHost` 块内声明
- GoRouter 的 redirect 做认证守卫很直观，Compose Navigation 要在每个 composable 里判断
- GoRouter 的路由是全局单例，Compose Navigation 的 NavController 跟 Composable 作用域绑定

---

## 阶段 7：跨平台机制对比

### Flutter 的 expect/actual

Flutter 没有语言级的 expect/actual。跨平台差异通过 **Platform Channel** 或 **条件导入** 处理：

```dart
// 条件导入
import 'platform_stub.dart'
    if (dart.library.io) 'platform_mobile.dart'
    if (dart.library.js) 'platform_web.dart';
```

### KMP 的 expect/actual

Kotlin 语言原生支持：

```kotlin
// commonMain — 声明
expect fun getDeviceId(): String

// androidMain — Android 实现
actual fun getDeviceId(): String =
    Settings.Secure.getString(context.contentResolver, Settings.Secure.ANDROID_ID)

// iosMain — iOS 实现
actual fun getDeviceId(): String =
    UIDevice.currentDevice.identifierForVendor?.UUIDString ?: ""
```

**关键差异**：KMP 的 expect/actual 是语言级特性，编译期强制检查所有平台都实现了。Flutter 靠运行时桥接，漏了不会编译报错。

---

## 对比速查总表

| 维度 | Flutter | KMP (Compose) |
|------|---------|---------------|
| 语言 | Dart | Kotlin |
| UI | Widget 类 | Composable 函数 |
| 状态管理 | Riverpod/BLoC | ViewModel + StateFlow |
| 异步 | Future/Stream | suspend/Flow |
| 网络 | Dio + Retrofit | Ktor |
| 本地数据库 | Drift | SQLDelight |
| 路由 | GoRouter | Compose Navigation |
| DI | Riverpod 自带 | Koin |
| 序列化 | Freezed + json_serializable | kotlinx.serialization |
| 跨平台差异 | Platform Channel / 条件导入 | expect/actual（语言级） |
| 工程管理 | Melos | Gradle + version catalog |
| 测试 | flutter_test + mocktail | kotlin.test + MockK |
| IDE | VS Code / Android Studio | IntelliJ IDEA / Android Studio |
| 热重载 | Hot Reload（1 秒内） | Hot Reload（Compose 支持） |
| 入门时间 | 1-2 月 | 2-4 月 |

---

## 推荐学习节奏

```
第 1 周：环境搭建 + Dart/Kotlin 语法对比
         → 练习 1：异步函数对比

第 2 周：UI 布局对比
         → 练习 2：FeedListScreen 两边各写一版

第 3 周：状态管理 + 网络层
         → 练习 3 & 4：CRUD + 拦截器

第 4 周：本地存储 + 离线队列
         → 练习 5：离线优先架构

第 5-6 周：完整 App——饲料记录本
         → 5 个功能全部实现，两边跑通
```

每周末写一篇对比笔记，记录：这周学到的概念在两边各怎么实现、哪个更顺手、为什么。
