"""
子 Agent 与主 Agent 交互模型 —— 手写一个最小原型

核心机制：
  主 Agent = 拆任务 + 汇总结果（不干具体活）
  子 Agent = 领一个子任务 + 独立干活 + 只返回结论（不塞中间过程）
  交互方式 = 单向：主 → 子（派发任务）→ 子 → 主（返回结果）

为什么这么设计？
  如果全部在主 Agent 的上下文里做，三个任务的分析日志全堆在上下文窗口里，
  很快就爆了。子 Agent 有独立上下文，中间过程留在自己那，只把结论带回来。
  这就是 MapReduce 思想。

跑：python sub_agent_demo.py
"""

import anthropic
import os
import json
from concurrent.futures import ThreadPoolExecutor, as_completed

# ============================================================
# 场景：代码审查 —— 主 Agent 拆成 3 个子任务，并行跑
# ============================================================

CODE_TO_REVIEW = """
// Flutter 用户登录页面
import 'package:flutter/material.dart';
import 'package:http/http.dart' as http;
import 'dart:convert';

class LoginPage extends StatefulWidget {
  @override
  _LoginPageState createState() => _LoginPageState();
}

class _LoginPageState extends State<LoginPage> {
  final TextEditingController _usernameCtrl = TextEditingController();
  final TextEditingController _passwordCtrl = TextEditingController();
  bool _loading = false;

  Future<void> _login() async {
    setState(() => _loading = true);

    // 直接拼接 SQL —— 演示用的反面教材
    final query = "SELECT * FROM users WHERE username='${_usernameCtrl.text}' AND password='${_passwordCtrl.text}'";

    final response = await http.post(
      Uri.parse('https://api.example.com/login'),
      body: jsonEncode({
        'username': _usernameCtrl.text,
        'password': _passwordCtrl.text,  // 明文传密码
        'query': query,
      }),
    );

    // 没有 try-catch，网络异常直接崩

    setState(() => _loading = false);

    if (response.statusCode == 200) {
      final token = jsonDecode(response.body)['token'];
      // Token 存 SharedPreferences，没有加密
      Navigator.pushReplacementNamed(context, '/home');
    } else {
      // 错误信息直接暴露后端细节
      final error = jsonDecode(response.body)['error'];
      ScaffoldMessenger.of(context).showSnackBar(
        SnackBar(content: Text('Login failed: $error')),
      );
    }
  }

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      body: Padding(
        padding: EdgeInsets.all(16),
        child: Column(
          children: [
            TextField(controller: _usernameCtrl),
            TextField(controller: _passwordCtrl),
            // build 方法里直接写业务逻辑
            ElevatedButton(
              onPressed: _loading ? null : _login,
              child: Text(_loading ? 'Logging in...' : 'Login'),
            ),
          ],
        ),
      ),
    );
  }
}
"""


def call_llm(system_prompt: str, user_message: str) -> str:
    """单次 LLM 调用 —— 子 Agent 的本质就是一次独立的 LLM 调用"""
    client = anthropic.Anthropic(api_key=os.environ["ANTHROPIC_API_KEY"])
    response = client.messages.create(
        model="claude-sonnet-4-6",
        max_tokens=1024,
        system=system_prompt,
        messages=[{"role": "user", "content": user_message}],
    )
    return response.content[0].text


# ============================================================
# 子 Agent：每个只管一件事，有独立的 System Prompt 和上下文
# ============================================================

def security_review(code: str) -> str:
    """子 Agent 1：只查安全问题"""
    print("  🔒 子 Agent 1（安全审查）启动...")
    result = call_llm(
        system_prompt="""你是一个安全审查专家。只检查安全问题：
- SQL 注入
- 明文传输敏感数据
- Token/密钥存储不安全
- 错误信息泄露后端细节
- 输入未校验

用 3-5 条 bullet 列出发现的问题，每条标注严重度（高危/中危/低危）。
不要说代码风格或性能的问题——那些不是你负责的。""",
        user_message=f"审查以下代码的安全问题：\n\n```dart\n{code}\n```",
    )
    print("  🔒 子 Agent 1 完成")
    return result


def performance_review(code: str) -> str:
    """子 Agent 2：只查性能问题"""
    print("  ⚡ 子 Agent 2（性能审查）启动...")
    result = call_llm(
        system_prompt="""你是一个 Flutter 性能审查专家。只检查性能问题：
- 不必要的 widget rebuild
- build 方法里的重操作
- 未释放的资源（Controller、Listener）
- 主线程阻塞
- 大列表未用懒加载

用 3-5 条 bullet 列出发现的问题，每条标注影响程度（高/中/低）。
不要说安全或代码风格的问题——那些不是你负责的。""",
        user_message=f"审查以下 Flutter 代码的性能问题：\n\n```dart\n{code}\n```",
    )
    print("  ⚡ 子 Agent 2 完成")
    return result


