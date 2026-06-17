"""
Function Calling 从零讲 —— Agent 的基石

一句话：让 LLM 不只是"输出文字"，而是能"决定调用哪个函数"。

跑：python function_calling_from_zero.py
"""

import anthropic
import os
import json

# ============================================================
# 第一步：没有 Function Calling 的世界
# ============================================================

def demo_without_tools():
    """
    没有 Function Calling 的 LLM：
    你问"北京天气怎么样？"
    LLM 说："抱歉，我不知道实时天气，我的知识截止到..."
    → LLM 只会说话，不会做事。它不能去查天气、不能读文件、不能跑命令。
    """
    print("━" * 50)
    print("❌ 没有 Function Calling 的 LLM：\n")
    print("  用户：北京今天天气怎么样？")
    print("  LLM：抱歉，我无法获取实时天气数据。\n")


# ============================================================
# 第二步：你手动帮 LLM 查，再喂给它 —— 最开始大家都是这么干的
# ============================================================

def demo_manual_workaround():
    """
    最原始的做法：人当中间商。
    1. 用户问一个问题
    2. 你（人）判断：这个问题 LLM 答不了，需要先查天气
    3. 你去 API 查天气，拿到结果
    4. 你把结果拼进 prompt，再问 LLM
    5. LLM 输出最终答案

    问题：每一步都要人参与。无法自动化。
    """
    print("━" * 50)
    print("⚠️  没 Function Calling 时的土办法（人当中间商）：\n")
    print("  用户 → LLM：北京天气？")
    print("  LLM：我查不了")
    print("  人 → 手动调天气 API → 拿到 '晴 25°C'")
    print("  人 → 把结果拼进 Prompt → LLM")
    print("  LLM：北京今天晴，25°C\n")
    print("  问题：每一步都要人参与，无法自动化。\n")


# ============================================================
# 第三步：Function Calling 来了 —— LLM 自己决定调哪个函数
# ============================================================

def demo_with_function_calling():
    """
    Function Calling 的核心：
    1. 你提前告诉 LLM："你有这些工具可以用"
    2. LLM 收到问题后，自己判断要不要用工具
    3. 如果要，LLM 返回的不是文字，而是一个 JSON："调 get_weather，参数 city=北京"
    4. 你的系统执行这个函数，拿到结果
    5. 把结果喂回 LLM，LLM 输出最终答案

    关键：第 3 步 LLM 输出的是结构化的 JSON，不是自然语言。
          这个 JSON 就是 Function Call。
    """

    # 告诉 LLM 有什么工具
    TOOLS = [
        {
            "name": "get_weather",
            "description": "查指定城市的实时天气",
            "input_schema": {
                "type": "object",
                "properties": {
                    "city": {"type": "string", "description": "城市名"}
                },
                "required": ["city"],
            },
        }
    ]

    def get_weather(city: str) -> str:
        return f"{city}：晴，25°C，湿度 40%"

    print("━" * 50)
    print("✅ 有了 Function Calling：\n")

    client = anthropic.Anthropic(api_key=os.environ["ANTHROPIC_API_KEY"])

    response = client.messages.create(
        model="claude-sonnet-4-6",
        max_tokens=256,
        tools=TOOLS,  # ← 告诉 LLM 你能用什么
        messages=[{"role": "user", "content": "北京今天天气怎么样？"}],
    )

    # LLM 的返回 —— 不是文字！是一个 tool_use 块
    print("  用户：北京今天天气怎么样？\n")

    for block in response.content:
        if block.type == "tool_use":
            print(f"  LLM 返回的不是文字，是一个 JSON Function Call：")
            print(f"  ┌──────────────────────────────────────┐")
            print(f"  │ {{")
            print(f'  │   "type": "tool_use",')
            print(f'  │   "name": "{block.name}",')
            print(f'  │   "input": {json.dumps(block.input, ensure_ascii=False)}')
            print(f"  │ }}")
            print(f"  └──────────────────────────────────────┘")
            print(f"\n  LLM 的意思是：")
            print(f'  "我不知道天气，但我会调用 get_weather(\'北京\') 来查"\n')

            # 系统执行这个函数
            result = get_weather(block.input["city"])
            print(f"  系统执行 get_weather('北京') → {result}\n")
            print(f"  然后把结果喂回 LLM，LLM 输出 → '北京今天晴，25°C，湿度 40%'\n")


# ============================================================
# 第四步：为什么叫 Function Calling？
# ============================================================

def demo_why_the_name():
    """
    普通 LLM 输出：自然语言文本
      "北京天气是晴天，温度 25 度"

    Function Calling 输出：结构化的函数调用指令
      {
        "name": "get_weather",
        "input": {"city": "北京"}
      }

    你的程序收到这个 JSON 后——
    不是把它显示给用户，而是真的去执行 get_weather("北京") 这个函数。

    所以叫 Function Calling：LLM 在"调用"你的函数。
    """
    print("━" * 50)
    print("📛 为什么叫 Function Calling？\n")
    print("  普通 LLM 输出 → 自然语言文本")
    print('    "北京天气是晴天，温度 25 度"\n')
    print("  Function Calling 输出 → 结构化的函数调用指令")
    print('    {"name": "get_weather", "input": {"city": "北京"}}\n')
    print("  你的程序收到后，真的去执行 get_weather('北京')")
    print("  LLM 在调用你的函数 —— 所以叫 Function Calling\n")


# ============================================================
# 第五步：Function Calling 和 Agent 的关系
# ============================================================

def demo_agent_connection():
    """
    Function Calling 是 Agent 的"手"。

    没有 Function Calling → LLM 是只会说话的脑袋
    有了 Function Calling  → LLM 有了手，能操作世界：
      - 手 = 读文件、写文件、跑命令
      - 手 = 查数据库、调 API、发邮件
      - 手 = 启动子 Agent

    Agent 循环的本质：
      while True:
          response = llm.call(messages, tools)
          if response 是文字:
              输出，结束
          if response 是 function_call:
              执行函数 → 结果塞回 messages → 继续循环

    整个 Agent 就是用 Function Calling 驱动的循环。
    """

    print("━" * 50)
    print("🔗 Function Calling 和 Agent 的关系：\n")
    print("  Function Calling = LLM 的手")
    print("  Agent = LLM + 手 + 循环（思考→动手→观察→再思考）\n")
    print("  Agent 循环的每一步决策，都是靠 Function Calling 实现的：\n")
    print("    第 1 轮：LLM → function_call('read_file', 'main.dart')")
    print("    第 2 轮：LLM → function_call('search', 'dispose')")
    print("    第 3 轮：LLM → function_call('git_log', 'main.dart')")
    print("    第 4 轮：LLM → '根因找到了，是 lifecycle 处理不完整'\n")
    print("  前三轮 LLM 都在"动手"，第四轮才"说话"。")
    print("  没有 Function Calling，LLM 连第一步都迈不出去。")


if __name__ == "__main__":
    demo_without_tools()
    demo_manual_workaround()
    demo_with_function_calling()
    demo_why_the_name()
    demo_agent_connection()
    print("━" * 50)
    print("\n📦 总结：")
    print("  Function Calling = LLM 输出不是文字，是结构化的函数调用指令")
    print("  这个指令 = {name: '函数名', input: {参数}}")
    print("  你的程序执行它 → 结果喂回 LLM → LLM 继续思考")
    print("  Agent = 用 Function Calling 驱动的 while 循环")
