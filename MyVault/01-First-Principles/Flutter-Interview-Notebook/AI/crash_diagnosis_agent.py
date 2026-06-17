"""
崩溃诊断 Agent —— 手把手从零搭建

这个 Agent 干一件事：
  收到线上崩溃 → 自动定位根因 → 给出修复建议

跑：python crash_diagnosis_agent.py
"""

import anthropic
import os
import subprocess
import json
from pathlib import Path

# ============================================================
# 第一步：模拟一个真实的 Flutter 崩溃现场
# ============================================================

CRASH_REPORT = """
Flutter 崩溃报告
═══════════════════════════════
时间: 2026-06-12 14:32:15
版本: 3.2.1 (build 42)
平台: Android 12, iOS 16, 鸿蒙 4.0
影响用户: 1,247 人（最近 24 小时）
Crash-free rate 从 99.3% 降到 97.1%

崩溃堆栈：
═══════════════════════════════
Fatal Exception: java.lang.IllegalStateException
    at com.example.app.MainActivity.onActivityResult(MainActivity.kt:89)
    at android.app.Activity.dispatchActivityResult(Activity.java:7456)
    at android.app.ActivityThread.deliverResults(ActivityThread.java:4562)

Caused by: PlatformException(channel_error, Unable to establish connection on channel., null, null)
    at io.flutter.plugin.common.MethodChannel.invokeMethod(MethodChannel.java:112)
    at com.example.app.video.VideoPlayerPlugin.play(VideoPlayerPlugin.kt:56)
    at com.example.app.video.VideoPlayerPlugin.onMethodCall(VideoPlayerPlugin.kt:34)

触发场景：
  用户在视频播放页停留超过 5 分钟后，切换到后台再回来，点击播放按钮时崩溃。
  仅 Android 12 设备出现，iOS 正常。
  最近一次发版（v3.2.1）之后开始出现。
"""


# ============================================================
# 第二步：模拟代码库
# ============================================================

CODEBASE = {
    "lib/features/video/video_player_page.dart": """
class VideoPlayerPage extends StatefulWidget {
  @override
  State<VideoPlayerPage> createState() => _VideoPlayerPageState();
}

class _VideoPlayerPageState extends State<VideoPlayerPage>
    with WidgetsBindingObserver {
  late VideoPlayerController _controller;

  @override
  void initState() {
    super.initState();
    WidgetsBinding.instance.addObserver(this);

    // 注意：这里没有判空，如果初始化时未获取到视频数据会直接崩溃
    final videoData = context.read<VideoProvider>().currentVideo;
    _controller = VideoPlayerController.network(videoData.url);
    _controller.initialize().then((_) {
      setState(() {});
      _controller.play();  // 注意：没有检查 _controller 是否已经 dispose
    });
  }

  @override
  void didChangeAppLifecycleState(AppLifecycleState state) {
    if (state == AppLifecycleState.paused) {
      _controller.pause();
      // Bug 在此：暂停超过 5 分钟，Android 12 会释放 MediaCodec
      // 但这里没有释放 _controller
      // 回到前台时，_controller 持有的底层资源已经失效
    } else if (state == AppLifecycleState.resumed) {
      _controller.play();  // ← 崩溃触发点
      // _controller 需要先检查 isInitialized 再重新 initialize
    }
  }

  @override
  void dispose() {
    WidgetsBinding.instance.removeObserver(this);
    _controller.dispose();
    super.dispose();
  }
}
""",
    "android/app/src/main/kotlin/com/example/app/video/VideoPlayerPlugin.kt": """
class VideoPlayerPlugin : FlutterPlugin, MethodCallHandler {
    private var player: ExoPlayer? = null
    private var methodChannel: MethodChannel? = null

    override fun onAttachedToEngine(binding: FlutterPlugin.FlutterPluginBinding) {
        methodChannel = MethodChannel(binding.binaryMessenger, "video_player")
        methodChannel?.setMethodCallHandler(this)
    }

    override fun onMethodCall(call: MethodCall, result: Result) {
        when (call.method) {
            "play" -> {
                // Bug 在此：Android 12 的 MediaCodec 在后台超时释放
                // ExoPlayer 实例还在，但底层解码器已经失效
                // 需要捕获 IllegalStateException 并重新初始化
                player?.play()  // ← 崩溃点: player 非空，但内部状态已失效
                result.success(null)
            }
            "initialize" -> {
                val url = call.argument<String>("url") ?: ""
                player = ExoPlayer.Builder(/* context */).build()
                // 注意：没有设置 MediaSource
                // 没有注册 Player.Listener 监听错误回调
                player?.playWhenReady = true
                result.success(null)
            }
            else -> result.notImplemented()
        }
    }

    // 注意：onDetachedFromEngine 里没有 release player
    // 导致 Activity 重建后持有旧的 player 引用
    override fun onDetachedFromEngine(binding: FlutterPlugin.FlutterPluginBinding) {
        methodChannel?.setMethodCallHandler(null)
        methodChannel = null
        // player?.release()  ← 漏掉了这一行！
    }
}
""",
    "android/app/src/main/kotlin/com/example/app/MainActivity.kt": """
class MainActivity : FlutterActivity() {
    override fun onActivityResult(requestCode: Int, resultCode: Int, data: Intent?) {
        super.onActivityResult(requestCode, resultCode, data)
        // Bug：某些 Android 12 ROM 在视频全屏返回时
        // onActivityResult 先于 Flutter 引擎恢复，导致 channel 未就绪
        // 需要加 try-catch 或推迟 channel 调用
    }
}
""",
}

