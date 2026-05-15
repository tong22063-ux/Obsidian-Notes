# Flutter + AI 工程化面试 20 题——答题思路与参考

> 适用岗位：要求移动端底层 + AI 工程化的复合型 Flutter/Android/iOS 开发岗。

---

## 一、Flutter 与跨平台架构

### 1. 状态管理选型：如何处理流式响应等复杂状态？

**推荐**：BLoC 或 Riverpod。

- **为何选型**：AI 对话涉及多种异步状态（等待中、接收流、生成完毕、网络错误），BLoC 的事件驱动（Event → State）非常适合这种有限状态机逻辑；Riverpod 则在组合多个异步流（StreamProvider）时更简洁。
- **流式数据流转**：后端返回 SSE 流时，在 Repository 层接收 `Stream<String>`，BLoC/Notifier 监听该流，通过 `yield` 或修改 state 不断触发 UI 增量重绘。
- **局部刷新**：使用 `Selector`（Provider）或 `BlocBuilder` 的 `buildWhen`，确保只有当前正在生成的那个聊天气泡组件在刷新，而不是整个列表重绘。

### 2. 原生能力通信：Platform Channel 原理与 Pigeon 优势？

- **原理**：Platform Channel 基于异步消息传递。Dart 发送消息 → Flutter Engine C++ 层序列化（StandardMessageCodec）→ 路由到原生 UI/后台线程 → 原生处理完回调给 Dart。
- **Pigeon 优势**：手写 MethodChannel 易出现拼写错误和类型强转崩溃。Pigeon 通过一套 Dart 接口定义，自动生成 Dart、Java/Kotlin、ObjC/Swift 的强类型接口代码，类型安全，省模板代码。

### 3. 性能与长列表优化：复杂图文长列表的滑动流畅度优化？

- 使用 `ListView.builder` 实现按需懒加载。
- Markdown 优化：复杂 Markdown 渲染（尤其代码高亮）很耗 CPU。可在后台 Isolate 预解析 AST，或对静态历史气泡用 `RepaintBoundary` 隔离重绘。
- 关注指标：Flutter DevTools Performance 面板，关注 UI Thread（Dart 执行）和 Raster Thread（GPU 光栅化），确保每帧 ≤ 16ms。

### 4. 混合开发引擎管理：add-to-app 的生命周期与内存管理？

- **多引擎痛点**：每次初始化标准 FlutterEngine 都有较大内存开销和启动延迟。
- **解决方案**：`FlutterEngineGroup`——多个 Engine 共享 Isolate 核心和资源（字体、图片缓存），后续启动的 Engine 内存降到几 MB，实现秒开。
- 需在原生宿主 Application 类中全局单例初始化。

### 5. 自定义绘制：60fps 的实时动态波形图实现？

- **实现**：继承 `CustomPainter`，用 Canvas API（`drawPath`、`drawRect`）绘制。
- **驱动**：避免 `setState`。将麦克风分贝值封装为 `ValueNotifier` 或 `AnimationController`，传给 `CustomPainter` 的 `repaint` 参数。
- **隔离重绘**：外层包裹 `RepaintBoundary`，确保高频刷新不触发整个 Element Tree 重评估。

### 6. 三端差异抹平：如何设计统一的抽象层？

- **接口隔离**：Flutter 侧定义纯 Dart 抽象接口（如 `IAgentSystemManager`），定义 `startBackgroundListen()`、`requestPermissions()` 等方法。
- **分发实现**：Android/iOS 分别实现。权限用 `permission_handler` 统一；后台唤醒 Android 依赖 WorkManager/Foreground Service，iOS 依赖 Background Fetch/PushKit。原生差异封装在 Plugin 内，暴露给业务层只有统一的 Future。

### 7. 包体积与渲染机制：流水线与包体积缩减？

- **渲染流水线**：Widget（配置）→ Element（实例树，生命周期管理）→ RenderObject（layout、paint、hit testing）。
- **包体积缩减**：
  1. `--split-per-abi`（Android）分离架构包
  2. 代码混淆压缩（`--obfuscate --split-debug-info`）
  3. 优化静态资源（压缩图片、SVG、移除无用字体）
  4. 移除未使用依赖，分析 app-size 报告

---

## 二、Android 原生技术

### 8. 现代架构与流式处理：Jetpack 结合协程处理 SSE？

- OkHttp 的 EventSource（SSE 插件）发起网络请求。
- Repository 层用 `callbackFlow` 将 EventSource 回调（`onOpen`、`onEvent`、`onClosed`）转化为 `Flow<String>`。
- ViewModel 中 `viewModelScope.launch` 收集该 Flow，聚合更新到 `MutableStateFlow`。
- UI 层（Compose 或 XML/DataBinding）观察 StateFlow 响应式刷新。

### 9. 系统服务与后台机制：Android 后台限制与保活？

- **限制**：Android 8.0 取消大部分隐式广播和后台 Service；Android 14 严格规范 Foreground Service 类型。
- **应对**：Agent 实时响应场景 → 申请 Foreground Service + 常驻通知栏；定时唤醒 → WorkManager；远端唤醒 → 系统级推送（FCM 或厂商推送）高优先级透传消息。

### 10. NDK 与本地推理：JNI 集成与内存管理？

- **集成**：编译 C++ 库（如 llama.cpp）生成 `.so`，通过 CMakeLists.txt 链接。编写 JNI 层桥接 Java 和 C++。
- **内存注意**：避免频繁复制大数组。用 `ByteBuffer.allocateDirect()` 堆外分配实现零拷贝。C++ 层 new 的内存必须提供 release 方法供 Java 端释放。

### 11. 性能调优实战：排查工具使用经验？

