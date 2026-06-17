# Flutter 项目 Harness 工程化实践

> Claude Code 在 Flutter 工程中的五层约束体系——模型出错时，先怀疑 harness，再怀疑模型。

---

## 一、五层配置体系

Anthropic 官方推荐的扩展顺序（从轻到重）：

| 层 | 加载时机 | 消耗 Token | 适合放什么 |
|---|---|---|---|
| `CLAUDE.md` | 每轮都读 | 是（核心位置） | 硬约束、风格、已知踩坑 |
| Hooks | 生命周期事件 | 否（不在 prompt 中） | 确定性执行（格式化、静态分析） |
| Skills | 按需加载 | 渐进式披露 | 领域知识、专用工作流 |
| Plugins | 按需 | 按需 | 外部集成 |
| MCP Servers | 启动时 | 工具 schema 进 prompt | 外部系统（数据库、API） |

---

## 二、CLAUDE.md —— Flutter 项目的"宪法"

> **硬约束守则：告诉它不该做什么，比告诉它该做什么更有效。** Claude 本来就会写 Flutter 代码，你需要的是项目特有的约束。

### 模板（控制在 60 行以内）

```markdown
# Flutter 项目: <项目名>

## 硬约束（禁止触碰）
- 禁止提交 build/、.dart_tool/、.packages
- 禁止编辑 generated/ 和 *.g.dart —— 用 build_runner 重新生成
- 禁止提交 .env 或 API key（正则: /sk-[A-Za-z0-9]{32}/）
- 禁止直接编辑 pubspec.lock —— 用 flutter pub get

## 风格
- Dart: dart format + dart analyze（按 analysis_options.yaml）
- 能用 const 的地方一律 const
- 组合优于继承
- 测试放 test/，文件名 *_test.dart

## 项目结构
- lib/core/ → 共享工具、主题、路由
- lib/features/ → 按功能分模块（BLoC / Riverpod）

## 已知踩坑记录（必须列出具体历史故障）
- 模型曾试图编辑 pubspec.lock → 绝不允许，用 flutter pub get
- 模型曾删除 const 以为它是死代码 → 保留 const
- 模型曾在 build/ 下创建文件 → 永远写到 lib/

## 验证门禁
- 每次修改后 dart analyze . 必须通过
- flutter test 全部通过再结束
- 目标平台 flutter build 必须成功
```

### 关键原则

- **CLAUDE.md 是路由器，不是资料库**——超过 200 行触发截断
- **领域知识放 Skills**——按需加载，不占每轮 Token
- **负向约束 > 正向指导**——"不准做什么"比"应该做什么"执行更可靠

---

## 三、Hooks —— 不占 Token 的执行层

Hooks 在模型感知之外以 shell 脚本运行，适合做**强制执行**而非建议。

### settings.json 配置

```json
{
  "hooks": {
    "PostToolUse": [
      {
        "matcher": "Write|Edit",
        "command": "dart format \"$CLAUDE_FILE_PATH\" 2>/dev/null || true"
      }
    ],
    "Stop": [
      {
        "command": "dart analyze . 2>&1 | tail -30"
      },
      {
        "command": "flutter test --no-pub 2>&1 | tail -30"
      }
    ]
  }
}
```

### 各 Hook 的职责

| Hook | 时机 | 作用 |
|---|---|---|
| `PostToolUse` | 每次 Write/Edit 后 | 自动 `dart format` |
| `Stop` | 会话结束前 | 跑 `dart analyze` + `flutter test` |
| `PreToolUse` | Bash 执行前 | 拦截危险命令（force push、删除 build/） |
| `PreCompact` | 上下文压缩前 | 写交接文件，保存当前状态 |

### 安全拦截脚本

```bash
#!/bin/bash
INPUT="$1"
BLACKLIST=("rm -rf /" "git push --force" "flutter clean" "rm -rf build/")

for pattern in "${BLACKLIST[@]}"; do
  if echo "$INPUT" | grep -qi "$pattern"; then
    echo "BLOCKED: Dangerous command detected ($pattern)"
    exit 2
  fi
done
exit 0
```

---

## 四、Skills —— 渐进式披露领域知识

Skills 在被触发时才加载内容，省 Token、保持聚焦。

### Flutter 项目推荐 Skills