GIT_LOG_RECENT = """
最近 10 条 commit（与 video/player 相关的文件变更）：
──────────────────────────────────────────
a7f3d92 - 3天前 - "切换视频播放器底层：AVPlayer → ExoPlayer（Android 12 适配）"
         文件: VideoPlayerPlugin.kt (+45, -12)
         MainActivity.kt (+8, -2)

e2b8c41 - 5天前 - "修复视频页内存泄漏，添加 dispose 逻辑"
         文件: video_player_page.dart (+15, -3)

f1a9d83 - 7天前 - "升级 Flutter 3.22 → 3.24，适配 Impeller 引擎"
         文件: pubspec.yaml, AndroidManifest.xml

c4d7e12 - 9天前 - "优化视频预加载策略，减少首帧耗时"
         文件: video_provider.dart, video_player_page.dart
"""


# ============================================================
# 第三步：定义 Agent 的工具
# ============================================================

TOOLS = [
    {
        "name": "read_file",
        "description": "读取项目中的任意文件",
        "input_schema": {
            "type": "object",
            "properties": {
                "path": {"type": "string", "description": "文件路径，如 lib/features/video/video_player_page.dart"}
            },
            "required": ["path"],
        },
    },
    {
        "name": "search_code",
        "description": "在代码库中搜索关键词或符号",
        "input_schema": {
            "type": "object",
            "properties": {
                "query": {"type": "string", "description": "搜索关键词，如 'VideoPlayerPlugin' 或 'onActivityResult'"}
            },
            "required": ["query"],
        },
    },
    {
        "name": "git_log",
        "description": "查看指定文件的最近 git 提交记录",
        "input_schema": {
            "type": "object",
            "properties": {
                "file_path": {"type": "string", "description": "文件路径"},
                "days": {"type": "integer", "description": "查看最近几天的提交，默认 14"}
            },
            "required": ["file_path"],
        },
    },
    {
        "name": "git_diff",
        "description": "查看最近一次提交的具体代码变更",
        "input_schema": {
            "type": "object",
            "properties": {
                "commit_hash": {"type": "string", "description": "commit 哈希，如 a7f3d92"}
            },
            "required": ["commit_hash"],
        },
    },
]


def read_file(path: str) -> str:
    """模拟读文件"""
    for key, content in CODEBASE.items():
        if path in key or key in path:
            return content
    return f"[文件未找到] {path}"


def search_code(query: str) -> str:
    """模拟代码搜索——在所有文件里搜关键词"""
    results = []
    for path, content in CODEBASE.items():
        if query.lower() in content.lower():
            # 找到关键词所在行
            lines = content.split("\n")
            matches = []
            for i, line in enumerate(lines, 1):
                if query.lower() in line.lower():
                    matches.append(f"  L{i}: {line.strip()}")
            if matches:
                results.append(f"📄 {path}（{len(matches)} 处匹配）:\n" + "\n".join(matches[:5]))
    return "\n\n".join(results) if results else f"[未找到] {query}"


def git_log(file_path: str, days: int = 14) -> str:
    """查某个文件最近的 git log"""
    # 简化：返回预置的 log
    return GIT_LOG_RECENT


