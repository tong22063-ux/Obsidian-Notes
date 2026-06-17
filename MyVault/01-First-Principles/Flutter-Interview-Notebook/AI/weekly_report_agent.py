"""
周报 Agent —— 替代"每周五下午憋周报"这个最烦人的日常流程

核心思路：
  1. 把原始数据丢给 Agent（git log、完成的任务列表）
  2. Agent 自动分类、提炼亮点、格式化输出
  3. 你只需要看一眼，改改就发

这就是「用 Agent 替代一个固定的日常工作流」的完整例子。

跑：python weekly_report_agent.py
"""

import anthropic
import os
from datetime import datetime, timedelta

# ============================================================
# 第一步：模拟数据源（实际项目里这些来自 git / Jira / Slack）
# ============================================================

THIS_WEEK = [
    "登录模块重构：把 Provider 全部迁移到 Riverpod，减少 40% 模板代码",
    "修复 iOS 端冷启动白屏 Bug，根因是 FlutterEngine 预热时机不对",
    "接入内容审核 API，完成 NSFW 图片过滤功能（成人内容自动拦截）",
    "优化 Feed 列表滑动帧率：ListView → ListView.builder + 图片懒加载，45fps→60fps",
    "Code Review 12 个 PR，发现 3 个内存泄漏隐患",
    "搭建 GitHub Actions CI，每次 PR 自动跑 flutter analyze + test",
    "修复 Android 12 闪退——WebView 的 onReceivedError 回调在 Android 12 行为变了",
    "和产品开了 3 次需求评审，内容发布器 V2 方案定了",
    "面试 2 个候选人，写了面试评估",
    "日常修了若干小 Bug：深色模式颜色错乱、Push 通知跳转失效、输入框焦点丢失",
]

NEXT_WEEK_PLAN = [
    "内容发布器 V2 开始开发",
    "Feed 推荐算法接入（服务端给接口，客户端做曝光上报）",
    "音视频播放组件调研——可能要自己封装一个 Flutter Plugin",
]

# ============================================================
# 第二步：工具定义（Agent 需要什么能力？这个场景不需要工具，纯文本处理）
# ============================================================
# 注意：不是所有 Agent 都需要调工具！
# 这个 Agent 的工作是「处理文本 → 生成结构化输出」，不需要调外部 API。
# 真正的 Agent 和普通 LLM 调用的区别在「循环决策」，不在于工具有无。

SYSTEM_PROMPT = """你是一个周报助手。用户会给你本周的工作记录和下周计划。

你的任务：
1. 把零散的工作记录按类别分组（功能开发 / Bug修复 / 性能优化 / 工程化 / 团队协作）
2. 提炼每组的核心亮点，用数据说话（如 "帧率 45→60"、"减少 40% 模板代码"）
3. 用一段话总结本周最重要的一个成果
4. 格式化输出：先写核心成果，再分组展开，最后写下周计划

规则：
- 不编造任何数据，只用用户给的原始信息
- 小 Bug 修复归入"日常维护"，不超过两行
- 周报不超过 500 字，老板没时间看长文
- 排版简洁，用 Markdown"""


def run_weekly_report_agent():
    """最简单的 Agent —— 不需要工具的纯文本处理 Agent"""
    client = anthropic.Anthropic(api_key=os.environ["ANTHROPIC_API_KEY"])

    this_week_text = "\n".join(f"- {item}" for item in THIS_WEEK)
    next_week_text = "\n".join(f"- {item}" for item in NEXT_WEEK_PLAN)

    user_message = f"""这是我的本周工作记录：
{this_week_text}

下周计划：
{next_week_text}

请生成周报。"""

    print("📋 原始工作记录（零散、未分类、不成体系）\n")
    print(user_message)
    print("\n" + "=" * 60 + "\n")

    # 这个 Agent 的循环极其简单——因为没有工具要调，一轮就结束了
    # 但如果有工具（比如查 Jira、查 Git），就会进入多轮循环
    response = client.messages.create(
        model="claude-sonnet-4-6",
        max_tokens=2048,
        system=SYSTEM_PROMPT,
        messages=[{"role": "user", "content": user_message}],
    )

    print("📝 Agent 生成的周报（结构化、有重点、可直接发）\n")
    print(response.content[0].text)


# ============================================================
# 进阶：如果加上工具会怎样？
# ============================================================

def demo_with_tools():
    """
    如果有 Git 工具，Agent 的流程就会变成多轮循环：

    第 1 轮：LLM 决定 "我需要看本周 git log"
           → 调 git_log 工具 → 拿到 50 条 commit
    第 2 轮：LLM 分析 commit，"feat/fix/refactor 混在一起，需要分类"
           → 调 categorize_commits 工具 → 分组完成
    第 3 轮：LLM 发现 "flutter analyze 失败了 3 次，可能是 CI 问题"
           → 调 ci_status 工具 → 确认是 flaky test
    第 4 轮：LLM "信息够了，生成周报"
           → 输出最终结果

    这就是 Agent 和单次 API 调用的区别——
    单次调用 = 你把所有信息准备好，LLM 格式化输出
    Agent    = 你只给目标，LLM 自己决定需要什么信息、主动去查、查完再写
    """
    print("如果一个周报 Agent 接上了 Git + Jira + CI 工具：\n")
    print(demo_with_tools.__doc__)


if __name__ == "__main__":
    run_weekly_report_agent()
    print("\n" + "=" * 60 + "\n")
    demo_with_tools()
