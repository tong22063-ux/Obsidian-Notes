# JD 缺口应对话术

> 三个没有直接实战经验、但 JD 明确要求的点。策略：**诚实说边界 + 展示技术理解深度 + 用邻近经验做信用抵押**。

---

## 1. 应用商店支付 / 会员体系

**诚实边界**：没从零搭过 IAP 支付体系。

**但你能说的**：

> "在清铢项目里我做过前后端联调和支付流程的客户端对接，虽然没有从零搭建过完整的 IAP 订阅体系，但我对支付流程的关键节点非常清楚：
>
> **技术理解**：
> - Apple StoreKit 2 的 `Product.products(for:)` → `purchase()` → `Transaction.updates` 监听
> - Google Play Billing 6.x 的 `queryProductDetails` → `launchBillingFlow` → `PurchasesUpdatedListener`
> - 服务端验证（receipt → Apple verifyReceipt / Google Play Developer API）防止客户端篡改
> - 订阅类型：自动续期、非续期、促销优惠（Offer Codes / Promotional Offers）
> - 典型的坑：掉单（客户端扣款但服务端没发货）、沙盒测试环境续期周期加速、跨平台恢复购买
>
> **我的底气**：TRTC SDK 时期处理过金融级联调的复杂性——多端（Android/iOS/鸿蒙）统一接口、异常降级流程、日志链路追踪。支付也是一个多端联调场景，方法论是通用的。
>
> **落地路径**：第一周就能跑通 StoreKit 2 / Billing 6.x 的 Demo，第二周对接后端联调，第三周出灰度。"

**面试官信号解读**：
- 这个问题考的不是"你会不会调 API"，是"你对支付链路的风险意识"
- 金融背景恰好在这一点上有优势——掉单、安全、合规的敏感度

---

## 2. WebView 混合开发与通信优化

**诚实边界**：你的 WebView 经验来自 PlatformView 嵌入原生视图，不是大型 H5 容器项目。

**但你能说的**：

> "我通过 PlatformView 嵌入过原生 WebView，虽然不是在巨型 H5 混合 App 里做优化的专家，但我深入理解这层的通信机制和性能瓶颈：
>
> **通信方案**：
> - `evaluateJavascript` 是 Flutter → H5 的主通道，但返回值不可靠（跨平台差异），实际用 `JavaScriptChannel` 做 H5 → Flutter 的回调
> - 高频通信时 MethodChannel 的序列化开销是瓶颈——二进制消息优于 JSON 字符串
> - 可以用 `BasicMessageChannel` + 自定义 `MessageCodec` 做更高效的传输
>
> **性能理解**：
> - WebView 作为 PlatformView 有合成层开销——Android 上每一帧都需要把 WebView 的纹理合成到 Flutter 的 Layer Tree
> - `Hybrid Composition` vs `Virtual Display` 两种模式各有取舍（前者兼容性好但性能差，后者相反）
> - 白屏优化：WebView 预热池 + 预加载常见 URL + 骨架屏过渡
> - 内存：WebView 独立进程，单个 WebView 内存占用约 30-50MB，需要池化管理防止 OOM
>
> **我的底气**：播放器 Plugin 就是通过 PlatformView/Surface 做的原生视图嵌入，处理过 Surface 生命周期、TextureRegistry 同步问题。WebView 的合成层问题和我处理过的播放器 Surface 渲染是同一个技术层面。"

**面试官信号解读**：
- 这个问题考的更多是"你知道坑在哪"，不是做过几个 H5 项目
- 你的 PlatformView + 播放器经验已经覆盖了最核心的坑（合成开销、生命周期、内存）

---

## 3. 动态化方案（Fair / Code Push）

**诚实边界**：没有生产级动态化方案经验。

**但你能说的**：

> "坦白说我没有在生产环境用过 Fair 或 Code Push。但我对动态化方案的核心矛盾有自己的判断：
>
> **技术理解**：
> - Flutter 不支持热更新的本质原因——AOT 编译把 Dart 代码编译成了机器码，不像 JS 可以被解释执行。这是和 RN 的根本差异
> - 业界现有方案：
>   1. **Fair**（）：自定义 DSL 描述 Widget，运行时解析 DSL 渲染 → 不依赖 Dart 编译，但 Widget 覆盖度有限
>   2. **动态下发 AOT**（闲鱼 reFlutter）：修改 Flutter Engine 支持动态加载 AOT 产物 → 功能完整但维护成本巨大，Google 每次升级都要追
>   3. **WebView 兜底**：核心模块用 Flutter 写死，变化频繁的运营页用 H5 嵌入 → 最务实的选择
> - 所有这些方案都是**在规避 App Store 审核规则**，有被下架的政策风险
>
> **我的判断**：
> - 如果不是强运营 App（活动页每天换），动态化不是刚需
> - 真正的解法是：重要页面 Flutter 写死保体验，运营页面 H5 嵌入保灵活。极端情况才考虑 Fair 级别的动态化
>
> **如果团队要我推动**：第一周完成 Fair 的 Demo 跑通，评估 Widget 覆盖度和我们的 UI 是否匹配，给技术决策依据。"

**面试官信号解读**：
- 纯技术岗可能不深问这个，但如果面试官恰好是 Fair 相关项目的，提前准备这段话可以翻盘
- 关键是展示"不是不知道，是有自己的技术判断"

---

## 面试完整策略

被问到上述三个点时，用同一个骨架：

```
1. 诚实开场     "坦白说我没有在生产环境做过这个…"
2. 展示理解     立刻接技术细节 → 证明你不是不知道，只是没机会做
3. 信用抵押     用邻近经验证明你上手快（金融联调 → 支付 / PlatformView → WebView）
4. 落地时间线   给出具体的学习→Demo→灰度的时间预估
```

**模拟面试组合**：

| 面试官问 | 诚实度 | 转法 |
|----------|--------|------|
| "你做过 IAP 支付吗？" | 没从零做过 | 金融联调 + 理解完整链路 → 三周出灰度 |
| "WebView 混合开发经验？" | 不是 H5 容器专家 | PlatformView 嵌入播放器 + 合成层理解 |
| "用过 Fair 吗？" | 没用过 | 技术判断 + 能快速评估可行不可行 |
| "做过埋点监控体系吗？" | Crashlytics + 部分 custom events | 理解完整链路（采集→传输→分析→告警），能快速搭建 |

---

## 相关笔记

- [[自我介绍]] — 更新版，已对齐 JD
- [[Flutter-面试中最常见的问题？]] — 全题库，包含 Impeller、异常监控、性能优化
- [[Flutter 面试完全手册]] — 12 章覆盖全部基础考点
- [[Flutter 面试题 0604]] — 资深跨端 JD 精准备考
