# Flutter 面试全题库

> 基础概念 → 源码原理 → 难题故事 → 追问防御 → 考前速记。

## 问题目录

# - [[#一、Dart 基础]]
  - [[#1. 解释 Dart 的异步模型，Future 和 Stream 有什么区别？]]
  - [[#2. final 和 const 有什么区别？]]
- [[#二、Flutter 核心原理]]
  - [[#3. 解释 Flutter 的三棵树（Widget、Element、RenderObject）]]
  - [[#4. 什么是 Flutter 的约束系统？紧约束和松约束有什么区别？]]
  - [[#5. setState 的工作原理是什么？]]
  - [[#6. Flutter 中 Key 的作用是什么？有哪些类型？]]
  - [[#7. StatefulWidget 的完整生命周期是什么？]]
  - [[#8. InheritedWidget 的原理是什么？]]
  - [[#9. RepaintBoundary 和 RelayoutBoundary 有什么区别？]]
  - [[#10. Impeller 渲染引擎是什么？和 Skia 相比有什么优势？]]
  - [[#11. 什么是状态提升？什么时候需要使用？]]
  - [[#12. Flutter 中如何捕获全局异常？如何做线上错误监控？]]
  - [[#13. 手势冲突如何解决？]]
# - [[#三、状态管理]]
  - [[#14. 你用过哪些 Flutter 状态管理方案？适用场景？]]
- [[#四、路由与导航]]
  - [[#15. Navigator 1.0 和 Router 2.0 有什么区别？]]
  - [[#16. FlutterBoost 干什么的？]]
# - [[#五、平台通信]]
  - [[#17. Flutter 和原生如何通信？三种 Channel 的区别？]]
- [[#六、性能与内存]]
  - [[#18. Flutter 中常见的卡顿原因有哪些？如何优化？]]
  - [[#19. Flutter 中常见的内存泄漏场景？如何排查？]]
  - [[#20. 如何优化长列表性能？]]
# - [[#七、工程化]]
  - [[#21. 如何优化包体积？]]
  - [[#22. 你在 Flutter 项目中是如何做工程化建设的？]]
  - [[#23. Flutter 的三种编译模式有什么区别？]]
# - [[#八、难题故事（STAR）]]
  - [[#方向 A：金融 TRTC SDK — 三端 + 外设 + 金融场景（业务/稳定性）]]
  - [[#方向 B：Flutter 三端适配 + 插件化（Flutter 岗）]]
  - [[#方向 C：性能 / 地图 / 折叠屏（性能与工程化）]]
  - [[#方向 D：Flutter Platform Channel 内存泄漏——Crash 归零（🔑 资深跨端 JD 首选）]]
- [[#九、其他高频软题]]
  - [[#最有成就感的项目？]]
  - [[#犯过的错误 / 线上事故？]]
  - [[#和产品/后端分歧？]]
  - [[#为什么离开 / 为什么应聘？]]
  - [[#Android 8 年，为什么 Flutter？]]
  - [[#金融 App 和普通 App 区别？]]
  - [[#性能优化做过哪些？]]
- [[#十、AI 编程与 Harness]]
  - [[#你怎么用 AI 编程？]]
  - [[#Harness 是什么？]]
- [[#十一、面试追问防御]]
- [[#十二、考前速记附录]]

---

## 一、Dart 基础

### 1. 解释 Dart 的异步模型，Future 和 Stream 有什么区别？

**标准回答**：

Dart 是**单线程模型**，所有代码都运行在同一个 Isolate 中，通过事件循环处理异步任务：
- 事件循环有两个队列：微任务队列（优先级高）和事件队列（优先级低）
- 异步任务会被放入队列，等待主线程空闲时执行

Future 和 Stream 的区别：
- **Future**：代表**一次**异步操作的结果，只能返回一个值或一个错误
- **Stream**：代表**一系列**异步事件，可以返回多个值

**加分点**：
- async/await 是 Future 的语法糖
- Stream 适合持续数据流：网络请求、用户输入、定时器
- Isolate 是 Dart 的"线程"，不共享内存，通过消息通信

**📌 速记**：Future 一次结果；Stream 多次结果。

---

### 2. final 和 const 有什么区别？

- **final**：运行时赋值一次，值在内存中只有一份引用但不是编译期确定。适合"初始化后不可变"的变量
- **const**：编译期常量，整个内存中只有一份（canonicalized），任何地方引用都是同一个对象

**加分点**：能用 const 的地方一律 const——Flutter 中 const 构造函数让 Widget 在 rebuild 时被复用而不是重建。

---

## 二、Flutter 核心原理

### 3. 解释 Flutter 的三棵树（Widget、Element、RenderObject）

**标准回答**：

- **Widget 树**：不可变的配置描述，只存样式和参数，创建销毁成本极低
- **Element 树**：Widget 的实例，连接 Widget 和 RenderObject，管理组件生命周期和状态
- **RenderObject 树**：真正负责布局、绘制、事件处理的渲染对象，开销最大

**加分点**：
- 一个 Widget 可对应多个 Element（复用）
- 大部分 Widget 不生成 RenderObject（只有 RenderObjectWidget 才会）
- setState 只更新对应 Element 及其子树

**🔬 源码级深挖——Element 复用规则**：

调用链：`setState` → `State.setState` 执行回调 → `Element.markNeedsBuild` → dirty 列表 → 下一帧 `BuildOwner.buildScope` 统一 rebuild。

Element 复用判断在 `Element.updateChild`：同层级、同 `runtimeType`、同 `key` 才复用；不满足则旧 Element 销毁，创建新节点。这就是为什么列表增删时必须加 Key——否则 Flutter 只能靠类型和位置判断，容易状态错乱。

---

### 4. 什么是 Flutter 的约束系统？紧约束和松约束有什么区别？

**标准回答**：

Flutter 布局遵循 "父传约束，子算尺寸，父定位置" 的核心规则。

- **紧约束**：min=max，子组件只能按固定大小显示
- **松约束**：min=0，子组件自己决定大小，不超过 max 即可

**加分点**：
- Row/Column 主轴松约束、交叉轴紧约束
- Center 把父组件的紧约束变松约束传给子组件
- 很多布局异常都是约束传递理解错误导致的

---

### 5. setState 的工作原理是什么？

**标准回答**：

setState 本质是**标记当前 Element 为 "脏"**，触发下一帧重建：
1. 调用后向上遍历找到根 Element，触发脏标记
2. 等待下一帧 VSync 信号，Flutter 重建所有脏 Element 及其子树
3. 新 Widget 与旧 Element diff 对比，只更新变化部分到 RenderObject

**加分点**：
- setState 不是立即执行，是异步批量更新
- 频繁调用不会触发多次重建，合并成一次
- 只有 StatefulWidget 才有 setState

---

### 6. Flutter 中 Key 的作用是什么？有哪些类型？

**标准回答**：

Key 的核心作用是在 Widget 树 diff 时**唯一标识同一组件**，避免状态错乱和不必要重建。

- **ValueKey**：用值标识，适合列表项内容固定（如商品 ID）
- **ObjectKey**：用对象标识，适合复杂对象
- **UniqueKey**：每次生成唯一值，强制重建
- **GlobalKey**：全局唯一，可跨组件访问 Element 和 State

**加分点**：
- GlobalKey 持有 State 引用，使用不当致内存泄漏
- 列表增删改必须加 Key，否则状态错乱

---

### 7. StatefulWidget 的完整生命周期是什么？

四个阶段：
1. **初始化**：createState → initState → didChangeDependencies
2. **构建**：build
3. **更新**：didUpdateWidget → build
4. **销毁**：deactivate → dispose

| 方法 | 时机 |
|------|------|
| initState | 只调一次，初始化数据、订阅事件 |
| didChangeDependencies | 依赖的 InheritedWidget 变化时 |
| didUpdateWidget | 父组件重建时 |
| dispose | 组件销毁，释放资源（Controller/Subscription/Timer） |

---

### 8. InheritedWidget 的原理是什么？

利用 Element 树的层级结构传递数据：
1. 数据保存在对应 Element 中
2. 子组件通过 `dependOnInheritedWidgetOfExactType` 获取
3. 数据变化时调 `updateShouldNotify`——返回 true 则所有依赖的子组件 rebuild

**加分点**：Provider、Riverpod 都是基于 InheritedWidget 封装的。只能向下传递，不能向上。

---

### 9. RepaintBoundary 和 RelayoutBoundary 有什么区别？

- **RepaintBoundary（重绘边界）**：隔离重绘，内部变化不影响外部。将子树绘制成独立 Layer，子树不变时复用缓存
- **RelayoutBoundary（布局边界）**：隔离布局，内部大小变化不触发外部重排

**触发条件**：重绘 → setState/动画/交互；重新布局 → 组件大小或约束变化。

**🔬 源码要点**：只有 RenderObject 才能成为边界。过度使用 RepaintBoundary 会增加 Layer 合成（compositing）开销，反而降低性能。适用场景：频繁刷新的动画区域、列表 item。

---

### 10. Impeller 渲染引擎是什么？和 Skia 相比有什么优势？

| | Impeller | Skia |
|------|----------|------|
| 着色器 | 编译期预编译，无运行时卡顿 | 运行时编译，首次渲染有卡顿 |
| 性能 | 帧率更稳定 | 动画/滚动偶尔掉帧 |
| 包体积 | 更小（不需携带 Skia 库） | 更大 |
| 默认平台 | iOS 3.10+ / Android 3.16+ | 旧版本及兼容模式 |

**加分点**：不支持旧 OpenGL 设备时自动回退 Skia。

---

### 11. 什么是状态提升？什么时候需要使用？

将状态放在使用它的**最高层级**组件中，通过回调向下传递。

**时机**：多个子组件共享同一状态、子组件需修改父状态、兄弟组件需要通信。

**加分点**：传递链过长时应用状态管理库代替；局部状态不要提升。

---

### 12. Flutter 中如何捕获全局异常？如何做线上错误监控？

- **同步异常**：try-catch
- **异步异常**：Future.catchError 或 async/await + try-catch
- **Flutter 框架异常**：`FlutterError.onError`
- **未捕获异步异常**：`runZonedGuarded` 包裹 runApp

**线上监控**：集成 Firebase Crashlytics / Sentry / Bugly，收集堆栈 + 设备信息 + 用户操作路径。

---

### 13. 手势冲突如何解决？

Flutter 通过 **Gesture Arena（手势竞技场）** 竞争：
- 多个 recognizer 同时响应时进入 Arena
- 第一个胜出的获得手势所有权，其余被取消
- 可定制 recognizer 或调整命中策略

嵌套滚动场景配合 `NotificationListener` 调整行为。常见应用：ListView 内嵌水平滑动、PageView 内放地图。

---

## 三、状态管理

### 14. 你用过哪些 Flutter 状态管理方案？适用场景？

| 方案 | 特点 | 场景 |
|------|------|------|
| Provider/Riverpod | 轻量、基于 InheritedWidget | 中小项目 |
| Bloc/Cubit | 事件驱动 UDF，状态可追踪、可测试性好 | 复杂业务逻辑 |
| GetX | 功能全面（状态+路由+DI），但黑盒 | 快速开发、个人项目 |
| Redux | 单向数据流，状态集中管理 | 大型团队 |

**📌 速记**：Bloc 事件驱动 UDF，适合复杂流程；Riverpod 响应式 + DI、无 Context。详见 [[Bloc与Riverpod详细对比]]。

---

## 四、路由与导航

### 15. Navigator 1.0 和 Router 2.0 有什么区别？

| | Navigator 1.0 | Router 2.0 |
|------|--------------|------------|
| 范式 | 命令式 push/pop | 声明式，状态驱动 |
| 深链接 | ❌ | ✅ |
| Web URL 同步 | ❌ | ✅ |
| 嵌套路由/守卫 | ❌ | ✅ |
| 适用 | 简单 App、< 20 页 | 中大型、Flutter Web、复杂导航 |

**加分点**：现在中大型项目一律 go_router（官方推荐）。配置、redirect 守卫、StatefulShellRoute → 见 [[GoRouter详解]]。

**📌 速记**：1.0 命令式简单；2.0 声明式适合深链接。go 替换栈；push 压栈；redirect 做登录守卫。

### 16. FlutterBoost 干什么的？

混合栈导航——原生页面和 Flutter 页面放同一个导航栈统一管理，共享一个 Flutter Engine。适合 Native App 渐进式迁移 Flutter（支付宝、闲鱼模式）。纯 Flutter 项目直接用 go_router。

详见 [[07-路由-导航-工程化#3. FlutterBoost 解决了什么问题？]]

---

## 五、平台通信

### 17. Flutter 和原生如何通信？三种 Channel 的区别？

| Channel | 通信方式 | 场景 |
|---------|----------|------|
| MethodChannel | 单次请求-响应 | 调原生相机、支付 SDK |
| BasicMessageChannel | 双向持续消息 | 聊天消息转发、播放器进度同步 |
| EventChannel | 单向事件流 | 蓝牙状态、网络监听、传感器 |

**加分点**：三种 Channel 底层都是同一个二进制消息通道，只是上层封装不同。用 **Pigeon** 自动生成接口代码，避免手动编写类型错误。

详见 [[08-平台通信与插件开发]]。

---

## 六、性能与内存

### 18. Flutter 中常见的卡顿原因有哪些？如何优化？

**常见原因**：
1. build 方法过重，频繁重建
2. 列表没有懒加载，一次性渲染过多子项
3. 大图解码阻塞主线程
4. 主线程执行 CPU 密集型任务
5. 无节制重绘，没有隔离重绘区域

**优化手段**：
1. const 构造函数 + 拆分组件 → 减少 rebuild
2. RepaintBoundary → 隔离频繁刷新区域
3. ListView.builder → 懒加载 + itemExtent
4. 密集计算 → Isolate
5. 图片压缩 + 缓存 + 后台线程解码

**📌 速记**：先复现，再用 DevTools Timeline 找主线程长任务和重绘热点。

---

### 19. Flutter 中常见的内存泄漏场景？如何排查？

**常见场景**：
1. Controller/StreamSubscription 没在 dispose 中释放
2. 闭包长期持有 BuildContext
3. 全局变量持有大对象
4. 图片缓存没有大小限制
5. Timer 没有取消

**排查流程**：
1. DevTools Memory → 录制内存趋势 → 抓取 snapshot
2. 对比页面进出前后的 instance 数量
3. 搜索未释放的 Controller/Subscription/Timer
4. 配置图片缓存上限：`PaintingBinding.instance.imageCache.maximumSize`

**📌 速记**：页面销毁必须释放所有 Controller、订阅、定时器；异步中用 `mounted` 判断。

---

### 20. 如何优化长列表性能？

1. ListView.builder / GridView.builder 懒加载，只渲染可见区域
2. 列表项加唯一 key，避免不必要重建
3. 拆分列表项组件，静态内容用 const
4. 避免 build 中执行耗时操作
5. RepaintBoundary 隔离每个列表项重绘
6. 使用 itemExtent 固定高度，跳过布局计算

**📌 速记**：builder 懒加载、itemExtent、缓存复用、避免子项重建。

---

## 七、工程化

### 21. 如何优化包体积？

1. **依赖**：锁定版本，移除未使用依赖，大 SDK 按需引入
2. **资源**：图片转 WebP（比 PNG 小 30-50%），字体子集化，非核心资源懒加载
3. **代码**：混淆压缩，R8/ProGuard，移除调试信息
4. **监控**：CI 集成包体统计 + 阈值告警，用 `flutter build --analyze-size` 分析占比

---

### 22. 你在 Flutter 项目中是如何做工程化建设的？

1. **模块化**：按业务域拆 Package（Melos monorepo），模块间通过路由 + 事件总线通信
2. **代码规范**：dart analyze + linter，集成 CI
3. **自动化测试**：单元 + Widget + 集成测试
4. **CI/CD**：format → analyze → test → build 全自动化，设质量门禁
5. **性能监控**：线上监控启动耗时、帧率、内存、卡顿率

---

### 23. Flutter 的三种编译模式有什么区别？

| 模式 | 编译 | 优化 | 调试信息 | 场景 |
|------|------|------|----------|------|
| Debug | JIT | 无 | 完整 | 开发调试（热重载） |
| Release | AOT | 最高 | 无 | 线上发布 |
| Profile | AOT | 中等 | 性能分析 | 性能测试 |

**加分点**：所有性能测试必须在 Profile 或 Release 模式；Debug 模式断言和检查多，性能差。

---

## 八、难题故事（STAR）

### 方向 A：金融 TRTC SDK — 三端 + 外设 + 金融场景（业务/稳定性）

> 印象最深是在飞虎做银行远程音视频 SDK，要在 Android / iOS / 鸿蒙上统一能力，对接摄像头、读卡器等外设，行方对稳定性、权限、合规要求很高。
>
> 难点：同一套业务在鸿蒙上生命周期、权限模型和 Android 不一致，外设调用失败直接导致柜面业务办不了。
>
> 做的：
> 1. 把 RTC/IM 能力统一封装，平台差���下沉到适配层
> 2. 鸿蒙单独做权限、前后台、音视频打断的兼容与回归
> 3. 和外设厂商、行方联调，沉淀标准化接入文档
>
> 结果：SDK 在多个金融项目（辅柜、自柜、数字人、远程坐席）落地，行方和公司反馈都比较认可。

适合：强调金融、稳定、跨端。

---

### 方向 B：Flutter 三端适配 + 插件化（Flutter 岗）

> 在做法本/英语宝这类 Flutter + 鸿蒙壳工程时，最难是一套 Dart 代码在三端行为不一致，尤其是音频并发、存储路径、权限、生命周期。
>
> 难点：Flutter 官方插件在鸿蒙上不全，业务上录音、播放、评测同时存在，容易出现抢音频焦点、Channel 超时。
>
> 做的：
> 1. 用 Melos 拆多包，自研/改造音频、存储、UI 等鸿蒙专用插件
> 2. 统一 Platform Channel 协议，在 Dart 层做能力探测与降级
> 3. 用 Riverpod 理清复杂状态，避免页面重建导致播放器泄漏
>
> 结果：核心模块在三端跑通，音频崩溃和兼容问题明显下降。

适合：JD 写 Flutter、跨平台、插件。

---

### 方向 C：性能 / 地图 / 折叠屏（性能与工程化）

> 做腾讯地图鸿蒙适配时，要在渲染、定位、导航多模块下保证流畅，设备还有折叠屏、多窗口。
>
> 难点：地图渲染和手势冲突，折叠后窗口尺寸变化导致布局错乱、定位抖动。
>
> 做的：延迟加载、视口裁剪、多端尺寸适配；折叠态变化时重建布局策略。
>
> 结果：流畅度和定位稳定性有提升，模块复用更好维护。

适合：被追问"启动、渲染、内存、网络"时用。

---

### 方向 D：Flutter Platform Channel 内存泄漏——Crash 归零（🔑 资深跨端 JD 首选）

> **匹配 JD**：资深跨端/移动端工程师（Flutter/原生方向）——移动端架构主导者，原生深度 + Crash/内存攻坚。

**S — Situation**

> 在 Flutter 项目里集成了原生音视频 SDK，用 PlatformView 嵌入原生的摄像头预览和播放器。上线后 Crashlytics 报 `Signal 11 (SIGSEGV)`，堆栈全在 `libflutter.so` 和 `libc.so`，没有任何 Java/Dart 层符号。Crash 率 0.3%，全部集中在视频通话用户——恰好是金融远程坐席核心功能。

**T — Task**

> 两件事：根因定位——Crash 无任何业务代码堆栈，全崩在 Native 层；必须根治，金融客户的视频通话不能有任何不稳定性。

**A — Action**

> 第一步缩小范围：所有 Crash 都在页面退出后 3-5 秒，且只在 Android 9/10 中低端设备出现。
>
> 第二步 Native 层定位：给 `FlutterTextureRegistry.unregisterTexture` 和 `SurfaceTexture.release` 加日志埋点。对比 Crash 时间戳发现——Flutter Engine 页面销毁时先释放了 Dart 侧 Texture 引用，但原生 SurfaceTexture 还没 release 完，Rasterizer 线程又尝试访问已标记回收的内存地址。典型的**跨语言对象生命周期不同步**。
>
> 第三步根治：
> 1. 同步销毁——原生 Plugin 先 release SurfaceTexture，回调后再通知 Flutter unregisterTexture，确保释放顺序 原生 → Flutter
> 2. 兜底保护——FlutterRenderer 回调加 isReleased 标记位
> 3. 预防机制——所有 PlatformView Plugin 加生命周期单测，模拟页面快速进出 50 次

**R — Result**

> Crash 从 0.3% 归零，后续三个版本没有复现。顺便发现一个内存泄漏——摄像头页面原生 Surface 有 20% 概率没回收。修完后视频通话内存峰值降 15%，低端机 5 分钟以上通话成功率从 82% 提升到 97%。把排查过程写成内部文档，后续所有 PlatformView Plugin 都按这个模式做生命周期防护。

**追问防御**

| 追问                       | 回答                                               |
| ------------------------ | ------------------------------------------------ |
| "怎么确认不是 SDK 自己的 bug？"    | SDK 放纯原生 Demo 反复进退出不崩，放回 Flutter 就崩。确定是桥接层问题。    |
| "为什么低端机崩高端机不崩？"          | 高端机 GC 快、内存大，Texture 延迟释放也能在下次访问前回收完。低端机 GC 不及时。 |
| "为什么不直接用 Flutter 的视频插件？" | 银行视频坐席有合规要求——必须用指定国密加密通道，市面插件不支持。                |

**验证点对照**

| 面试官验证 | 覆盖 |
|-----------|------|
| 原生深度 | SIGSEGV 分析、SurfaceTexture 生命周期、JNI 内存模型 |
| Flutter 理解 | PlatformView 渲染管线、TextureRegistry、Rasterizer 线程 |
| 工程化 | 修一个 bug → 预防一类 bug（单测 + 文档 + 规范） |
| 业务敏感度 | 金融核心功能，稳定性优先级最高 |
| 量化结果 | Crash 归零、内存降 15%、成功率 82%→97% |

---

## 九、其他高频软题

### 最有成就感的项目？

**四个候选**：
- 飞虎金融 SDK：从 0 到多行落地 + 文档化
- 清铢 App 已上线：独立负责 Flutter 架构与核心模块
- e 英语宝：Melos + Riverpod + 音频体系从 0 搭起
- 腾讯地图鸿蒙：原生适配 + 性能优化

选一个 STAR，配合具体数字。

### 犯过的错误 / 线上事故？

原则：真实、小、已解决、有反思。不甩锅。

> 某次发版前鸿蒙某系统版本未覆盖测试，登录插件在特定机型闪退。
> 事后：建立机型 + 系统版本矩阵、核心链路自动化、发版 checklist。
> 结果：同类问题未再发生。

### 和产品/后端分歧？

> 产品要一期上三端完全一致动画，工期不够。我列出鸿蒙实现成本 + 风险，给分期方案：一期核心流程，二期动效。用 demo / 工时评估对齐，按期上线核心功能。

体现：沟通 + 技术评估 + 折中方案。

### 为什么离开 / 为什么应聘？

> 前一段在音视频 SDK / 跨端方向积累较多，希望到 Flutter + 金融业务更核心的产品线，做架构和核心模块。

### Android 8 年，为什么 Flutter？

> 不是放弃原生，是原生打底 + Flutter 提效。清铢、e 英语宝、壳工程模块已验证；复杂能力仍用 Platform Channel / 原生模块。金融场景关键链路原生兜底 + 业务 Flutter 统一。

### 金融 App 和普通 App 区别？

| 维度 | 要点 |
|------|------|
| 稳定 | 崩溃、卡顿直接影响交易与信任 |
| 安全 | 敏感数据、HTTPS、证书、防篡改、权限最小化 |
| 合规 | 日志脱敏、录屏限制、审计 |
| 体验 | 弱网、中断恢复、流程可追溯 |
| 协作 | 与风控、账户、交易后端联调周期长 |

### 性能优化做过哪些？

- 启动：壳工程延迟初始化、按需加载 Flutter Engine
- 渲染：列表复用、减少 rebuild（Riverpod select）
- 内存：音频播放器 dispose、图片缓存策略
- 网络：Dio 拦截器、重试、超时、接口合并
- 包体：拆插件、按需集成
- 弱网：排队、本地缓存、友好提示

---

## 十、AI 编程与 Harness

### 你怎么用 AI 编程？

> 用 Claude Code / Agent 做需求拆解、样板代码、单测、文档；核心架构、安全、金融逻辑自己 review。熟悉 MCP、Skill 编排，提升重复劳动效率，不替代 Code Review。

简短即可，避免像「全靠 AI 写代码」。

### Harness 是什么？

> 围绕 Claude Code 搭的 Agent 工程化"鞍具"：大模型 = 大脑，Claude Code = 躯体，Harness = 肌肉记忆。核心是把规范、权限、拦截、记忆写进工程目录，纳入 Git，团队 clone 即生效。

四件套：CLAUDE.md（项目规范）→ settings.json（权限白名单）→ Hooks（硬拦截 force push/.env）→ Memory（跨会话偏好）。

详见 [[如何给项目加上 Harness]]。

---

## 十一、面试追问防御

讲完难题后常见追问：

| 维度 | 准备要点 |
|------|---------|
| 根因怎么定位？ | 日志、复现路径、Systrace、Flutter DevTools |
| 有没有备选方案？ | 至少准备 2 个方案对比 |
| 重做会怎么设计？ | 反思当前方案的局限 |
| 量化数据 | 崩溃率/耗时/接入时间，至少各准备 2 个数字 |
| 团队几人？ | 提前记清角色和分工 |

**回答模板**（跨端技术选型类）：

> 1. 先定场景 — "这要看业务形态——如果是重交互 App 我会选 Flutter..."
> 2. 再讲原理 — 简短说出核心区别（渲染机制/生态/性能）
> 3. 落回实践 — "在 XX 项目中我们选 Flutter 是因为..."
> 4. 承认局限 — "当然 Flutter 也有短板，我们在 X 场景用 Y 补充..."
> 5. 量化收尾 — "通过这些选型和优化，我们实现了..."

---

## 十二、考前速记附录

> 面试前 10 分钟快速过一遍。每题 1-2 行。

**Dart 与异步**
- Future vs Stream：一次结果 vs 多次事件流
- final vs const：final 运行时赋值一次；const 编译期常量 canonicalized
- Isolate：Dart 的"线程"，不共享内存，消息通信

**Flutter 原理**
- setState：标记 dirty，下一帧统一 rebuild，不立刻刷新
- Widget 不可变：不可变配置便于 diff 对比和复用
- 三棵树：Widget（配置）→ Element（实例/生命周期）→ RenderObject（布局/绘制）
- Element 复用：同层级 + 同 runtimeType + 同 key
- Key：ValueKey/ObjectKey/UniqueKey/GlobalKey；列表增删必须加
- 约束系统：父传约束，子算尺寸，父定位置
- RepaintBoundary：隔离重绘，独立 Layer 缓存，过度使用增合成开销
- Impeller：预编译着色器，iOS 3.10+ / Android 3.16+ 默认

**状态管理**
- Bloc vs Riverpod：Bloc 事件驱动 UDF；Riverpod 响应式 + DI、无 Context
- GetX：功能全但黑盒，小项目可快速开发
- 状态提升：放使用它的最高层级，链太长用状态管理库

**路由**
- Navigator 1.0：命令式 push/pop；2.0：声明式 + 深链接
- go_router：go 替换栈，push 压栈，redirect 做守卫
- FlutterBoost：混合栈导航，Native + Flutter 统一管理

**平台通信**
- MethodChannel：请求-响应；EventChannel：持续事件流；BasicMessageChannel：双向消息
- 底层同一二进制通道，Pigeon 自动生成接口

**性能与内存**
- 长列表：builder 懒加载 + itemExtent + 缓存复用
- 卡顿定位：DevTools Timeline → 主线程长任务 + 重绘热点
- 内存泄漏：dispose 释放 Controller/Subscription/Timer；异步中 mounted 判断
- 包体积：图片 WebP、字体子集化、混淆压缩、CI 阈值告警

**工程化**
- 三种编译模式：Debug JIT 热重载 / Release AOT 发布 / Profile AOT 性能测试
- Clean Architecture：presentation → domain → data → core
- Melos monorepo：统一 lint/test/发版

---

## 相关笔记

- [[Flutter 面试题 0604]] — 资深跨端 JD 精准备考（技术选型、端侧 AI、Lynx/TMA）
- [[Bloc与Riverpod详细对比]] — 状态管理深挖
- [[GoRouter详解]] — 路由配置、守卫、嵌套 Tab
- [[高频面试问题]] — AI 工作流、SKILL 面试题
- [[自我介绍]] — 1 分钟 + 3 分钟版本
- [[项目难题-Bug故事-口语版]] — 更多 STAR 故事
