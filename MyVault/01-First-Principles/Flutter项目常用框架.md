# Flutter 项目常用框架详解

> 按职责分类，每个框架讲清楚：做什么、怎么用、为什么选它、代码示例。
> 打 ★ 的是生产项目实际用过的。

---

## 一、状态管理

### ★ Riverpod

**做什么**：状态管理 + 依赖注入，是 Provider 的作者重写的第二代方案。

**核心概念**：

- Provider 是一个顶层 final 变量，不挂 Widget 树上。这意味着你可以在任何地方访问它——Widget 里、函数里、甚至纯 Dart 类里
- `ref` 是通向所有 Provider 的入口，`ref.read(p)` 读一次，`ref.watch(p)` 持续监听
- `autoDispose` 修饰后，所有监听者消失时自动释放内存

**三种最常用的 Provider 类型**：

```dart
// 1. Provider — 同步值，不变化
final apiBaseUrlProvider = Provider<String>((ref) => 'https://mes.shennong.com/api');

// 2. StateNotifierProvider — 可变状态，需要暴露修改方法
final counterProvider = StateNotifierProvider<CounterNotifier, int>((ref) => CounterNotifier());

// 3. AsyncNotifierProvider — 异步数据流，自动管理 Loading/Data/Error
final feedListProvider = AsyncNotifierProvider<FeedListNotifier, List<FeedRecord>>(
  FeedListNotifier.new,
);
```

**AsyncNotifier 处理离线场景（关键能力）**：

```dart
class FeedListNotifier extends AsyncNotifier<List<FeedRecord>> {
  @override
  Future<List<FeedRecord>> build() async {
    // 第一步：先读本地缓存，UI 秒开
    final local = await ref.read(feedLocalDSProvider).getAll();
    if (local.isNotEmpty) return local;

    // 第二步：异步拉远端，框架自动处理 Loading → Data 过渡
    return ref.read(feedRemoteDSProvider).fetchAll();
  }

  Future<void> submit(FeedRecord record) async {
    // 离线时入队，在线时直接提交
    if (!ref.read(connectivityProvider).isOnline) {
      await ref.read(offlineQueueProvider).enqueue(record);
      return;
    }
    await ref.read(feedRemoteDSProvider).submit(record);
    ref.invalidateSelf(); // 通知所有监听者刷新
  }
}
```

