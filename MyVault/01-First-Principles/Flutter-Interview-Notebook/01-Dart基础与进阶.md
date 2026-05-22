# 01 Dart 基础与进阶

# 问题目录

- [[#语言核心]]
- [[#面向对象高频点]]
- [[#异步模型]]
- [[#Event Loop]]
- [[#Isolate]]
- [[#泛型与类型系统]]
- [[#扩展与语法增强]]
- [[#高频面试题]]
  - [[#1. final 和 const]]
  - [[#2. Future & Stream]]
  - [[#3. async/await 原理]]
  - [[#4. Isolate 不能共享对象]]
  - [[#5. 执行顺序]]

---

## 语言核心

- 一切皆对象，支持单继承 + 接口实现（`implements`）
- `final` 运行时常量，`const` 编译时常量
- 空安全：`String?`、`!`、`late`、required named parameter
- 集合字面量增强：collection if / for / spread 
	- **`...`**：展开集合，快速拼接
	- **`...?`**：空安全展开，避免 `null` 报错
	- **`if`**：集合内条件添加元素
	- **`for`**：集合内循环生成元素

## #面向对象高频点

- `extends`：继承实现
- `implements`：只继承接口，不继承实现
- `with`：mixin 复用能力
		- **Dart 单继承**，想复用多个功能 → 用 `with + mixin`
		- **mixin = 独立功能块**，无构造、不能实例化
		- **with 可以混入多个**，后面覆盖前面同名方法
		- **on 关键字**：限制 mixin 只能给指定类使用
		- 核心价值：**解耦、复用、避免冗余代码**
- `abstract`：抽象类定义规范
	- **抽象类 = 亲爹**：给你钱（代码），也给你规矩
	- **接口 = 合同**：只给你规矩，不给你钱
## #异步模型

- `Future`：一次性异步结果
- `Stream`：多次异步数据流
- `async/await`：语法糖，本质仍是 Future 链
- 错误处理：`try-catch` + `Future.catchError`
	- **Future** = 一次性异步（网络请求专用）
	- **Stream** = 多次异步流（实时数据专用）
	- **async/await** = Future 的美化写法（代码更简洁）
	- **try-catch / catchError** = 异步错误兜底（防止崩溃）
	
## Event Loop

- Microtask 优先级高于 Event Queue
- `scheduleMicrotask` 会先于 `Future(() {})` 执行
- UI 线程不要堆积大量 microtask，避免掉帧 
		- 微任务一直执行 → **阻塞 UI 渲染** → 页面**掉帧、卡顿、无响应**
 
## #Isolate

- Dart 并发基于 Isolate，内存不共享
- 主 Isolate 负责 UI 渲染= UI 主线程
- 子 Isolate 通过消息通信，适合 CPU 密集任务（JSON 大解析、加解密）
- Dart 是**单线程事件循环**（Future/Stream/Microtask 都在这一个线程里），
	**Isolate 是 Dart 真正的并发**：**独立线程、内存完全隔离、不共享、靠消息通信**。

	Isolate 之间交互：**端口消息通信**
	核心：**不能共享变量，只能靠 收发端口 传数据**
	两个核心类
	- `ReceivePort`：**收消息**（自己的信箱）
	- `SendPort`：**发消息**（寄信地址）
	`·主线给子线程发任务，子线程算完回结果；`
	`·不靠变量互通，只用端口收发消息。`

## 泛型与类型系统

- 泛型用于容器和 API 约束，提升可维护性
- `T extends BaseModel` 可以做上界约束
- 避免 `dynamic` 滥用，面试强调类型安全
  1. 项目优先使用**泛型+确定类型**
  2. 严格上界约束缩小类型范围
  3. 从语法层面保证类型安全，便于团队协作与后期重构
  4. 泛型定模板，`extends` 划范围，摒弃动态类型，强类型稳项目。


```
Future<List<T>> getList<T extends BaseModel>() async { // 统一解析、转换逻辑 return []; }
```


## 扩展与语法增强

- Extension：给现有类扩展方法
```
	// 给 String 扩展方法 
	extension StringExt on String { bool isEmptyStr() => trim().isEmpty; } 
	// 直接调用 
	void main(){ " ".isEmptyStr(); }	
```

- Callable class：实现 `call()` 让对象像函数
```
	 class Calc { 
		 int call(int a, int b) => a + b; 
	 }
	 void main() {
		  final c = Calc();
		   print(c(10,20)); // 直接像函数调用
	   }
```
- Cascade：`..` 连续调用

```
	class Person { 
		String? name; 
		void run(){}
	 } 
	 
	 void main() { 
		 // 级联写法 
		 Person() ..name = "张三" ..run();
	  }	
```
## 高频面试题

### 1. final 和 const

- **final**：运行时赋值，赋值后不可改
- **const**：编译时常量，值必须写死，复用常量实例

### 2. Future & Stream

- **Future**：单次异步结果，用于接口请求、单次耗时操作
- **Stream**：持续多次数据流，用于实时监听、消息推送

### 3. async/await 原理

只是**Future 语法糖**，底层依旧是 Future 回调链，仅简化异步书写形式。

### 4. Isolate 不能共享对象

每个 Isolate 拥有**独立内存堆**，设计为彻底隔离，规避多线程并发竞争问题，只能消息通信。

### 5. 执行顺序

**同步代码 → 清空所有 Microtask 微任务 → 执行 Event Queue 事件队列**
