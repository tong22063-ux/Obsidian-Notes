# 神农集团 Flutter 岗 — 高频追问

> 基于产品说明册推断的面试必问题，补 [[Flutter 面试高频核心题]] 和 [[自我介绍]] 没覆盖到的。

---

## 一、必问题（90% 会问）

### 1. 离线数据怎么设计？

> 产品说明册明确提了「离线数据」模块。这是这个岗位最可能追问的技术点。

**回答要点：**

- **本地存储**：Drift（SQLite），不是 Hive/SharedPreferences——养殖数据结构化程度高（饲料记录、健康台账、环控参数），SQLite 的事务和查询能力是刚需
- **离线队列**：用户提交表单时先写 Drift，同时入队一个待同步操作。网络恢复后 SyncEngine 按时间戳顺序重放
- **冲突策略**：服务端时间戳 last-write-wins——养殖数据以录入时间为准，不做复杂 CRDT
- **首屏秒开**：打开 App 先读本地缓存渲染，同时异步拉远端更新，用户感知不到网络延迟
- **网络监测**：connectivity_plus 监听，离线切在线自动触发 flush

---

### 2. 复杂表单怎么设计？17 个模块全是数据录入

> 养殖生产、健康、环控、饲料、仓储——每张表单字段多、校验复杂、部分联动。

**回答要点：**

- **表单状态管理**：用 Riverpod 的 StateNotifier 管一张表单的状态（字段值、校验结果、提交状态），不用 setState
- **动态表单**：不同模块表单字段差异大，定义 FormFieldConfig 配 DSL，服务器下发字段配置，客户端动态渲染——加新模块不用发版
- **校验**：Dart 的 `Formz` 或手写 Validator 类，每个字段一个 Validator，组合成 FormValidator
- **草稿保存**：表单输入一半退出 → Drift 自动保存草稿，下次进入恢复
- **离线提交**：填完提交 → 入离线队列 → 成功后清队列表

---

### 3. 权限和角色体系怎么设计？

> U 宝内部员工（多种角色：饲养员/兽医/管理员/销售）vs U 服外部客户（经销商/供应商）。

**回答要点：**

- **RBAC 模型**：Role-Based Access Control，后端定义角色-权限映射，App 启动时拉取当前用户权限列表
- **路由守卫**：GoRouter redirect 在进入模块前检查权限，没权限的模块入口直接不展示
- **功能级控制**：同一个「养殖生产」模块，饲养员能录入、兽医只能查看健康数据、管理员能导出
- **双 App 隔离**：U 宝和 U 服是两个独立 App，共享 core 但不共享认证——内部员工走 LDAP/企业账号，外部客户走手机号

---

### 4. 状态管理为什么选 Riverpod / BLoC？

