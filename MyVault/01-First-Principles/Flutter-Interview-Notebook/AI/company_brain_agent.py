"""
公司大脑 Agent —— 一个入口，全公司信息任意问

如果只写一个 Agent 来提效全员，就写它。
它不是给某一个角色用的，是给全公司每一个人用的。

核心思路：把公司所有散落的信息源接上，用 RAG + Function Calling，
         任何人用自然语言问一句话，Agent 自己去查、去汇总、给答案。

跑：python company_brain_agent.py
"""

import anthropic
import os
import json

# ============================================================
# 模拟公司信息源 —— 现实中接的是 Slack API / Jira API / Git / Confluence
# ============================================================

MOCK_KNOWLEDGE = {
    "用户反馈": """
- 最近 3 天，App Store 1 星评价增加了 40%，集中在"视频播放卡顿"和"闪退"
- 用户 @james_uk 反馈：Android 播放 GIF 时 App 直接崩溃
- 客服工单 #4521-#4580：60 条投诉都是"上传图片失败"
""",
    "Jira 本周": """
- FEAT-234: 内容发布器 V2（前端已完成，等后端 API）—— 负责：李明
- BUG-891: Android 12 GIF 崩溃（P0，已定位，待修复）—— 负责：张三
- BUG-892: iOS 图片上传失败（P1，排查中）—— 负责：王五
- FEAT-240: 内容审核 AI 初筛接入（开发中，预计下周三提测）—— 负责：童科强
- BUG-898: 用户反馈聚合 Agent 的 WebSocket 断连（P2，待排期）
""",
    "Git 本周": """
- main 分支最近 7 天合并了 34 个 PR
- 新增代码 2,400 行，删除 890 行
- 3 个 hotfix 合并到了 release/3.2.2：
  a8f3d1 - "修复 Android 12 视频播放器崩溃（ExoPlayer IllegalStateException）"
  b2c4e2 - "修复 iOS 图片上传失败（NSURLSession 超时未处理）"
  d7e1f3 - "修复 GIF 解码内存泄漏（未释放 Bitmap）"
""",
    "运营数据": """
- DAU: 28.7 万（周环比 +3%）
- 新增注册: 12,400（周环比 +8%）
- 内容发布量: 45,000 条（周环比 -2%，可能受上传 bug 影响）
- 用户举报量: 1,200 条（周环比 +15%，集中在成人内容误标）
- 付费转化率: 2.1%（周环比 -0.3%，卡顿可能是主因）
""",
    "团队": """
- 前端/Flutter: 4 人（童科强面试中）
- 后端: 6 人
- 运营: 3 人
- 审核: 5 人（人手不够，AI 审核接入后预计减到 3 人）
- 产品: 2 人
- 本周五团建，下午 2 点开始
""",
}

# ============================================================
# 工具定义
# ============================================================

TOOLS = [
    {
        "name": "search_knowledge_base",
        "description": "用关键词搜索公司知识库，返回匹配的信息。覆盖用户反馈、Jira 状态、Git 记录、运营数据、团队信息。",
        "input_schema": {
            "type": "object",
            "properties": {
                "query": {"type": "string", "description": "搜索关键词，如 'GIF崩溃' 'DAU' '内容审核'"},
                "source": {
                    "type": "string",
                    "enum": ["all", "用户反馈", "Jira", "Git", "运营数据", "团队"],
                    "description": "限定搜索范围，默认 all",
                },
            },
            "required": ["query"],
        },
    },
    {
        "name": "connect_expert",
        "description": "当信息库查不到时，返回相关的负责人，让用户直接找人。",
        "input_schema": {
            "type": "object",
            "properties": {
                "topic": {"type": "string", "description": "要找人的话题，如 '内容审核' '视频播放器' '运营数据'"}
            },
            "required": ["topic"],
        },
    },
]


def search_knowledge_base(query: str, source: str = "all") -> str:
    query_lower = query.lower()
    results = []

    sources_to_search = (
        MOCK_KNOWLEDGE.keys() if source == "all" else [s for s in MOCK_KNOWLEDGE if s == source]
    )

    for src in sources_to_search:
        content = MOCK_KNOWLEDGE[src]
        if any(kw in content for kw in query.split()):
            results.append(f"【{src}】\n{content[:300]}")

    return "\n\n".join(results) if results else f"未找到 '{query}' 相关信息"


def connect_expert(topic: str) -> str:
    experts = {
        "视频": "张三（Android 端）—— 负责 ExoPlayer 集成",
        "图片": "王五（iOS 端）—— 负责图片上传管线",
        "审核": "童科强（待入职）—— AI 审核 Agent 设计",
        "运营": "赵六（运营负责人）",
        "后端": "李明（后端负责人）—— 内容发布 API",
    }
    for key, value in experts.items():
        if key in topic:
            return f"负责人：{value}"
    return f"'{topic}' 暂无指定负责人，建议找 CTO"


TOOL_MAP = {
    "search_knowledge_base": search_knowledge_base,
    "connect_expert": connect_expert,
}


# ============================================================
# Agent 主循环
# ============================================================

SYSTEM_PROMPT = """你是公司内部的知识助手"小脑"。你可以查公司知识库和推荐负责人。

公司知识库包含：
- 用户反馈：App Store 评价、客服工单
- Jira：功能和 Bug 的状态、负责人
- Git：合并记录、hotfix
- 运营数据：DAU、注册、发布量、举报量、付费转化
- 团队：人员配置、团建

规则：
1. 先用自己的知识库回答
2. 查不到就推荐负责人
3. 如果信息涉及多个维度（比如"GIF崩溃影响多大"需要同时查 Bug 状态和运营数据），就多次搜索
4. 用简洁的中文回答，不超过 200 字"""


def run_company_brain(question: str):
    client = anthropic.Anthropic(api_key=os.environ["ANTHROPIC_API_KEY"])
    messages = [{"role": "user", "content": question}]

    print(f"👤 提问：{question}\n")

    round_num = 0
    while True:
        round_num += 1
        response = client.messages.create(
            model="claude-sonnet-4-6",
            max_tokens=1024,
            system=SYSTEM_PROMPT,
            messages=messages,
            tools=TOOLS,
        )

        text_parts = []
        tool_calls = []

        for block in response.content:
            if block.type == "text":
                text_parts.append(block.text)
            elif block.type == "tool_use":
                tool_calls.append(block)

        if not tool_calls:
            for t in text_parts:
                print(f"🤖 小脑：{t}")
            print(f"\n（共 {round_num} 轮查询）")
            break

        messages.append({"role": "assistant", "content": response.content})
        tool_results = []

        for tool in tool_calls:
            fn = TOOL_MAP[tool.name]
            result = fn(**tool.input)
            print(f"🔍 查：{tool.input.get('query', tool.input.get('topic', ''))}")
            tool_results.append({
                "type": "tool_result",
                "tool_use_id": tool.id,
                "content": result,
            })

        messages.append({"role": "user", "content": tool_results})


# ============================================================
# 跑几个典型问题
# ============================================================
if __name__ == "__main__":
    questions = [
        "GIF 崩溃那个 Bug 现在什么状态？影响了多少用户？",
        "这周产品有什么重要进展？哪些功能快上线了？",
        "内容审核人手够吗？AI 审核什么时候能用？",
    ]

    for q in questions:
        print("=" * 60)
        run_company_brain(q)
        print()