- **内存泄漏示例**：退出对话页内存未下降 → LeakCanary 捕获引用链 → hprof 文件放 Android Studio Profiler 分析 → 发现 EventBus/传感器 Listener 在 onDestroy 未解绑 → Activity 泄漏。
- **卡顿示例**：Perfetto 抓 trace → UI Thread 超 16ms 长块 → JSON 反序列化超长历史在主线程 → 切到 `Dispatchers.IO` 解决。

### 12. 屏幕适配：折叠屏适配机制？

- 折叠/展开触发屏幕尺寸变更 → 无配置会导致 Activity 重启。Manifest 配置 `android:configChanges="orientation|screenSize|screenLayout"`，在 `onConfigurationChanged` 接管。
- Jetpack WindowManager 监听 `WindowInfoTracker`，获取折叠状态（如 HALF_OPENED）和窗口尺寸，动态切换布局。

---

## 三、AI 概念、网络通信与数据处理

### 13. 长链接通信方案对比：WebSocket vs SSE vs gRPC？

| 方案 | 方向 | 适用场景 |
|------|------|---------|
| SSE | 单向（服务端→客户端） | 纯粹大模型打字机流式输出，实现简单 |
| WebSocket | 双向持久 | 实时语音对讲、客户端打断 AI |
| gRPC 流式 | 双向全双工 | Protobuf 小体积高性能，基建成本较高 |

- **弱网**：心跳保活 + 本地 Message Queue 保证发送顺序 + 断线重连携带 cursor/message_id 断点续传。

### 14. LLM 核心概念：Prompt、Token、Context 管理？

- **Token**：大模型处理文本的基本单位（一个汉字 ≈ 1-2 token），API 计费按 Token 算。
- **Context Window**：模型单次请求能接受的最大 Token 总和（8K、128K 等）。
- **上下文管理**：不能无限发历史。采用"滑动窗口"（最近 N 轮）或服务端将早期对话摘要提取后拼入 System Prompt，节省 Token 并避免溢出。

### 15. Function Calling 落地：闭环流程？

1. 用户输入请求
2. 客户端将请求 + 可用函数列表（Tools/Functions JSON Schema）发给 LLM
3. LLM 返回函数名 + 参数的 JSON 指令（如 `set_alarm`、`time: 08:00`）
4. 客户端解析 JSON，拦截并调用原生系统 API
5. 客户端将执行结果（如 `{"status": "success"}`）以 Tool 角色消息追加发给 LLM
6. LLM 根据结果生成最终自然语言回复

### 16. 语音交互：缓冲、VAD 与边录边识别？

- **VAD（静音检测）**：端侧或云端实时分析音频振幅，判断用户开始/停止说话，自动截断录音减少无效上传。
- **边录边识别**：AudioRecord 捕获 PCM 音频流切片（每 100ms 一个 chunk）→ WebSocket 流式发给 ASR 服务 → UI 展示中间结果（Partial Result）→ 拿到最终结果（Final Result）后发给大模型。

### 17. 端侧模型优化（加分项）：量化与 GPU 加速？

- **量化（Quantization）**：模型权重从 FP32 压缩到 INT8/INT4，极大降低端侧内存占用，牺牲极小精度换取推理速度。
- **加速**：端侧 CPU 推理太慢 → 利用 GPU/NPU。移动端用 Metal（iOS）或 Vulkan/OpenCL（Android）做矩阵运算加速。了解 MLC-LLM、llama.cpp 等底层硬件加速方案。

---

## 四、iOS 原生技术

### 18. iOS 并发与网络：URLSession 对接流式接口？

- Swift 5.5+ async/await 最简洁。
- `let (result, response) = try await URLSession.shared.bytes(from: request)` 获取字节流。
- `for try await line in result.lines` 迭代每一行。
- 更新 UI 必须切主线程：SwiftUI 中将数据写入 `@MainActor` 标记的 `@Published` 属性自动刷新。

### 19. 生态与上架排坑：AI 应用的审核与权限？

- **权限坑**：Info.plist 必须清晰说明为什么需要权限（如"用于与 AI 语音助手对话"而非"需要麦克风"），否则被拒。
- **审核坑**：App Store 对"不可预见的 AI 生成内容"敏感。提供详尽审核说明 + Demo 视频 + App 内内容举报/拉黑机制（UGC 审核标准）+ 服务协议（EULA）。
- **后台唤醒**：Apple 严格审查 Background Modes，无 VoIP/音频播放等强理由，单纯常驻网络连接极易被拒。

---

## 五、综合工程化与软素质

### 20. CI/CD 流水线：自动化构建与密钥管理？

- **工具流**：提交代码到主分支 → GitHub Actions/GitLab CI → 拉代码 → Flutter 单元测试。
- **Android 打包**：`flutter build apk --flavor xxx`。keystore 转 Base64 存 CI Secret 变量，构建时脚本解码还原。
- **iOS 打包**：Fastlane + match 集中管理 Provisioning Profiles 和证书。`fastlane gym` 编译 IPA，`fastlane pilot` 自动上传 App Store Connect（TestFlight）。Apple Developer 凭证存环境变量。

---

## 相关笔记

- [[AI 编码规范化落地实践]] — AI 编码团队规范化（面试高频）
- [[面试编程 AI]] — 如何在日常开发中使用 AI
- [[Agent 开发岗位 JD职责]] — AI Agent 岗位 JD 解读
- [[Flutter工程师面试题]] — Flutter 混合开发面试题
- [[Flutter 大厂面试题]] — 通用 Flutter 面试题
- [[Claude Code 大脑-躯体架构模型]] — AI 工程化核心概念
- [[Claude Code Harness 架构详解]] — Harness 原理与配置
