"""
主子 Agent 通信通道 —— 就是 Function Calling，没有别的

跑：python agent_communication_channel.py
"""

import anthropic
import os
import json

# ============================================================
# 通信通道 = Tool Use，就这一个机制
# ============================================================

# 主 Agent 调用子 Agent 的工具定义
# 和查天气、查 Git 是完全一样的格式：name + description + input_schema
SUB_AGENT_TOOL = {
    "name": "spawn_code_reviewer",
    "description": "启动一个代码审查子 Agent，独立审查指定代码。子 Agent 跑在自己的上下文里，审查完返回结论。",
    "input_schema": {
        "type": "object",
        "properties": {
            "focus": {
                "type": "string",
                "enum": ["security", "performance", "style"],
                "description": "审查维度：security 安全，performance 性能，style 风格",
            },
            "code": {
                "type": "string",
                "description": "要审查的代码",
            },
        },
        "required": ["focus", "code"],
    },
}


def sub_agent_review(focus: str, code: str) -> str:
    """
    子 Agent 的实现。
    每次被调用 = 一次独立的 LLM 请求，有独立的上下文，和主 Agent 完全隔离。
    """
    prompts = {
        "security": "你只查安全问题：SQL 注入、明文密钥、敏感数据泄露。3 条 bullet。",
        "performance": "你只查性能问题：不必要的 rebuild、未释放资源、主线程阻塞。3 条 bullet。",
        "style": "你只查风格问题：Widget 嵌套过深、命名不规范、build 里写业务逻辑。3 条 bullet。",
    }

    client = anthropic.Anthropic(api_key=os.environ["ANTHROPIC_API_KEY"])
    response = client.messages.create(
        model="claude-sonnet-4-6",
        max_tokens=500,
        system=prompts[focus],
        messages=[{"role": "user", "content": f"审查：\n```dart\n{code}\n```"}],
    )
    return response.content[0].text


TOOL_MAP = {"spawn_code_reviewer": sub_agent_review}


# ============================================================
# 主 Agent 循环
# ============================================================

def main():
    code = """
class LoginPage extends StatefulWidget {
  Widget build(context) {
    final password = TextEditingController();  // build 里创建 controller
    return Column(children: [
      TextField(controller: password),
      ElevatedButton(onPressed: () {
        final sql = "SELECT * FROM users WHERE pwd='${password.text}'";
        http.post('/login', body: jsonEncode({'pwd': password.text}));
      }, child: Text('Login')),
    ]);
  }
}"""

    client = anthropic.Anthropic(api_key=os.environ["ANTHROPIC_API_KEY"])

    print("╔══════════════════════════════════════╗")
    print("║  通信通道拆解                         ║")
    print("╚══════════════════════════════════════╝\n")
    print("主 Agent 和子 Agent 之间只有一条通道：\n")
    print("  主 Agent → tool_use 块 → CC 框架 → 执行函数 → tool_result 块 → 主 Agent")
    print("     ↑                                                          ↑")
    print("     └──────────── 就是普通的 Function Calling ─────────────────┘\n")
    print("没有 WebSocket、没有消息队列、没有 gRPC。")
    print("子 Agent 就是被 Tool Use 调起来的一个函数，函数里发起了一次独立的 LLM 请求。\n")
    print("=" * 60 + "\n")

    messages = [
        {"role": "user", "content": f"帮我审查这段 Flutter 代码的安全、性能、风格：\n\n```dart\n{code}\n```"}
    ]

    round_num = 0
    while True:
        round_num += 1

        response = client.messages.create(
            model="claude-sonnet-4-6",
            max_tokens=1024,
            system="你是主 Agent。用 spawn_code_reviewer 工具启动子 Agent 做代码审查。并行调三个。",
            messages=messages,
            tools=[SUB_AGENT_TOOL],
        )

        # 数一下这轮有几个 tool_use
        text_blocks = []
        tool_blocks = []

        for block in response.content:
            if block.type == "text":
                text_blocks.append(block)
            elif block.type == "tool_use":
                tool_blocks.append(block)

        for t in text_blocks:
            print(f"💭 主 Agent：{t.text}\n")

        if not tool_blocks:
            print("=" * 60)
            print("✅ 审查完成。整个过程中——")
            print("  - 主 Agent 用 tool_use 调了子 Agent")
            print("  - 子 Agent 每次被调 = 一次新的独立 LLM 请求")
            print("  - 子 Agent 的结果通过 tool_result 回到主 Agent 上下文")
            print("  - 子 Agent 的中间思考过程永远不会进入主 Agent 上下文")
            break

        # 执行子 Agent（这里是顺序执行的，但实际 CC 可以并行）
        messages.append({"role": "assistant", "content": response.content})
        tool_results = []

        for tool in tool_blocks:
            print(f"🔧 主 Agent 调 tool：{tool.name}(focus={tool.input.get('focus')})")
            print(f"   ↳ 子 Agent 启动，在自己的上下文里分析...")

            result = TOOL_MAP[tool.name](**tool.input)

            print(f"   ↳ 子 Agent 返回，结果 {len(result)} 字符")
            print(f"   ↳ 结果通过 tool_result 块传回主 Agent 上下文\n")
            print(f"   ┌─ 子 Agent 返回内容（这是主 Agent 唯一能看到的部分）─┐")
            for line in result.strip().split("\n")[:4]:
                print(f"   │ {line}")
            print(f"   └──────────────────────────────────────────┘\n")

            tool_results.append({
                "type": "tool_result",
                "tool_use_id": tool.id,
                "content": result,
            })

        messages.append({"role": "user", "content": tool_results})


if __name__ == "__main__":
    main()
