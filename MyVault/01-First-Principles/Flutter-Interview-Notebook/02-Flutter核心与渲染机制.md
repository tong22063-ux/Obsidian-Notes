# 02 Flutter 核心与渲染机制

# 问题目录

- [[#整体架构]]
- [[#三棵树模型]]
- [[#刷新流程]]
- [[#渲染管线]]
- [[#Rebuild / Relayout / Repaint 区别]]
- [[#帧调度]]
- [[#手势系统]]
- [[#关键优化点]]
- [[#高频面试题]]
  - [[#1. setState 为什么不会立即刷新]]
  - [[#2. Widget 设计成不可变原因]]
  - [[#3. Element 核心作用]]
  - [[#4. RepaintBoundary 性能优化原理]]

---

## 整体架构
1. **Framework 层（Dart 编写）**
    上层业务核心，包含 Widget 体系、页面渲染逻辑、手势交互、动画、路由等，开发者主要开发层。
    
2. **Engine 层（C++ 编写）**
    Flutter 内核引擎，内置 Skia 图形渲染引擎、Dart 虚拟机、文本排版、GPU 绘制渲染，负责底层画面绘制与代码执行。
    
3. **Embedder 嵌入层**
    平台适配层，对接安卓、iOS、Windows、macOS 等原生系统，完成窗口创建、事件传递、原生交互桥接。
	
**核心流程**
	Dart 层构建组件 → 下发指令到 Engine → Skia 直接绘制画面 → Embedder 适配各平台展示

## 三棵树模型
## 1. Widget Tree 组件树

- **本质**：**不可变的配置描述**，只用来声明页面结构、样式、属性
- **特性**：`immutable` 不可修改，状态一变直接新建新 Widget，非常轻量
- **职责**：只负责 “我要长成什么样”，**不参与任何绘制与布局**
- **特点**：重建开销极小，纯数据配置，没有实际渲染能力

## 2. Element Tree 元素树
- **本质**：Widget 实例化后的**中间协调层**，三棵树的核心桥梁
- **特性**：常驻内存、可变，拥有生命周期，是真正存活的节点
- **核心作用**
    1. 建立 Widget 和 RenderObject 的绑定关系
    2. 新旧 Widget 做**Diff 比对**，判断组件该更新、复用还是销毁
    3. 管理组件生命周期、状态监听、上下文传递
    
- **地位**：Flutter 页面更新逻辑全靠它调度

## 3. RenderObject Tree 渲染树
- **本质**：页面**真正参与布局、绘制的重量级实体**
- **特性**：占用内存高，负责底层视觉输出
- **核心两大工作**
    1. **布局阶段**：接收约束、测量宽高、确定位置
    2. **绘制阶段**：调用 Skia 引擎，完成画布渲染、图层合成
    
- **职责**：响应手势、执行绘制、实现真实界面展示

---
**三者执行流程**
1. 开发者编写 Widget 组合，形成**配置树**
2. Framework 根据 Widget 生成 Element，搭建**中间管理树**
3. Element 同步创建绑定 RenderObject，生成**最终渲染树**
4. 渲染树完成布局 + 绘制，交由引擎展示到屏幕

**页面更新流程**
状态改变 → 生成新 Widget → Element 对比新旧组件 → 复用 / 更新节点 → 驱动 RenderObject 刷新重绘


## 刷新流程

- `setState` 标记 Element dirty
- 下一帧由 `BuildOwner` 执行 rebuild
- 若布局信息变化会触发 layout
- 最后 paint 到 Layer Tree 并交给 GPU

## 渲染管线

- build：构建 Widget/Element
- layout：约束传递与尺寸计算
- paint：绘制命令记录
- compositing：合成图层
- raster：光栅化输出屏幕

## Rebuild / Relayout / Repaint 区别

- Rebuild：重新执行 build，生成新 Widget
- Relayout：重新计算尺寸位置
- Repaint：重新绘制像素
- 优化目标是减少不必要的 relayout/repaint

## 帧调度

- `SchedulerBinding` 管理帧回调
- 每帧预算 16.67ms（60fps）
- `addPostFrameCallback` 适合拿到布局后信息

## 手势系统

- PointerEvent -> HitTest -> GestureRecognizer
- Gesture Arena 用于手势冲突仲裁
- 常见冲突：ListView 嵌套 PageView

## 关键优化点

- 避免在 build 中做重计算
- 使用 `const` Widget 减少重建
- 使用 `RepaintBoundary` 隔离重绘区域
- 长列表优先 `ListView.builder`

## 高频面试题

## 1. setState 为什么不会立即刷新

1. `setState` **仅标记组件为脏组件**，不会马上执行重建绘制
2. Flutter 采用**帧调度机制**，收集一帧内所有更新任务，**批量统一刷新**
3. 目的合并多次频繁更新，避免重复布局绘制，大幅降低性能消耗
4. 等待当前渲染流程走完，在下一帧空闲时统一触发 `build`、布局、绘制

## 2. Widget 设计成不可变原因

1. **便于 Diff 比对**：不可变属性对比更快，高效判断组件是否需要更新
2. **创建成本极低**：纯配置类轻量对象，新建销毁几乎无开销
3. **贴合声明式思想**：只描述页面最终样子，不用手动维护视图变化
4. **利于节点复用**：不变结构更容易被 Element 缓存复用，减少重建

## 3. Element 核心作用

1. 充当**三棵树中间桥梁**，绑定上层 Widget、下层 RenderObject
2. 持有 `BuildContext`，管理组件完整生命周期
3. 执行**核心 Diff 算法**，对比新旧 Widget，决定更新 / 复用 / 删除节点
4. 持有 State 状态，监听状态变化，驱动页面局部刷新
5. 常驻内存稳定运行，是页面刷新真正的调度核心

## 4. RepaintBoundary 性能优化原理

1. 给组件划定**独立重绘边界**，单独生成图层缓存
2. 组件内部发生重绘时，**不会牵连外部组件一起重绘**
3. 缩小重绘范围，杜绝大面积无效重绘
4. 适合动画、轮播、列表 Item、频繁刷新控件，大幅减少 Skia 绘制开销