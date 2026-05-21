/// Exercise 1: Kotlin 异步 —— 模拟网络请求获取饲料类型，失败时回退本地缓存
///
/// 对应 Flutter: lib/ex01_async.dart
/// 运行: 通过 Desktop App 的 main 入口

package com.learner

import kotlinx.coroutines.*
import kotlinx.coroutines.flow.*
import kotlin.random.Random

// ============================================================
// 1. suspend 函数 —— 单次异步操作
// ============================================================

/// 模拟网络请求：获取饲料类型列表
suspend fun fetchFeedTypesFromNetwork(): List<String> {
    // 模拟网络延迟 200-600ms
    val delay = Random.nextLong(200, 600)
    delay(delay)

    // 模拟 20% 概率请求失败
    if (Random.nextDouble() < 0.2) {
        throw Exception("网络请求超时")
    }

    return listOf("玉米", "豆粕", "麸皮", "预混料", "青贮")
}

/// 本地缓存兜底数据
val localFeedTypes = listOf("玉米", "豆粕", "基础饲料")

/// 获取饲料类型 —— 网络失败时回退本地
suspend fun getFeedTypes(): List<String> {
    return try {
        fetchFeedTypesFromNetwork()
    } catch (e: Exception) {
        println("⚠️ 网络请求失败: ${e.message}，使用本地缓存")
        localFeedTypes
    }
}

// ============================================================
// 2. Flow<T> —— 流式数据
// ============================================================

/// 用 flow {} 构建 Flow —— 模拟实时投喂数据流
fun feedProgressFlow(count: Int): Flow<String> = flow {
    for (i in 1..count) {
        delay(300)
        val percent = (i * 100 / count)
        emit("第 $i 批饲料投喂完成 (${percent}%)")
    }
    emit("✅ 全部投喂完成")
}

// ============================================================
// 3. 并发请求 —— async/await
// ============================================================

/// 同时请求饲料列表、健康记录、环控数据
suspend fun fetchDashboardData(): Map<String, Any> = coroutineScope {
    val feedTypesDeferred = async { fetchFeedTypesFromNetwork() }
    val healthDeferred = async {
        delay(300)
        listOf("正常", "正常", "异常")
    }
    val envDeferred = async {
        delay(150)
        mapOf("温度" to 26.5, "湿度" to 72)
    }

    mapOf(
        "饲料类型" to feedTypesDeferred.await(),
        "健康状态" to healthDeferred.await(),
        "环控数据" to envDeferred.await(),
    )
}

// ============================================================
// 运行入口 —— 放到 desktopApp 的 main 里调用
// ============================================================
suspend fun runExercise01() {
    println("=== Exercise 1: Kotlin 异步 ===\n")

    // suspend
    println("1. suspend——获取饲料类型:")
    val types = getFeedTypes()
    println("   结果: $types\n")

    // Flow
    println("2. Flow——投喂进度:")
    feedProgressFlow(3).collect { msg ->
        println("   $msg")
    }
    println("")

    // 并发
    println("3. async——并发请求仪表盘:")
    val dashboard = fetchDashboardData()
    dashboard.forEach { (k, v) -> println("   $k: $v") }
}