> 已在 [[自我介绍#为什么不选 BLoC，选了 Riverpod]] 详细写了，面试时直接用。

**快速回答：** 6 个维度——模板代码量、Widget 树依赖、内存管理、离线异步处理、依赖注入、测试。说结论：两个 App 17 个模块+离线优先，BLoC 架构开销太大，Riverpod 更合适。

---

## 二、高频题（70% 会问）

### 5. Flutter 渲染流水线

> 经典题，必会。

Widget（配置）→ Element（实例树）→ RenderObject（layout → paint → composite）。

- Widget 是不可变的配置，每次 build 创建新 Widget 树
- Element 持有 Widget 和 RenderObject 的引用，负责 diff 新旧 Widget，只更新变化的部分
- RenderObject 负责实际的布局、绘制、点击测试

追问「为什么要理解三层」：自定义绘制时直接操作 RenderObject 避免不必要的 rebuild；RepaintBoundary 隔离重绘区域。

---

### 6. Flutter 性能优化做过哪些？

**回答要点（从你真实项目里挑）：**

- **长列表**：`ListView.builder` 按需创建，配合 `itemExtent` 固定高度跳过 layout
- **RepaintBoundary**：腾讯地图地图瓦片区域 vs UI 控件区域隔离重绘
- **图片缓存**：`cached_network_image`，限制最大缓存大小
- **包体积**：`--split-per-abi` 分离架构 + 混淆 + 图片压缩
- **首屏优化**：Native Splash 秒开 → Flutter 首帧截屏过渡，用户无白屏感知

---

### 7. Dio 拦截器链怎么设计的？

**回答要点：**

```dart
Dio()
  ..interceptors.add(AuthInterceptor())     // 自动注入 Token，401 时刷新
  ..interceptors.add(RetryInterceptor())     // 超时重试 3 次，退避算法
  ..interceptors.add(LogInterceptor())       // 开发环境打印请求/响应
  ..interceptors.add(OfflineInterceptor());  // 无网时走本地缓存兜底
```

- AuthInterceptor：无感刷新 Token——收到 401 → 加锁 → 用 refreshToken 换新 → 重放原请求 → 解锁。防止并发时重复刷新
- RetryInterceptor：指数退避——1s → 2s → 4s，最多 3 次

---

### 8. MES 中台对接怎么设计？

> 产品说明册明确提了"MES 系统向移动端的自然延伸"。

**回答要点：**

- **协议层统一**：定义 `mes_api` 共享包，所有 DTO 用 freezed 生成，跟 MES 后端约定好接口协议
- **分页策略**：养殖数据量大（每天每条猪都有记录），列表用游标分页（cursor-based），不用 offset——避免数据插入导致重复
- **数据同步**：关键数据（饲料配方、环控参数）启动时全量同步到本地，减少后续网络请求
- **版本兼容**：DTO 加 `@JsonKey(unknownEnumValue:)` 处理服务端新增字段，避免老客户端解析崩溃

---

## 三、HR 面高频题

### 9. 为什么看这个机会 / 为什么离开现在的公司？

> 你在海尔，HR 必问。

- 正面表述：看好农牧行业数字化——这是实业+科技的交叉点，神农从 MES 到移动端是真实的数字化转型需求，不是赶风口
- 技术匹配：7 年 Flutter + Android + iOS + 离线架构 + 复杂业务模块的经验刚好能用上
- 成长诉求：想从项目交付型转向长期产品型——海尔是外包/项目制，神农是自有产品持续迭代

---

### 10. 你的职业规划是什么？

- 短期（1-2 年）：把 U 宝/U 服架构搭稳，性能做好，成为神农移动端的技术 Owner
- 中期（2-4 年）：如果神农数字化继续深入（供应商协同、智能养殖 AI），架构上预留扩展空间，带小团队

---

### 11. 期望薪资？

> 根据市场情况自行填入。注意：说月薪不要说年薪。

---

### 12. 你对我们公司有什么了解？

- 神农集团，农牧产业链龙头企业，从养殖到屠宰到销售全链条
- 正在做数字化转型——从 MES 系统延伸到移动端
- 两款 Flutter App：神农 U 宝（内部员工，12 个模块）+ 神农 U 服（外部客户，5 个模块）

---

## 四、可能追问的技术细节

### 13. Flutter 和原生怎么通信的？

- MethodChannel：异步消息，Dart → C++ Engine → Platform 线程，JSON/Binary 序列化
- Pigeon：自动生成强类型代码，编译期校验，不用手拼字符串
- 插件生命周期：onAttachedToEngine → onDetachedFromEngine，注意在 detach 时释放资源

---

### 14. 你怎么保证 App 稳定性？

- **崩溃监控**：接入 Firebase Crashlytics / Bugly，线上崩溃邮件告警
- **降级策略**：MES 接口超时 → 展示本地缓存 + 「数据可能不是最新」的提示，不白屏
- **灰度发布**：用 Flutter 的 `--dart-define` 注入环境变量，测试/灰度/生产环境一键切换
- **日志**：网络请求/错误统一记录，离线时可导出诊断包

---

### 15. Git 工作流怎么管理？

- GitFlow：main → develop → feature/xxx → release/xxx
- Melos monorepo 下，每个 commit 标注影响范围：`feat(ubao): 添加饲料录入表单`
- Code Review：PR 必须至少一人 approve，CI 跑过 lint + test 才能合

---

### 16. 有没有做过 CI/CD？

- GitHub Actions / GitLab CI：push 触发自动 build + test + lint
- Fastlane：打包、签名、上传 TestFlight / 蒲公英
- 自动版本号：从 git tag 读取，避免手动改

---

## 快速复习路径

| 面试环节 | 看哪个 |
|---------|--------|
| HR 开场 | [[自我介绍#Flutter 岗位 HR 面口语版（神农集团）]] |
| 技术面架构 | [[自我介绍#技术面架构题：如果让我设计这套 App 框架]] |
| 状态管理追问 | [[自我介绍#为什么不选 BLoC，选了 Riverpod]] |
| Flutter 基础 | [[Flutter 面试高频核心题]] |
| AI 工程化 | [[面试编程 AI-口语版]] |
| 项目故事 | [[项目难题-Bug故事-口语版]] |
| HR 面 | [[HR面试技巧]] + 本文第三部分 |
