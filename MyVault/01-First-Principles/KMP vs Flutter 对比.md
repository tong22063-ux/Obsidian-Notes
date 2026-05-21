# KMP vs Flutter 对比

> 腾讯地图鸿蒙版用过 KMP + ArkUI，Flutter 是主力。面试被问「你怎么看 KMP 和 Flutter」时用。

---

## 一句话结论

**Flutter 是跨平台 UI 框架，KMP 是跨平台业务逻辑共享层。两者不是替代关系，可以组合使用。**

---

## 核心差异

| 维度 | Flutter | KMP |
|------|---------|-----|
| **定位** | 跨平台 UI 框架，自绘引擎 | 跨平台逻辑共享，UI 用原生 |
| **UI 层** | 自己画（Skia/Impeller） | 各平台原生（Android Compose / iOS SwiftUI / 鸿蒙 ArkUI） |
| **共享什么** | UI + 业务逻辑 + 路由 + 状态 全共享 | 只共享业务逻辑（网络/数据/domain） |
| **语言** | Dart | Kotlin |
| **平台** | iOS / Android / Web / Desktop / 鸿蒙（社区） | iOS / Android / Web / Desktop / 鸿蒙（Compose Multiplatform） |
| **性能** | 自绘引擎，接近原生 | 原生 UI 渲染，性能就是原生性能 |
| **学习成本** | 学一门 Dart + Flutter 框架 | 学 Kotlin + 各平台原生 UI（Compose / SwiftUI / ArkUI） |
| **成熟度** | Google 主力推，生态成熟 | JetBrains 推，2024 年 Stable，生态快速增长 |
| **适合场景** | 全新 App、跨平台 UI 一致性要求高 | 已有原生 App、只想共享逻辑、UI 要平台差异化 |
| **包体积** | 自带 Engine，基础包 ~5MB | 无额外引擎，就是原生包大小 |

---

## 架构对比

### Flutter 的共享范围

```
┌─────────────────────────────────────┐
│  Flutter UI Layer (Dart)            │  ← 跨平台共享
│  Widgets, Navigation, Theme         │
├─────────────────────────────────────┤
│  Flutter Business Logic (Dart)      │  ← 跨平台共享
│  Riverpod/BLoC, UseCases, Models    │
├─────────────────────────────────────┤
│  Flutter Data Layer (Dart)          │  ← 跨平台共享
│  Dio, Drift, Repository             │
├─────────────────────────────────────┤
│  Platform Channel                   │
├──────────────┬──────────────────────┤
│  Android     │  iOS                  │  ← 平台差异只在原生桥接层
│  Kotlin/Java │  Swift/ObjC           │
└──────────────┴──────────────────────┘
```

全栈 Dart 写到底，只有蓝牙/NFC/推送等原生能力才下桥接。

### KMP 的共享范围

```
┌──────────────┬──────────────┬──────┐
│  Android UI  │  iOS UI      │ 鸿蒙  │  ← 各自原生 UI（不共享）
│  Compose     │  SwiftUI     │ ArkUI │
├──────────────┴──────────────┴──────┤
│  KMP Shared Module (Kotlin)        │  ← 只共享这一层
│  Domain + Data + Network           │
│  UseCases, Repository, API Client  │
└────────────────────────────────────┘
```

UI 自己画，逻辑统一管。

---

## 学习路径对比

### 学 Flutter 要学什么

| 阶段 | 内容 | 时间 |
|------|------|------|
| Dart 语言 | 语法、异步（Future/Stream/Isolate）、空安全 | 1 周 |
| Widget 体系 | Stateful/Stateless、生命周期、布局系统 | 2 周 |
| 状态管理 | Provider → Riverpod/BLoC | 1-2 周 |
| 网络/存储 | Dio、Drift、SharedPreferences | 1 周 |
| 路由 | Navigator 2.0 → GoRouter | 3 天 |
| 原生桥接 | MethodChannel / Pigeon | 1 周 |
| 性能优化 | DevTools、RepaintBoundary、包体积 | 持续 |

**总学习曲线**：1-2 个月能上手干活，6 个月熟练。

**入门门槛低**：Dart 像 Java + JavaScript 的混合体，前端/移动端转过来很快。Flutter 的 Widget 嵌套直观（虽然深）。

**深入门槛高**：BuildContext 的生命周期、Element Tree 的 diff 机制、渲染流水线（Widget → Element → RenderObject）——出问题要定位到这三层哪一层。

### 学 KMP 要学什么

| 阶段 | 内容 | 时间 |
|------|------|------|
| Kotlin 语言 | 协程、Flow、expect/actual、类型系统 | 2-3 周 |
| KMP 项目结构 | shared module、source set（commonMain/androidMain/iosMain） | 1 周 |
| 网络/序列化 | Ktor、kotlinx.serialization | 1 周 |
| 本地存储 | SQLDelight | 1 周 |
| DI | Koin | 3 天 |
| Android UI | Jetpack Compose | 2-3 周 |
| iOS UI | SwiftUI（要学 Swift） | 2-3 周 |
| 鸿蒙 UI | ArkUI + ArkTS | 2-3 周 |

**总学习曲线**：3-6 个月能上手干活。

**入门门槛高**：Kotlin 本身的协程和 expect/actual 机制比 Dart 复杂。而且 KMP 只共享逻辑，UI 还是要学各平台原生的——等于要学 Kotlin + Swift + ArkTS 三门语言和三套 UI 框架。

---

## 真实体验（腾讯地图 KMP 项目）

在腾讯地图鸿蒙版用过 KMP + ArkUI：

- **KMP 好的地方**：地图引擎的核心算法（坐标转换、路线计算、瓦片索引）用 Kotlin 写一遍，Android 和鸿蒙两边共享，不用写两套。这层是真正的「一次编写，多处运行」。
- **KMP 麻烦的地方**：UI 还得自己写 ArkUI，KMP 不管你的界面长什么样。如果需求是 UI 也要跨平台，那 KMP 不管这事。

Flutter 的体验正好反过来——
- **好的地方**：UI 到逻辑全是 Dart，写一个 Widget 三端渲染出来，UI 一致性天然保证
- **麻烦的地方**：原生能力要靠 Platform Channel 桥接，每接一个新外设就多一层胶水代码

---

## 面试时怎么回答

**如果面试官问「KMP 和 Flutter 你怎么看」：**

> 它们是两个维度的东西。Flutter 是 UI 跨平台，KMP 是逻辑跨平台。选哪个看需求——
>
> 如果从零做一个 App，UI 一致性是第一需求，比如神农 U 宝这种内部员工工具，Flutter 是最优解——一套 Dart 代码从 UI 到业务逻辑到数据层全搞定，开发效率最高。
>
> 如果已有原生 App，只想把网络层和数据层抽出来共享，UI 还是各平台自己画（比如银行 App 要原生体验），那 KMP 更合适。
>
> 我自己两个都实战过——腾讯地图用 KMP 共享地图算法，海尔和英语宝用 Flutter 做跨平台 UI。神农这个岗位的核心需求是 UI + 业务逻辑 + 离线数据三个层面都要跨平台，Flutter 覆盖的面更宽。

---

## 相关笔记

- [[Flutter面试完全手册]] — Flutter 全栈
- [[Flutter项目常用框架]] — Flutter 生态框架详解