def style_review(code: str) -> str:
    """子 Agent 3：只查代码风格"""
    print("  📏 子 Agent 3（风格审查）启动...")
    result = call_llm(
        system_prompt="""你是一个 Dart 代码风格审查专家。只检查风格问题：
- 命名不规范
- Widget 嵌套过深（超过 4 层）
- 方法过长
- 缺少类型注解
- 魔法数字/字符串
- 文件组织不合理

用 3-5 条 bullet 列出发现的问题。
不要说安全或性能的问题——那些不是你负责的。""",
        user_message=f"审查以下 Dart 代码的风格问题：\n\n```dart\n{code}\n```",
    )
    print("  📏 子 Agent 3 完成")
    return result


# ============================================================
# 主 Agent：只做两件事 —— 拆任务 + 汇总结果
# ============================================================

def main_agent(code: str):
    """
    主 Agent 的工作：
      1. 决定拆成几个子任务（安全 / 性能 / 风格）
      2. 把三个子 Agent 并行派发出去
      3. 收结果，汇总成一份审查报告

    关键：主 Agent 自己不读代码、不分析代码。
          它只管"拆"和"汇"，中间过程全在子 Agent 的上下文里。
    """
    print("=" * 60)
    print("🤖 主 Agent：收到代码审查请求")
    print("🤖 主 Agent：拆成 3 个子任务 → 安全 / 性能 / 风格")
    print("🤖 主 Agent：并行派发 3 个子 Agent...\n")

    # 并行执行 —— 三个子 Agent 同时跑，互不阻塞
    with ThreadPoolExecutor() as executor:
        futures = {
            executor.submit(security_review, code): "安全",
            executor.submit(performance_review, code): "性能",
            executor.submit(style_review, code): "风格",
        }

        results = {}
        for future in as_completed(futures):
            name = futures[future]
            results[name] = future.result()

    print("\n🤖 主 Agent：三个子 Agent 全部返回，开始汇总...\n")

    # 主 Agent 汇总 —— 用一次 LLM 调用把三个结论合并
    summary_prompt = f"""你是一个代码审查汇总员。三个专家分别审查了同一段代码，请汇总成一份报告。

【安全审查结果】
{results['安全']}

【性能审查结果】
{results['性能']}

【风格审查结果】
{results['风格']}

请输出一份代码审查报告：

## 一、阻塞性问题（必须修）
## 二、重要问题（建议修）
## 三、小建议（可选修）
## 四、总体评价（一段话）"""

    print("🤖 主 Agent：汇总中...\n")
    final_report = call_llm(
        system_prompt="你是代码审查汇总员。输出用中文。",
        user_message=summary_prompt,
    )

    print("=" * 60)
    print("📋 最终审查报告\n")
    print(final_report)
    print("\n" + "=" * 60)
    print("\n💡 关键数据：")
    print("  主 Agent 上下文：只存汇总结果（~500 tokens），不存子 Agent 过程")
    print("  子 Agent 上下文：各自独立，互不可见，跑完即销毁")
    print("  如果三个审查在主 Agent 里串行做 → 上下文塞满 3× 分析过程，容易爆")


# ============================================================
# 可视化：主 Agent 和子 Agent 的交互时序
# ============================================================

INTERACTION_DIAGRAM = """
主 Agent 与子 Agent 交互时序：

时间 →

主 Agent ──┬── 派发"安全审查" ──→ 子 Agent 1（独立上下文）
           │                         ├─ 读代码
           │                         ├─ 分析 SQL 注入
           │                         ├─ 分析明文传输
           │                         └─ 返回：3 个安全问题
           │
           ├── 派发"性能审查" ──→ 子 Agent 2（独立上下文）
           │                         ├─ 读代码
           │                         ├─ 分析 rebuild
           │                         ├─ 分析未释放资源
           │                         └─ 返回：2 个性能问题
           │
           ├── 派发"风格审查" ──→ 子 Agent 3（独立上下文）
           │                         ├─ 读代码
           │                         ├─ 分析命名
           │                         └─ 返回：4 个风格问题
           │
           ├── 三个全返回了，汇总 ──→ 生成最终报告

关键设计：
  - 子 Agent 互相不知道对方存在（上下文物理隔离）
  - 子 Agent 的中间分析日志不进入主 Agent 上下文
  - 主 Agent 只看到最终结论（Map 阶段 → Reduce 阶段）
  - 三个子 Agent 并行跑，总耗时 ≈ 最慢的那个
"""

if __name__ == "__main__":
    print(INTERACTION_DIAGRAM)
    print("\n")
    main_agent(CODE_TO_REVIEW)