def git_diff(commit_hash: str) -> str:
    """查看某次 commit 的具体 diff"""
    diffs = {
        "a7f3d92": """
commit a7f3d92 - "切换视频播放器底层：AVPlayer → ExoPlayer（Android 12 适配）"

--- a/VideoPlayerPlugin.kt
+++ b/VideoPlayerPlugin.kt
-    private var player: AVPlayer? = null
+    private var player: ExoPlayer? = null
-    player = AVPlayer.create(context)
+    player = ExoPlayer.Builder(context).build()
     // ❌ 新增代码中未处理 ExoPlayer 的 IlleglStateException
     // ❌ 未注册 Player.Listener，错误回调丢失

--- a/MainActivity.kt
+++ b/MainActivity.kt
     // ❌ onActivityResult 中未 try-catch channel 调用
     // Android 12 特定 ROM 上，Activity 重建后 channel 可能未就绪
""",
        "e2b8c41": """
commit e2b8c41 - "修复视频页内存泄漏，添加 dispose 逻辑"

--- a/video_player_page.dart
+++ b/video_player_page.dart
+  @override
+  void dispose() {
+    WidgetsBinding.instance.removeObserver(this);
+    _controller.dispose();
+    super.dispose();
+  }
     // ❌ didChangeAppLifecycleState 中未处理 resumed 时的重新初始化
""",
    }
    return diffs.get(commit_hash, f"[无可用的 diff] {commit_hash}")


TOOL_MAP = {
    "read_file": read_file,
    "search_code": search_code,
    "git_log": git_log,
    "git_diff": git_diff,
}


# ============================================================
# 第四步：Agent 主循环
# ============================================================

SYSTEM_PROMPT = """你是一个移动端崩溃诊断专家。你分析线上 Crash 报告，定位根因，给出修复方案。

你的工具：
- read_file: 读取项目文件，查看源代码
- search_code: 在代码库中搜索类名、方法名、关键词
- git_log: 查看文件最近的 git 提交历史
- git_diff: 查看某次提交的具体代码变更

工作流程：
1. 先读崩溃堆栈，提取关键文件名和行号
2. 用 search_code 找到相关文件
3. 用 read_file 读相关代码
4. 用 git_log 看最近谁改过这些文件
5. 用 git_diff 看改了什么
6. 分析根因：是代码逻辑问题、Android 版本兼容问题、还是新提交引入的回归
7. 给出修复建议：具体改哪一行、怎么改

输出格式：
- 根因（一句话）
- 证据链（堆栈 → 代码 → Git 历史）
- 修复方案（具体代码）
- 影响范围（哪些版本/设备受影响）
- 优先级（P0/P1/P2）"""


def run_crash_agent(crash_report: str):
    client = anthropic.Anthropic(api_key=os.environ["ANTHROPIC_API_KEY"])

    messages = [
        {"role": "user", "content": f"请诊断以下线上崩溃：\n\n{crash_report}"}
    ]

    print("💥 收到线上崩溃报告\n")
    print(crash_report[:300] + "...\n")
    print("=" * 60)

    round_num = 0
    while True:
        round_num += 1
        print(f"\n🔄 第 {round_num} 轮：Agent 思考中...\n")

        response = client.messages.create(
            model="claude-sonnet-4-6",
            max_tokens=2048,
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

        # 输出本轮 LLM 的文字
        for text in text_parts:
            print(f"💭 {text}\n")

        # 没有工具调用 → Agent 分析完了，输出结论
        if not tool_calls:
            print("=" * 60)
            print("✅ 诊断完成")
            break

        # 有工具调用 → 执行工具，结果喂回去
        messages.append({"role": "assistant", "content": response.content})
        tool_results = []

        for tool in tool_calls:
            fn = TOOL_MAP.get(tool.name)
            args = tool.input
            result = fn(**args) if fn else f"未知工具 {tool.name}"

            print(f"🔧 {tool.name}({json.dumps(args, ensure_ascii=False)})")
            # 截断长结果
            short = result[:200] + "..." if len(result) > 200 else result
            print(f"   → {short}\n")

            tool_results.append({
                "type": "tool_result",
                "tool_use_id": tool.id,
                "content": result,
            })

        messages.append({"role": "user", "content": tool_results})


# ============================================================
# 跑起来
# ============================================================
if __name__ == "__main__":
    run_crash_agent(CRASH_REPORT)
