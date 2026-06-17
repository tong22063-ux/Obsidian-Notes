"""
最小 Agent 实现 —— 自己写一个能调用工具的 AI Agent

核心概念：Agent = LLM + 工具 + 循环
  - LLM 负责「想」：决定下一步做什么
  - 工具负责「做」：执行具体操作
  - 循环负责「管」：思考→执行→观察→再思考，直到完成

跑之前：export ANTHROPIC_API_KEY="your-key"
运行：python minimal_agent_demo.py
"""

import anthropic
import json
import os

# ============================================================
# 第一步：定义工具（Agent 的手和脚）
# ============================================================
# 每个工具就是一个 Python 函数 + 一段 JSON 描述
# JSON 描述告诉 LLM：这个工具叫什么、干什么用、参数是什么

def get_weather(city: str) -> str:
    """模拟查天气——实际项目里这里调 API"""
    weather_data = {
        "北京": "晴，25°C，湿度 40%",
        "上海": "阵雨，28°C，湿度 75%",
        "深圳": "多云，30°C，湿度 65%",
    }
    return weather_data.get(city, f"没查到 {city} 的天气")


def calculate(expression: str) -> str:
    """安全的数学计算"""
    try:
        # 只允许数字和基本运算符，防止代码注入
        cleaned = "".join(c for c in expression if c in "0123456789.+-*/() ")
        result = eval(cleaned)
        return f"{expression} = {result}"
    except Exception as e:
        return f"算不了：{e}"


# 工具的 JSON Schema —— LLM 靠这个理解工具怎么用
TOOLS = [
    {
        "name": "get_weather",
        "description": "查询指定城市的天气",
        "input_schema": {
            "type": "object",
            "properties": {
                "city": {"type": "string", "description": "城市名，如 北京"}
            },
            "required": ["city"],
        },
    },
    {
        "name": "calculate",
        "description": "计算数学表达式",
        "input_schema": {
            "type": "object",
            "properties": {
                "expression": {"type": "string", "description": "数学表达式，如 (3+5)*2"}
            },
            "required": ["expression"],
        },
    },
]

# 工具名 → 函数 映射
TOOL_MAP = {
    "get_weather": get_weather,
    "calculate": calculate,
}

# ============================================================
# 第二步：Agent 循环（这是 Agent 的心脏）
# ============================================================

SYSTEM_PROMPT = """你是一个助手，可以调用工具来回答用户问题。
规则：
1. 能用工具查的就调工具，不要猜
2. 拿到工具结果后，用中文简洁回答用户
3. 不要编造数据"""


def run_agent(user_message: str):
    """Agent 主循环"""
    client = anthropic.Anthropic(api_key=os.environ["ANTHROPIC_API_KEY"])

    # 对话历史（这就是「短期记忆」）
    messages = [{"role": "user", "content": user_message}]

    print(f"👤 用户：{user_message}\n")

    # ---- Agent 循环开始 ----
    while True:
        # 1. 调用 LLM，让它决定：直接回答还是调工具？
        response = client.messages.create(
            model="claude-sonnet-4-6",
            max_tokens=1024,
            system=SYSTEM_PROMPT,
            messages=messages,
            tools=TOOLS,
        )

        # 2. 看 LLM 返回了什么
        text_block = None
        tool_blocks = []

        for block in response.content:
            if block.type == "text":
                text_block = block
            elif block.type == "tool_use":
                tool_blocks.append(block)

        # 3A. 如果 LLM 要调工具 → 执行工具，把结果喂回去
        if tool_blocks:
            # 先把 LLM 的回复（含 tool_use）加入历史
            messages.append({"role": "assistant", "content": response.content})

            tool_results = []
            for tool in tool_blocks:
                fn = TOOL_MAP.get(tool.name)
                args = tool.input
                result = fn(**args) if fn else f"未知工具 {tool.name}"

                print(f"🔧 调工具：{tool.name}({args}) → {result}")
                tool_results.append({
                    "type": "tool_result",
                    "tool_use_id": tool.id,
                    "content": result,
                })

            # 把工具结果喂回 LLM
            messages.append({"role": "user", "content": tool_results})
            # 继续循环 → LLM 拿到结果后再决定

        # 3B. 如果 LLM 直接给了文字回复 → 结束
        else:
            print(f"🤖 Agent：{text_block.text}")
            break


# ============================================================
# 跑起来
# ============================================================
if __name__ == "__main__":
    run_agent("北京今天天气怎么样？顺便帮我算一下 156 * 23 + 88")