**为什么选 Riverpod 而不是 BLoC？** 见 [[自我介绍#为什么不选 BLoC，选了 Riverpod]]，六个维度逐条对比过了。

---

### ★ BLoC

**做什么**：事件驱动的状态管理。Flutter 社区使用量最大的方案。

**核心概念**：

- **Event**：用户操作（点击按钮、输入文字）封装为事件对象
- **State**：UI 状态的不可变快照
- **Bloc**：接收 Event，执行业务逻辑，产出新 State

**一个完整的 BLoC 功能**：

```dart
// 1. Event
sealed class FeedEvent {}
class LoadFeedList extends FeedEvent {}
class SubmitFeedRecord extends FeedEvent {
  final FeedRecord record;
  SubmitFeedRecord(this.record);
}

// 2. State
sealed class FeedState {}
class FeedLoading extends FeedState {}
class FeedLoaded extends FeedState {
  final List<FeedRecord> records;
  FeedLoaded(this.records);
}
class FeedError extends FeedState {
  final String message;
  FeedError(this.message);
}

// 3. Bloc
class FeedBloc extends Bloc<FeedEvent, FeedState> {
  final FeedRepository repo;
  FeedBloc(this.repo) : super(FeedLoading()) {
    on<LoadFeedList>((event, emit) async {
      emit(FeedLoading());
      try {
        final data = await repo.fetchAll();
        emit(FeedLoaded(data));
      } catch (e) {
        emit(FeedError(e.toString()));
      }
    });
    on<SubmitFeedRecord>((event, emit) async {
      await repo.submit(event.record);
      add(LoadFeedList()); // 提交后重新加载
    });
  }
}

// 4. Widget 中使用
BlocBuilder<FeedBloc, FeedState>(
  builder: (context, state) => switch (state) {
    FeedLoading() => const CircularProgressIndicator(),
    FeedLoaded(:final records) => ListView.builder(/* ... */),
    FeedError(:final message) => Text('错误: $message'),
  },
);
```

**BLoC 的优点**：事件流清晰可追溯、社区庞大文档充足、`blocTest` 测试工具成熟。

**BLoC 的代价**：Event + State + Bloc 三个文件是每个功能的最小单元。17 个模块 × 每个模块 3-5 个功能 ≈ 50+ 组 Event/State/Bloc，文件数和模板代码量会很大。

---

### ★ Provider

**做什么**：Riverpod 的前身，Google 早期推荐的 InheritedWidget 封装。

**跟 Riverpod 的区别**：Provider 的提供者注册在 Widget 树上，`context.read<T>()` 靠类型查找。问题有两个：一是 Widget 树层级决定 Provider 可用范围，二是类型查找在复杂项目中可能冲突（两个 `ChangeNotifierProvider<int>` 谁在前谁被读到）。

**现在还用吗**：新项目直接上 Riverpod。老项目如果是 Provider 可以继续用，迁移成本不高——同样是 Remi 写的，API 风格相近。

---

### GetX

**做什么**：全家桶——状态管理 + 路由 + 依赖注入，合三为一。

**争议在哪**：GetX 内部大量用 `context` 绕过 Flutter 的 Widget 树体系，官方团队和部分社区开发者认为破坏了 Flutter 的设计约束。但它的性能确实好——用 `.obs` 响应式变量的方式写起来很快。清铢项目用过，小团队快速出活没问题，大团队多人协作建议 Riverpod/BLoC。

---

## 二、网络层

### ★ Dio

**做什么**：Dart/Flutter 最主流的 HTTP 客户端，替代 Dart 官方轻量的 `http` 包。

**核心能力**：

```
拦截器链（洋葱模型）
请求 → AuthInterceptor → RetryInterceptor → LogInterceptor → 真正发请求
                                                         ↓
响应 ← AuthInterceptor ← RetryInterceptor ← LogInterceptor ← 收到响应
```

**拦截器示例——Token 无感刷新**：

```dart
class AuthInterceptor extends Interceptor {
  @override
  void onRequest(RequestOptions options, RequestInterceptorHandler handler) {
    final token = ref.read(authProvider).accessToken;
    options.headers['Authorization'] = 'Bearer $token';
    handler.next(options);
  }

  @override
  void onError(DioException err, ErrorInterceptorHandler handler) async {
    if (err.response?.statusCode == 401) {
      // 加锁防止并发刷新
      await _refreshLock.acquire();
      try {
        final newToken = await ref.read(authProvider).refresh();
        err.requestOptions.headers['Authorization'] = 'Bearer $newToken';
        final retry = await dio.fetch(err.requestOptions); // 重放原请求
        handler.resolve(retry);
      } finally {
        _refreshLock.release();
      }
    } else {
      handler.next(err);
    }
  }
}
```

**其他拦截器**：

- **RetryInterceptor**：网络超时 → 指数退避重试（1s → 2s → 4s，最多 3 次）
- **LogInterceptor**：开发环境打印请求 URL、参数、响应、耗时
- **CacheInterceptor**：GET 请求先返回缓存，再异步刷新

**取消请求**：`dio.close()` 或 `CancelToken`——页面退出时取消正在进行的 API 调用，释放资源。

**文件上传带进度**：

```dart
final formData = FormData.fromMap({
  'file': MultipartFile.fromBytes(bytes, filename: 'report.xlsx'),
});
await dio.post('/upload', data: formData, onSendProgress: (sent, total) {
  print('${(sent / total * 100).toStringAsFixed(0)}%');
});
```

---

### ★ Retrofit (for Dio)

**做什么**：把网络接口定义从手写 Dio 调用变成注解声明，自动生成代码。

```dart
// 定义接口
@RestApi(baseUrl: 'https://mes.shennong.com/api')
abstract class MesApi {
  factory MesApi(Dio dio) = _MesApi;

  @GET('/feed/records')
  Future<List<FeedRecordDTO>> getFeedRecords(
    @Query('cursor') String? cursor,
    @Query('limit') int limit,
  );

  @POST('/feed/records')
  Future<void> submitFeedRecord(@Body() FeedRecordDTO record);

  @MultiPart()
  @POST('/upload')
  Future<String> uploadFile(@Part() File file);
}
```

`dart run build_runner build` 之后自动生成 `_MesApi`，所有 URL、Query 参数、序列化全自动。改接口 → 改注解 → 重新跑一次 build，不会出现手写 URL 拼错的问题。

---

### ★ connectivity_plus

```dart
// 监听网络状态
connectivity_plus.Stream.value.listen((result) {
  if (result.contains(ConnectivityResult.mobile) ||
      result.contains(ConnectivityResult.wifi)) {
    ref.read(syncEngineProvider).flush(); // 恢复在线 → 自动同步
  }
});
```

---

## 三、本地存储

### ★ Drift（原 Moor）

**做什么**：Dart 原生 SQLite ORM，类型安全，用 Dart 写 SQL，编译期校验。

**为什么不用 Hive/SharedPreferences**：养殖数据结构化程度高——饲料记录有时间、品种、数量、单价；健康台账有体温、用药记录、疫苗批次。这些数据需要按日期范围查询、按字段过滤、做聚合统计。SharedPreferences 是扁平的 KV 存储，做不了这些。Hive 可以存对象但没有 SQL 的查询能力。

**定义表**：

```dart
// 用 Dart 定义表结构，不用手写 SQL
@DataClassName('FeedRecord')
class FeedRecords extends Table {
  IntColumn get id => integer().autoIncrement()();
  TextColumn get feedType => text()();        // 饲料类型
  RealColumn get quantity => real()();         // 数量(kg)
  DateTimeColumn get feedTime => dateTime()(); // 投喂时间
  TextColumn get operatorId => text()();       // 操作员
  IntColumn get syncStatus => integer().withDefault(const Constant(0))(); // 0=未同步 1=已同步
}
```

**流式查询——数据一变 UI 自动更新**：

```dart
// Drift 的 watch() 返回 Stream，结合 Riverpod 的 StreamProvider
final feedStreamProvider = StreamProvider<List<FeedRecord>>((ref) {
  return ref.read(dbProvider).watchFeedRecords();
});
// UI 层 watch 这个 Provider，数据库一更新界面自动刷新
```

**离线队列的实现**：

```dart
// PendingOperation 表：存所有等待同步的操作
class PendingOperations extends Table {
  IntColumn get id => integer().autoIncrement()();
  TextColumn get operationType => text()();   // 'create' | 'update' | 'delete'
  TextColumn get payloadJson => text()();     // 操作体 JSON
  DateTimeColumn get createdAt => dateTime()();
}

// SyncEngine：网络恢复后按序重放
class SyncEngine {
  Future<void> flush() async {
    final pending = await db.pendingOperationsDao.getAllSorted();
    for (final op in pending) {
      try {
        await _executeOp(op);            // 重放操作
        await db.deleteOp(op.id);        // 成功后删除
      } catch (e) {
        break;                           // 失败就停，等下次重试
      }
    }
  }
}
```

---

### ★ SharedPreferences

**做什么**：简单 KV 存储，适合 settings。底层在 iOS 用 `NSUserDefaults`，Android 用 `SharedPreferences`。

**适用场景**：用户设置（语速、音量、主题），非敏感的 Token，App 首次启动标记。

**不适用**：结构化业务数据、需要查询/过滤的数据、大型 JSON。

---

### ★ flutter_secure_storage

**做什么**：iOS Keychain / Android Keystore 加密存储。

```dart
final storage = FlutterSecureStorage();
await storage.write(key: 'accessToken', value: token);
final token = await storage.read(key: 'accessToken');
```

**存什么**：Access Token、Refresh Token、API Key。SharedPreferences 是明文存储，root 之后能直接读，敏感信息必须放 secure storage。

---

### Hive / Isar

**Hive**：纯 Dart 实现的轻量 NoSQL，不需要原生依赖。适合简单缓存（字典缓存、配置缓存）。Isar 是 Hive v2，性能大幅提升，支持索引和查询。如果不需要 SQL 的事务和连表能力，Isar 比 Drift 更轻量。

---

## 四、路由

### ★ GoRouter

**做什么**：声明式路由，替代 Navigator 2.0 的复杂 API。

**为什么选它**：Flutter 官方的 Navigator 2.0 API 太底层——RouteInformationParser、RouterDelegate 要自己写。GoRouter 把这些全封装了，三条核心能力就够了：

**1. 声明式路由定义**：

```dart
final router = GoRouter(
  initialLocation: '/login',
  routes: [
    GoRoute(path: '/login', builder: (_, __) => const LoginPage()),
    ShellRoute(
      builder: (_, __, child) => AppShell(child: child), // 带底部导航的外壳
      routes: [
        GoRoute(path: '/home', builder: (_, __) => const HomePage()),
        GoRoute(
          path: '/feed/:id',
          builder: (_, state) => FeedDetailPage(id: state.pathParameters['id']!),
        ),
      ],
    ),
  ],
);
```

**2. Redirect 认证守卫**：

```dart
GoRouter(
  redirect: (context, state) {
    final isLoggedIn = ref.read(authProvider).isLoggedIn;
    final isLoginPage = state.matchedLocation == '/login';

    if (!isLoggedIn && !isLoginPage) return '/login';   // 未登录 → 强制跳登录
    if (isLoggedIn && isLoginPage) return '/home';      // 已登录 → 跳过登录页
    return null; // null = 放行
  },
  routes: [/* ... */],
);
```

**3. 类型安全的路径参数**：`/feed/:id` → `state.pathParameters['id']`，不需要手动解析 URL。

---

### AutoRoute

代码生成路由——定义路由类，`build_runner` 生成路由代码。类型更安全但多了一层代码生成步骤。小项目 GoRouter 更直接。

---

## 五、序列化 & 代码生成

### ★ Freezed

**做什么**：生成不可变数据类——`==`、`hashCode`、`copyWith`、`toString`、`fromJson/toJson` 全自动。

**定义**：

```dart
@freezed
class FeedRecord with _$FeedRecord {
  const factory FeedRecord({
    required int id,
    required String feedType,
    required double quantity,
    required DateTime feedTime,
    required String operatorId,
    @Default(0) int syncStatus,
  }) = _FeedRecord;

  factory FeedRecord.fromJson(Map<String, dynamic> json) =>
      _$FeedRecordFromJson(json);
}
```

**生成后自动拥有**：

```dart
final a = FeedRecord(id: 1, feedType: '玉米', quantity: 50.0, feedTime: DateTime.now(), operatorId: 'u123');
final b = a.copyWith(quantity: 60.0);           // 部分字段更新
print(a == b);                                  // false（自动生成 ==）
final json = a.toJson();                        // 自动生成
final restored = FeedRecord.fromJson(json);     // 自动生成
```

**为什么用 Freezed 而不是手写**：一个模块十几个 model，17 个模块上百个 model。手写 copyWith 是机械重复且容易漏字段。Freezed 编译期生成，缺字段直接报错。

---

### ★ json_serializable

Freezed 的底层序列化依赖。`@JsonKey(name: 'feed_type')` 标注 JSON 字段名与 Dart 字段名的映射，`fromJson` / `toJson` 全自动。

```dart
@freezed
class FeedRecord with _$FeedRecord {
  const factory FeedRecord({
    @JsonKey(name: 'feed_type') required String feedType,  // JSON: "feed_type" → Dart: feedType
    @JsonKey(name: 'feed_time') required DateTime feedTime,
  }) = _FeedRecord;
}
```

---

### ★ Pigeon

**做什么**：类型安全的 Platform Channel 代码生成。手写 MethodChannel 的字符串拼错是运行时崩溃——Dart 写 `'getBatteryLevel'`，Android 写成 `"getBateryLevel"`（少了个 t），编译全过，跑起来才炸。Pigeon 通过一套 Dart 接口定义，自动生成三端代码，编译期保证一致性。

```dart
// pigeon/mes_native.dart — 定义一次
@HostApi()
abstract class MesNativeApi {
  String getDeviceId();
  bool connectBluetooth(String macAddress);
  Uint8List? readNfcTag();
}
```

运行 `dart run pigeon` 自动生成：Dart 调用代码 + Android Kotlin 实现模板 + iOS Swift 实现模板。

---

## 六、UI & 组件

### ★ cached_network_image

图片三级缓存：内存 → 磁盘 → 网络。养殖现场拍摄的照片（耳标、体征图）用这个展示，第二次打开秒出。

```dart
CachedNetworkImage(
  imageUrl: photo.url,
  placeholder: (_, __) => const ShimmerEffect(),
  errorWidget: (_, __, ___) => const Icon(Icons.broken_image),
);
```

### ★ fl_chart

养殖数据可视化——猪只体重增长曲线、饲料消耗趋势、环控温湿度波动。三行代码出图：

```dart
LineChart(
  LineChartData(
    lineBarsData: [LineChartBarData(spots: weightSpots)],
  ),
);
```

---

## 七、依赖注入

### Riverpod 自带 DI

Riverpod 的核心设计就是 DI。Provider 声明数据类型，`ref.read(xxx)` 就是注入。

```dart
// 声明
final feedRepoProvider = Provider<FeedRepository>((ref) {
  return FeedRepositoryImpl(ref.read(feedRemoteDSProvider), ref.read(feedLocalDSProvider));
});

// 注入并使用
class FeedListNotifier extends AsyncNotifier<List<FeedRecord>> {
  @override
  Future<List<FeedRecord>> build() async {
    final repo = ref.read(feedRepoProvider);  // DI
    return repo.fetchAll();
  }
}
```

不需要 get_it、injectable，Riverpod 一个体系搞定。

---

### GetIt + injectable

如果你用 BLoC（BLoC 不自带 DI），通常搭配 GetIt 做服务定位 + injectable 做代码生成。两个框架各管一摊，多一层维护成本。这就是为什么 Riverpod 在 DI 维度上有优势——少一个体系。

---

## 八、工程管理

### ★ Melos

**做什么**：Dart/Flutter 的 monorepo 管理工具。一个仓库管理多个 package/app，统一依赖版本、统一 lint、统一跑测试、统一发版。

**核心命令**：

```bash
melos bootstrap    # 一键对齐所有子包的依赖版本
melos analyze       # 所有子包跑 dart analyze
melos test          # 所有子包跑测试
melos exec -- dart run build_runner build  # 所有子包执行任意命令
```

**神农项目中的应用**：

```
shennong_mobile/
├── apps/
│   ├── ubao/          # 神农 U 宝
│   └── ufu/           # 神农 U 服
├── packages/
│   ├── core/          # 共享内核
│   ├── design_system/ # UI 组件库
│   ├── mes_api/       # MES API 协议
│   └── native_bridge/ # 原生桥接
└── melos.yaml
```

U 宝依赖 mes_api 2.0，U 服依赖 mes_api 1.5 → `melos bootstrap` 自动检测并警告版本冲突，防止上线后才炸。

---

## 九、测试

### flutter_test + mocktail

```dart
// 创建 mock
class MockFeedRepo extends Mock implements FeedRepository {}

void main() {
  test('提交饲料记录成功后刷新列表', () async {
    final mockRepo = MockFeedRepo();
    when(() => mockRepo.submit(any())).thenAnswer((_) async {});

    // Riverpod 测试：overrideWith 注入 mock
    final container = ProviderContainer(
      overrides: [feedRepoProvider.overrideWith((ref) => mockRepo)],
    );

    final notifier = container.read(feedListProvider.notifier);
    await notifier.submit(testRecord);

    verify(() => mockRepo.submit(testRecord)).called(1);
  });
}
```

### integration_test

在真机/模拟器上跑完整的用户操作流程——打开 App → 登录 → 新建饲料记录 → 提交 → 验证列表更新。这是保证核心流程不回归的最后一道防线。

---

## 十、监控 & CI/CD

### Sentry

捕获线上错误并带上完整的 Dart 调用栈 + 设备信息 + 用户操作路径。

```dart
await SentryFlutter.init((options) {
  options.dsn = 'https://xxx@sentry.io/xxx';
  options.tracesSampleRate = 1.0;
}, appRunner: () => runApp(MyApp()));
```

### ★ DevTools

Flutter 自带的性能分析器。看 UI Thread 和 Raster Thread 各帧耗时、内存占用曲线、网络请求瀑布图。

### Fastlane

自动打包签名上传——

```ruby
# Fastfile
lane :beta do
  flutter_build(flavor: "staging")
  upload_to_testflight       # iOS → TestFlight
  upload_to_play_store(track: 'internal')  # Android → 内部测试
end
```

---

## 神农 U 宝项目推荐组合

```
状态管理     Riverpod               ← 多模块内存可控 + 异步离线友好
网络         Dio + Retrofit         ← 拦截器链 + 注解式 API
本地存储     Drift + flutter_secure_storage  ← 结构化养殖数据 + Token 加密
路由         GoRouter               ← 声明式 + redirect 认证守卫
序列化       Freezed + json_serializable  ← 不可变 model 自动生成
工程管理     Melos                  ← 两个 App 共享 4 个包
原生桥接     Pigeon                 ← 蓝牙/NFC 类型安全
离线队列     自实现 SyncEngine + Drift ← 离线优先的第一需求
监控         Sentry + DevTools      ← 线上崩溃 + 本地性能分析
CI/CD       GitHub Actions + Fastlane
测试         flutter_test + mocktail + integration_test
```
