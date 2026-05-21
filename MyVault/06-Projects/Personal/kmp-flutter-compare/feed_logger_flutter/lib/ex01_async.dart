/// Exercise 1: Dart 异步 —— 模拟网络请求获取饲料类型，失败时回退本地缓存
///
/// 运行: dart run lib/ex01_async.dart

import 'dart:math';

// ============================================================
// 1. Future<T> —— 单次异步操作
// ============================================================

/// 模拟网络请求：获取饲料类型列表
Future<List<String>> fetchFeedTypesFromNetwork() async {
  // 模拟网络延迟 200-600ms
  final delay = Random().nextInt(400) + 200;
  await Future.delayed(Duration(milliseconds: delay));

  // 模拟 20% 概率请求失败
  if (Random().nextDouble() < 0.2) {
    throw Exception('网络请求超时');
  }

  return ['玉米', '豆粕', '麸皮', '预混料', '青贮'];
}

/// 本地缓存兜底数据
final localFeedTypes = ['玉米', '豆粕', '基础饲料'];

/// 获取饲料类型 —— 网络失败时回退本地
Future<List<String>> getFeedTypes() async {
  try {
    return await fetchFeedTypesFromNetwork();
  } catch (e) {
    print('⚠️ 网络请求失败: $e，使用本地缓存');
    return localFeedTypes;
  }
}

// ============================================================
// 2. Stream<T> —— 流式数据
// ============================================================

/// 用 async* 生成 Stream —— 模拟实时投喂数据流
Stream<String> feedProgressStream(int count) async* {
  for (var i = 1; i <= count; i++) {
    await Future.delayed(const Duration(milliseconds: 300));
    yield '第 $i 批饲料投喂完成 (${(i * 100 / count).toStringAsFixed(0)}%)';
  }
  yield '✅ 全部投喂完成';
}

// ============================================================
// 3. Future 组合 —— 并发请求
// ============================================================

/// 同时请求饲料列表、健康记录、环控数据
Future<Map<String, dynamic>> fetchDashboardData() async {
  final results = await Future.wait([
    fetchFeedTypesFromNetwork(),
    Future.delayed(const Duration(milliseconds: 300), () => ['正常', '正常', '异常']),
    Future.delayed(const Duration(milliseconds: 150), () => {'温度': 26.5, '湿度': 72}),
  ]);

  return {
    '饲料类型': results[0],
    '健康状态': results[1],
    '环控数据': results[2],
  };
}

// ============================================================
// 运行
// ============================================================
void main() async {
  print('=== Exercise 1: Dart 异步 ===\n');

  // Future
  print('1. Future——获取饲料类型:');
  final types = await getFeedTypes();
  print('   结果: $types\n');

  // Stream
  print('2. Stream——投喂进度:');
  await for (final msg in feedProgressStream(3)) {
    print('   $msg');
  }
  print('');

  // Future 组合
  print('3. Future.wait——并发请求仪表盘:');
  final dashboard = await fetchDashboardData();
  dashboard.forEach((k, v) => print('   $k: $v'));
}