| Skill | 触发条件 | 作用 |
|---|---|---|
| `/create-bloc` | 新建功能模块 | 标准 BLoC 脚手架 + 测试模板 |
| `/debug-flutter` | Widget 渲染异常 | 添加调试工具、隔离问题 |
| `/add-dependency` | 添加包 | 安全更新 pubspec.yaml + 分析 |
| `/platform-review` | iOS/Android 发版前 | 平台特定检查 |
| `/golden-test` | UI 改动 | Golden test 建立和更新 |

### Skill 示例：`/create-bloc`

```markdown
# Skill: Create BLoC Feature Module

## Steps
1. 创建目录: lib/features/{feature_name}/
2. 创建 state: bloc/{feature_name}_state.dart (with Equatable)
3. 创建 event: bloc/{feature_name}_event.dart (with Equatable)
4. 创建 BLoC:  bloc/{feature_name}_bloc.dart
5. 创建 UI:   pages/{feature_name}_page.dart + widgets/
6. 创建测试: test/features/{feature_name}/bloc_test.dart
             test/features/{feature_name}/widget_test.dart

## 验证
- dart analyze 通过
- flutter test 通过
- BLoC 遵循 lib/core/bloc/base_bloc.dart 的标准模式
```

---

## 五、验证门禁 —— 让错误成本趋近于零

> 核心思想：**不怕 Claude 犯错，怕的是犯错后没有反馈。**

### 分层验证

| 时机 | 执行 | 耗时 |
|---|---|---|
| 每次 Write/Edit 后 | `dart format` | < 1s |
| Stop 前 | `dart analyze .` | < 10s |
| Stop 前 | `flutter test --no-pub` | < 2min |
| 提交前 | 全量测试 + 静态分析 | < 5min |
| CI | 全量 + 集成测试 + golden | 10-30min |

**理想环路**：沙箱 → 提取 stderr → 静默反馈 → 自动修复 → 循环直到通过，全程无需人工干预。

---

## 六、上下文管理 —— 保持在"聪明区间"

LLM 的推理质量在上下文填充 ~40% 后开始下降。

### 关键战术

1. **计划与执行分离**——计划阶段产生大量被丢弃的备选方案。实现阶段新开会话。
2. **写交接文件，不靠聊天记忆**——把状态变成文件：

   ```markdown
   # 当前状态
   - 已改动文件: lib/features/auth/bloc/*
   - 通过: auth_bloc_test.dart, auth_state_test.dart
   - 失败: 集成测试超时
   - 下一步: 增加 integration_test/auth_test.dart 的超时时间
   - 不要回头改: 现有的登录页样式
   ```

3. **拆分大型项目**——在子目录下启动 CC，不在一级目录。CC 会向上遍历加载多层 CLAUDE.md。
4. **3-6 个月做一次 ablate**——为旧模型写的规则，可能成为新模型的束缚。定期审视每一行是否还必要。

---

## 七、Flutter 特有反模式执法

| 反模式 | 如何防止 |
|---|---|
| 编辑 build/ 目录 | `permissions.deny` 配置 |
| 提交 .env 或密钥 | PreToolUse hook 扫描 |
| 删除 const 构造器 | CLAUDE.md 踩坑区 |
| 状态管理模式漂移 | CLAUDE.md + review agent |
| 直接 BuildContext 误用 | `dart analyze` 自动捕获 |
| 跳过 UI golden test | Stop hook 检查 test/golden/ |
| 使用 `!` 绕过 null safety | `dart analyze` 强制 |

---

## 八、80/20 法则

如果只做三件事：

1. **写一份精炼的 CLAUDE.md**（< 60 行），列出项目特有的踩坑记录
2. **Stop Hook 挂上 `dart analyze` + `flutter test`**——自动化验证，零成本
3. **计划与实现分两个会话**——用任务摘要文件传递状态

其余（MCP、Skills、子代理）是递进增强——只在某次具体失败证明你需要它时才加。

---

## 相关笔记

- [[如何给项目加上 Harness]] — Harness 四件套通用搭建流程
- [[如何写一个高质量的 CLAUDE.md]] — CLAUDE.md 写法详解，含 Flutter 示例
- [[Claude Code Harness 架构详解]] — Harness 双重服务对象、大/小 Harness、三层 settings
- [[Claude Code 配置体系全览]] — 五层配置体系全景
- [[AI 辅助项目初始化：新项目启动全流程]] — 从零搭 CC 项目的 7 层轨道
