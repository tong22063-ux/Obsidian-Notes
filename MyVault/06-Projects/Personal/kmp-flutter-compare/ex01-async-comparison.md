# Exercise 1: 异步对比 — Dart vs Kotlin

> 同一个功能两边各写一遍，对比差异。

---

## 功能：获取饲料类型列表（网络失败时本地兜底）

### Dart 👇

```dart
/// 模拟网络请求
Future<List<String>> fetchFeedTypesFromNetwork() async {
  final delay = Random().nextInt(400) + 200;
  await Future.delayed(Duration(milliseconds: delay));

  if (Random().nextDouble() < 0.2) {
    throw Exception('网络请求超时');
  }
  return ['玉米', '豆粕', '麸皮', '预混料', '青贮'];
}

/// 本地兜底
final localFeedTypes = ['玉米', '豆粕', '基础饲料'];

/// 网络优先，失败回退
Future<List<String>> getFeedTypes() async {
  try {
    return await fetchFeedTypesFromNetwork();
  } catch (e) {
    print('⚠️ 网络请求失败: $e，使用本地缓存');
    return localFeedTypes;
  }
}
```

### Kotlin 👇

```kotlin
/// 模拟网络请求
suspend fun fetchFeedTypesFromNetwork(): List<String> {
    val delay = Random.nextLong(200, 600)
    delay(delay)

    if (Random.nextDouble() < 0.2) {
        throw Exception("网络请求超时")
    }
    return listOf("玉米", "豆粕", "麸皮", "预混料", "青贮")
}

/// 本地兜底
val localFeedTypes = listOf("玉米", "豆粕", "基础饲料")

/// 网络优先，失败回退
suspend fun getFeedTypes(): List<String> {
    return try {
        fetchFeedTypesFromNetwork()
    } catch (e: Exception) {
        println("⚠️ 网络请求失败: ${e.message}，使用本地缓存")
        localFeedTypes
    }
}
```

### 差异

| 点 | Dart | Kotlin |
|----|------|--------|
| 异步函数关键字 | `Future<T> async` | `suspend` |
| 延迟函数 | `Future.delayed(Duration(...))` | `delay(long)` |
| 随机数 | `Random().nextInt(400)` | `Random.nextLong(200, 600)` |
| try/catch 返回值 | 不能在 try 块里直接 return（需要用变量中转或放外面） | try 是表达式，可以直接 return try { ... } |
| 列表字面量 | `['a', 'b']` | `listOf("a", "b")` |

---

## 流式数据对比

### Dart — async* + Stream

```dart
Stream<String> feedProgressStream(int count) async* {
  for (var i = 1; i <= count; i++) {
    await Future.delayed(const Duration(milliseconds: 300));
    yield '第 $i 批完成';
  }
  yield '✅ 全部完成';
}

// 消费
await for (final msg in feedProgressStream(3)) {
  print(msg);
}
```

### Kotlin — flow {} + Flow

```kotlin
fun feedProgressFlow(count: Int): Flow<String> = flow {
    for (i in 1..count) {
        delay(300)
        emit("第 $i 批完成")
    }
    emit("✅ 全部完成")
}

// 消费
feedProgressFlow(3).collect { msg ->
    println(msg)
}
```

### 差异

| 点 | Dart | Kotlin |
|----|------|--------|
| 流构建 | `async*` + `yield` | `flow {}` 构建器 + `emit()` |
| 流类型 | `Stream<T>` | `Flow<T>` |
| 消费方式 | `await for` | `.collect {}` |
| 背压 | Stream 天然支持 | Flow 天然支持（suspend 挂起） |

---

## 并发请求对比

### Dart — Future.wait

```dart
Future<Map<String, dynamic>> fetchDashboardData() async {
  final results = await Future.wait([
    fetchFeedTypesFromNetwork(),
    fetchHealthStatus(),
    fetchEnvData(),
  ]);

  return {
    '饲料类型': results[0],
    '健康状态': results[1],
    '环控数据': results[2],
  };
}
```

### Kotlin — coroutineScope + async

```kotlin
suspend fun fetchDashboardData(): Map<String, Any> = coroutineScope {
    val feedTypes = async { fetchFeedTypesFromNetwork() }
    val health = async { fetchHealthStatus() }
    val env = async { fetchEnvData() }

    mapOf(
        "饲料类型" to feedTypes.await(),
        "健康状态" to health.await(),
        "环控数据" to env.await(),
    )
}
```

### 差异

| 点 | Dart | Kotlin |
|----|------|--------|
| 并发启动 | `Future.wait([...])` | `coroutineScope { async { } }` |
| 结果取出 | 按数组索引 `results[0]` | 按变量名 `deferred.await()` |
| 类型安全 | 数组取出来是 `dynamic`，要手动转换 | 每个 `async` 返回 `Deferred<T>`，类型明确 |
| 异常处理 | 一个失败全部失败（fail-fast） | 同上，结构化并发 |

**Kotlin 的 async 更类型安全**——`val feedTypes = async { ... }` 返回 `Deferred<List<String>>`，IDE 知道类型。Dart 的 `Future.wait` 返回 `List<dynamic>`，按索引取容易弄混顺序。

---

## Dart 运行结果

```
=== Exercise 1: Dart 异步 ===

1. Future——获取饲料类型:
   结果: [玉米, 豆粕, 麸皮, 预混料, 青贮]

2. Stream——投喂进度:
   第 1 批饲料投喂完成 (33%)
   第 2 批饲料投喂完成 (67%)
   第 3 批饲料投喂完成 (100%)
   ✅ 全部投喂完成

3. Future.wait——并发请求仪表盘:
   饲料类型: [玉米, 豆粕, 麸皮, 预混料, 青贮]
   健康状态: [正常, 正常, 异常]
   环控数据: {温度: 26.5, 湿度: 72}
```

## Kotlin 运行结果

```
=== Exercise 1: Kotlin 异步 ===

1. suspend——获取饲料类型:
   结果: [玉米, 豆粕, 麸皮, 预混料, 青贮]

2. Flow——投喂进度:
   第 1 批饲料投喂完成 (33%)
   第 2 批饲料投喂完成 (66%)
   第 3 批饲料投喂完成 (100%)
   ✅ 全部投喂完成

3. async——并发请求仪表盘:
   饲料类型: [玉米, 豆粕, 麸皮, 预混料, 青贮]
   健康状态: [正常, 正常, 异常]
   环控数据: {温度=26.5, 湿度=72}

🏁 Exercise 1 completed.
```

---

## 学到的

1. **Dart 的 `async`/`await` 和 Kotlin 的 `suspend` 解决同一个问题，语法 90% 相似**
2. **Dart 的 Stream（`async*` + `yield`）和 Kotlin 的 Flow（`flow {}` + `emit()`）语义一样，写法不同**
3. **Kotlin 的 `async {}` 比 Dart 的 `Future.wait` 类型更安全**——每个 async 块返回 Deferred&lt;具体类型&gt;，Dart 的 Future.wait 返回 List&lt;dynamic&gt;
4. **Kotlin 的 `try` 是表达式，可以直接 `return try { ... }`，Dart 不行**
