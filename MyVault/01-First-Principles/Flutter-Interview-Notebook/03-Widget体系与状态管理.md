# 03 Widget 体系与状态管理

## Widget 基础

- `StatelessWidget`：无内部可变状态，仅依赖传入参数，用于静态展示组件
- `StatefulWidget`：拥有内部可变状态，状态存储在 `State` 中，`setState` 可触发 UI 刷新
- `InheritedWidget`： 提供子树**跨层级高效数据共享**，无需逐层传递参数，是 Provider 等状态管理的底层基础

## Stateful 生命周期

- `createState`
- `initState`
- `didChangeDependencies`
- `build`
- `didUpdateWidget`
- `deactivate`
- `dispose`

## BuildContext 本质

- `BuildContext` 实际上是 Element 的抽象接口
- Context 与位置强相关，跨异步使用要判断 `mounted`
- 不要在 `initState` 直接依赖 Inherited 数据（可用 post frame）

## 状态管理选型

- Provider：轻量、学习成本低
- Riverpod：类型安全更好、解耦 BuildContext
- Bloc/Cubit：事件驱动，适合复杂业务
- GetX：上手快，但团队规范要求高

## 面试回答模板（选型）

- 业务复杂度：页面数量、共享状态规模
- 团队成本：学习曲线、调试难度
- 可测试性：状态与 UI 解耦程度
- 演进性：是否支持模块化扩展

## 常见反模式

- 大量状态塞进单个页面 State
- 在 build 中创建控制器或发请求
- 状态更新粒度过粗导致整页重建
- 忘记释放 `StreamSubscription` / `Controller`

## 最佳实践

- UI 状态与业务状态分离
- 副作用（请求/埋点）放在专门层
- 精细化刷新：`Selector` / `Consumer` / 分组件
- 为状态流转补齐单元测试

## 高频面试题

- Provider 为什么基于 InheritedWidget？
- Riverpod 比 Provider 强在哪里？
- Bloc 的事件流在复杂页面如何拆分？
- 如何避免 setState 导致大范围重建？
