---
title: 本地 Ollama LLM 部署全记录
date: 2026-05-07
tags:
  - Ollama
  - LLM
  - 本地部署
  - 项目实战
aliases:
  - Ollama 部署
  - 本地大模型
---

# 本地 Ollama LLM 部署全记录

在 macOS 上用 Ollama 部署大语言模型并搭建网页聊天界面的完整实战。

---

## 一、安装 Ollama

Ollama 是目前最流行的本地大模型运行框架，核心设计理念是**"像 Docker 管理容器一样管理大模型"**，通过高度工程化的封装让普通用户在消费级硬件上一键运行开源 LLM。

> [!note] 不是 Docker
> Ollama 不是 Docker 容器，而是**原生跨平台应用**，只是借鉴了 Docker 的镜像管理思想（提供类似 `pull`/`run` 的操作体验），而非基于 Docker 技术实现。

```bash
brew install ollama
```

**目录结构：**

| 内容 | 路径 |
|------|------|
| Ollama 程序 | `/opt/homebrew/Cellar/ollama/` |
| 模型文件 | `~/.ollama/models/` |
| 我的自定义模型配置 | `~/.ollama/ollama-modelfiles/` |
| 网页聊天项目 | `~/.ollama/ollama-web-chat/` |

---

## 二、下载并运行模型

```bash
# 1. 启动 Ollama 服务
ollama serve

# 2. 新建终端窗口，下载并运行模型
ollama run qwen2.5:7b
```

模型下载完会自动进入对话模式，直接输入提问即可。

> [!info] 为什么用 Ollama？
> 大模型可以直接运行在 macOS 上，不需要任何容器。但直接运行的门槛极高——手动配置 GPU 加速、管理模型文件、处理推理参数等。Ollama 把这些痛点全部解决了，一行命令就能跑起来。

**常用命令：**

| 操作 | 命令 |
|------|------|
| 退出对话 | 输入 `/exit` 或按 `Ctrl+D` |
| 查看已下载模型 | `ollama list` |
| 删除不需要的模型 | `ollama rm qwen2.5:7b` |
| 停止 Ollama 服务 | `brew services stop ollama` |
| 换模型 | `ollama run llama3.1` 或 `ollama run mistral` |
| 查看模型列表（API） | `curl http://localhost:11434/api/tags` |

---

## 三、搭建网页聊天界面

终端里只能自己用。如果想让同局域网的其他设备也能访问，需要网页界面。

### 核心问题与架构

浏览器不能直接调 `localhost:11434`，会被 CORS 策略拦截。

**方案：** 写一个本地代理服务器，浏览器访问代理，代理转发给 Ollama。

```
浏览器  →  localhost:8080（server.py）  →  localhost:11434（Ollama）
```

**项目位置：**

```
~/.ollama/ollama-web-chat/
├── server.py      # Python 代理服务器
├── index.html     # 网页聊天界面（含模型切换功能）
└── GUIDE.md       # 详细搭建说明
```

### server.py（代理服务器）

```python
#!/usr/bin/env python3
"""Local Ollama Chat Server - serves the web UI and proxies API calls to Ollama."""

import http.server
import json
import urllib.request
import os
import sys

OLLAMA_BASE = "http://localhost:11434"
PORT = 8080

# Never use system proxy for localhost
proxy_handler = urllib.request.ProxyHandler({})
opener = urllib.request.build_opener(proxy_handler)


class ProxyHandler(http.server.SimpleHTTPRequestHandler):
    """Serves static files from the current directory; proxies /api/* to Ollama."""

    def do_GET(self):
        if self.path == "/api/models":
            self._proxy_to_ollama("GET")
        else:
            super().do_GET()

    def do_POST(self):
        if self.path in ("/api/generate", "/api/chat", "/api/embed"):
            self._proxy_to_ollama("POST")
        else:
            self.send_error(404, "Not Found")

    def _proxy_to_ollama(self, method):
        content_length = int(self.headers.get("Content-Length", 0))
        body = self.rfile.read(content_length) if content_length > 0 else None

        url = f"{OLLAMA_BASE}{self.path}"
        req = urllib.request.Request(url, data=body, method=method)
        req.add_header("Content-Type", "application/json")

        try:
            with opener.open(req) as resp:
                response_body = resp.read()

                self.send_response(resp.status)
                self.send_header("Content-Type", "application/json")
                self.send_header("Access-Control-Allow-Origin", "*")
                self.send_header("Content-Length", str(len(response_body)))
                self.end_headers()
                self.wfile.write(response_body)

        except Exception as e:
            self.send_response(502)
            self.send_header("Content-Type", "application/json")
            self.end_headers()
            error_msg = json.dumps({"error": f"Cannot connect to Ollama: {e}"})
            self.wfile.write(error_msg.encode())

    def do_OPTIONS(self):
        self.send_response(204)
        self.send_header("Access-Control-Allow-Origin", "*")
        self.send_header("Access-Control-Allow-Methods", "GET, POST, OPTIONS")
        self.send_header("Access-Control-Allow-Headers", "Content-Type")
        self.end_headers()

    def log_message(self, format, *args):
        sys.stderr.write(f"[{self.log_date_time_string()}] {args[0]}\n")


if __name__ == "__main__":
    os.chdir(os.path.dirname(os.path.abspath(__file__)))
    print(f"\n  Ollama Chat Server running at http://localhost:{PORT}")
    print(f"  Using model: qwen2.5:7b")
    print(f"  Press Ctrl+C to stop\n")
    http.server.HTTPServer(("0.0.0.0", PORT), ProxyHandler).serve_forever()
```

### index.html（聊天界面）

完整源码：深色主题、Markdown 渲染、多行输入、打字动画、错误Toast。

<details>
<summary>点击展开完整 HTML 源码</summary>

```html
<!DOCTYPE html>
<html lang="zh-CN">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>Ollama Chat - qwen2.5:7b</title>
<style>
  :root {
    --bg: #1a1b1e;
    --sidebar-bg: #141517;
    --card-bg: #25262b;
    --input-bg: #2c2e33;
    --border: #373a40;
    --text: #e4e4e7;
    --text-secondary: #909296;
    --accent: #6366f1;
    --accent-hover: #818cf8;
    --user-bubble: #4338ca;
    --bot-bubble: #2c2e33;
    --code-bg: #1a1b1e;
    --danger: #ef4444;
    --radius: 12px;
  }
  * { margin: 0; padding: 0; box-sizing: border-box; }
  body {
    font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif;
    background: var(--bg);
    color: var(--text);
    height: 100vh;
    display: flex;
    flex-direction: column;
  }

  .header {
    background: var(--sidebar-bg);
    border-bottom: 1px solid var(--border);
    padding: 12px 20px;
    display: flex;
    align-items: center;
    gap: 10px;
    flex-shrink: 0;
  }
  .header .logo {
    width: 32px; height: 32px;
    background: var(--accent);
    border-radius: 8px;
    display: flex; align-items: center; justify-content: center;
    font-weight: 700; font-size: 16px; color: white;
  }
  .header h1 { font-size: 16px; font-weight: 600; }
  .header .badge {
    background: var(--card-bg);
    padding: 3px 10px;
    border-radius: 20px;
    font-size: 12px;
    color: var(--text-secondary);
  }
  .header .actions { margin-left: auto; display: flex; gap: 8px; }
  .header .actions button {
    background: var(--card-bg);
    border: 1px solid var(--border);
    color: var(--text-secondary);
    padding: 6px 12px;
    border-radius: 6px;
    cursor: pointer;
    font-size: 13px;
    transition: all .15s;
  }
  .header .actions button:hover { color: var(--text); border-color: var(--text-secondary); }

  .chat-container {
    flex: 1;
    overflow-y: auto;
    padding: 20px;
    display: flex;
    flex-direction: column;
    gap: 16px;
    scroll-behavior: smooth;
  }
  .chat-container .empty-state {
    flex: 1;
    display: flex;
    flex-direction: column;
    align-items: center;
    justify-content: center;
    color: var(--text-secondary);
    text-align: center;
    gap: 12px;
  }
  .chat-container .empty-state .icon {
    width: 64px; height: 64px;
    background: var(--accent);
    border-radius: 16px;
    display: flex; align-items: center; justify-content: center;
    font-size: 28px;
  }

  .message {
    display: flex;
    gap: 12px;
    max-width: 800px;
    margin: 0 auto;
    width: 100%;
    animation: fadeIn .2s ease;
  }
  @keyframes fadeIn { from { opacity: 0; transform: translateY(8px); } to { opacity: 1; transform: translateY(0); } }
  .message.user { flex-direction: row-reverse; }
  .message .avatar {
    width: 34px; height: 34px;
    border-radius: 8px;
    display: flex; align-items: center; justify-content: center;
    font-size: 16px;
    flex-shrink: 0;
    font-weight: 600;
  }
  .message.user .avatar { background: var(--accent); color: white; }
  .message.assistant .avatar { background: var(--card-bg); color: var(--text-secondary); }
  .message .content {
    background: var(--bot-bubble);
    padding: 12px 16px;
    border-radius: var(--radius);
    line-height: 1.6;
    font-size: 15px;
    word-break: break-word;
  }
  .message.user .content { background: var(--user-bubble); color: white; }
  .message .content p { margin-bottom: 8px; }
  .message .content p:last-child { margin-bottom: 0; }
  .message .content pre {
    background: var(--code-bg);
    padding: 12px 16px;
    border-radius: 8px;
    overflow-x: auto;
    margin: 8px 0;
    font-size: 13px;
    line-height: 1.5;
  }
  .message .content code {
    background: var(--code-bg);
    padding: 2px 6px;
    border-radius: 4px;
    font-size: 13px;
  }
  .message .content pre code { background: none; padding: 0; }
  .message .content ul, .message .content ol { padding-left: 20px; margin: 8px 0; }
  .message .content li { margin-bottom: 4px; }

  .message .status {
    color: var(--text-secondary);
    font-size: 12px;
    margin-top: 4px;
  }

  .typing { display: flex; gap: 4px; padding: 4px 0; }
  .typing span {
    width: 6px; height: 6px;
    background: var(--text-secondary);
    border-radius: 50%;
    animation: blink 1.4s infinite both;
  }
  .typing span:nth-child(2) { animation-delay: .2s; }
  .typing span:nth-child(3) { animation-delay: .4s; }
  @keyframes blink {
    0%, 60%, 100% { opacity: 0.3; transform: scale(0.8); }
    30% { opacity: 1; transform: scale(1); }
  }

  .input-area {
    border-top: 1px solid var(--border);
    padding: 16px 20px;
    background: var(--sidebar-bg);
    flex-shrink: 0;
  }
  .input-area .wrapper {
    max-width: 800px;
    margin: 0 auto;
    display: flex;
    gap: 10px;
    align-items: flex-end;
    background: var(--input-bg);
    border: 1px solid var(--border);
    border-radius: var(--radius);
    padding: 8px 12px;
    transition: border-color .15s;
  }
  .input-area .wrapper:focus-within { border-color: var(--accent); }
  .input-area textarea {
    flex: 1;
    background: none;
    border: none;
    color: var(--text);
    resize: none;
    font-size: 15px;
    font-family: inherit;
    line-height: 1.5;
    outline: none;
    max-height: 150px;
    padding: 4px 0;
  }
  .input-area textarea::placeholder { color: var(--text-secondary); }
  .input-area button {
    background: var(--accent);
    border: none;
    color: white;
    padding: 8px 16px;
    border-radius: 8px;
    cursor: pointer;
    font-size: 14px;
    font-weight: 600;
    white-space: nowrap;
    transition: background .15s;
    flex-shrink: 0;
  }
  .input-area button:hover { background: var(--accent-hover); }
  .input-area button:disabled { opacity: 0.5; cursor: not-allowed; }

  .input-area .hint {
    text-align: center;
    color: var(--text-secondary);
    font-size: 11px;
    margin-top: 8px;
    max-width: 800px;
    margin-left: auto;
    margin-right: auto;
  }

  .spinner {
    width: 18px; height: 18px;
    border: 2px solid var(--border);
    border-top-color: var(--accent);
    border-radius: 50%;
    animation: spin .6s linear infinite;
    margin: 0 auto;
  }
  @keyframes spin { to { transform: rotate(360deg); } }

  .toast {
    position: fixed;
    bottom: 100px;
    left: 50%;
    transform: translateX(-50%);
    background: var(--danger);
    color: white;
    padding: 10px 20px;
    border-radius: 8px;
    font-size: 14px;
    z-index: 100;
    animation: fadeIn .2s ease;
  }
</style>
</head>
<body>

<div class="header">
  <div class="logo">O</div>
  <h1>Ollama Chat</h1>
  <span class="badge">qwen2.5:7b</span>
  <div class="actions">
    <button onclick="newChat()">New Chat</button>
  </div>
</div>

<div class="chat-container" id="chatContainer">
  <div class="empty-state">
    <div class="icon">💬</div>
    <h2>qwen2.5:7b is ready</h2>
    <p>Type a message below to start chatting</p>
  </div>
</div>

<div class="input-area">
  <div class="wrapper">
    <textarea
      id="input"
      rows="1"
      placeholder="Ask anything..."
      onkeydown="handleKeyDown(event)"
      oninput="autoResize(this)"
    ></textarea>
    <button id="sendBtn" onclick="sendMessage()">Send</button>
  </div>
  <p class="hint">Powered by Ollama · Running locally</p>
</div>

<script>
const chatContainer = document.getElementById('chatContainer');
const input = document.getElementById('input');
const sendBtn = document.getElementById('sendBtn');
let isLoading = false;
let messages = [];

function autoResize(el) {
  el.style.height = 'auto';
  el.style.height = Math.min(el.scrollHeight, 150) + 'px';
}

function handleKeyDown(e) {
  if (e.key === 'Enter' && !e.shiftKey) {
    e.preventDefault();
    sendMessage();
  }
}

function scrollToBottom() {
  chatContainer.scrollTop = chatContainer.scrollHeight;
}

function formatMarkdown(text) {
  if (!text) return '';
  let html = text
    .replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;')
    .replace(/```(\w*)\n([\s\S]*?)```/g, '<pre><code>$2</code></pre>')
    .replace(/`([^`]+)`/g, '<code>$1</code>')
    .replace(/\*\*(.+?)\*\*/g, '<strong>$1</strong>')
    .replace(/\*(.+?)\*/g, '<em>$1</em>')
    .replace(/^[\s]*[-*]\s(.+)$/gm, '<li>$1</li>')
    .replace(/^[\s]*\d+\.\s(.+)$/gm, '<li>$1</li>')
    .replace(/((?:<li>.*<\/li>\n?)+)/g, '<ul>$1</ul>')
    .replace(/\n\n/g, '</p><p>')
    .replace(/\n/g, '<br>');
  return '<p>' + html + '</p>';
}

function addMessage(role, content) {
  const emptyState = chatContainer.querySelector('.empty-state');
  if (emptyState) emptyState.remove();

  const div = document.createElement('div');
  div.className = `message ${role}`;
  div.innerHTML = `
    <div class="avatar">${role === 'user' ? 'U' : 'AI'}</div>
    <div>
      <div class="content">${formatMarkdown(content)}</div>
    </div>
  `;
  chatContainer.appendChild(div);
  scrollToBottom();
  return div;
}

function addTypingIndicator() {
  const div = document.createElement('div');
  div.className = 'message assistant';
  div.id = 'typingIndicator';
  div.innerHTML = `
    <div class="avatar">AI</div>
    <div class="content">
      <div class="typing"><span></span><span></span><span></span></div>
    </div>
  `;
  chatContainer.appendChild(div);
  scrollToBottom();
}

function removeTypingIndicator() {
  const el = document.getElementById('typingIndicator');
  if (el) el.remove();
}

function setLoading(loading) {
  isLoading = loading;
  sendBtn.disabled = loading;
  input.disabled = loading;
  if (!loading) input.focus();
}

function showToast(msg) {
  const toast = document.createElement('div');
  toast.className = 'toast';
  toast.textContent = msg;
  document.body.appendChild(toast);
  setTimeout(() => toast.remove(), 3000);
}

async function sendMessage() {
  const text = input.value.trim();
  if (!text || isLoading) return;

  input.value = '';
  input.style.height = 'auto';

  addMessage('user', text);
  messages.push({ role: 'user', content: text });

  const contextMessages = messages.slice(-20);

  addTypingIndicator();
  setLoading(true);

  try {
    const response = await fetch('/api/chat', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({
        model: 'qwen2.5:7b',
        messages: contextMessages,
        stream: false,
      }),
    });

    if (!response.ok) {
      const err = await response.json().catch(() => ({ error: 'Unknown error' }));
      throw new Error(err.error || `HTTP ${response.status}`);
    }

    const data = await response.json();
    removeTypingIndicator();

    const reply = data.message?.content || '(empty response)';
    addMessage('assistant', reply);
    messages.push({ role: 'assistant', content: reply });

  } catch (err) {
    removeTypingIndicator();
    showToast(`Error: ${err.message}`);
    messages.pop();
  } finally {
    setLoading(false);
  }
}

function newChat() {
  messages = [];
  chatContainer.innerHTML = `
    <div class="empty-state">
      <div class="icon">💬</div>
      <h2>New Chat</h2>
      <p>Type a message below to start</p>
    </div>
  `;
  input.focus();
}

input.focus();
</script>

</body>
</html>
```

</details>

### 启动服务

```bash
cd ~/.ollama/ollama-web-chat
python3 server.py
```

浏览器打开 `http://localhost:8080`。

### 模型切换

页面顶部有下拉框，自动读取 Ollama 里所有注册的模型。切换后立即生效，选择会记住（localStorage），刷新不丢。

**如何添加新模型到下拉框：**

```bash
# 1. 创建 Modelfile（见第四节）
# 2. 注册到 Ollama
ollama create 模型名 -f Modelfile路径
# 3. 刷新网页，下拉框自动出现
```

### 局域网访问

```bash
# 查看本机局域网 IP
ipconfig getifaddr en0
```

其他设备在同一 WiFi 下访问 `http://<IP>:8080`。

### 常见故障

| 现象 | 原因 | 解决 |
|------|------|------|
| `curl: (56) Recv failure` / 网页打不开 | server.py 没启动 | `python3 server.py` |
| `Address already in use` | 8080 端口被占 | `lsof -ti :8080 \| xargs kill -9` |
| 网页发消息报错 | Ollama 没启动 | `ollama serve` |
| 下拉框只有一个模型 | `/api/tags` 没走代理 | server.py 的 `do_GET` 需包含 `/api/models` |
| 页面显示旧模型名 | 浏览器缓存 | `Cmd+Shift+R` 强制刷新 |

### 开机自启动（macOS）

创建 LaunchAgent 配置文件：

```bash
mkdir -p ~/Library/LaunchAgents
nano ~/Library/LaunchAgents/com.ollama.chat.plist
```

```xml
<?xml version="1.0" encoding="UTF-8"?>
<!DOCTYPE plist PUBLIC "-//Apple//DTD PLIST 1.0//EN"
  "http://www.apple.com/DTDs/PropertyList-1.0.dtd">
<plist version="1.0">
<dict>
    <key>Label</key>
    <string>com.ollama.chat</string>
    <key>ProgramArguments</key>
    <array>
        <string>/usr/bin/python3</string>
        <string>/Users/thorne/ollama-web-chat/server.py</string>
    </array>
    <key>WorkingDirectory</key>
    <string>/Users/thorne/ollama-web-chat</string>
    <key>RunAtLoad</key>
    <true/>
    <key>KeepAlive</key>
    <true/>
</dict>
</plist>
```

```bash
# 加载并启动
launchctl load ~/Library/LaunchAgents/com.ollama.chat.plist
# 停止自启动
launchctl unload ~/Library/LaunchAgents/com.ollama.chat.plist
```

---

## 四、改造模型：Modelfile

Modelfile 不重新训练模型，只在推理层面控制输出——**同一个 4.7G 模型文件，叠加不同参数和 SYSTEM 指令，产生不同行为**。

### 原理

```
qwen2.5:7b  ← 原始模型（4.7G，在 ~/.ollama/models/ 里）

qwen-translator ← 同一份模型 + temperature 0.1 + 翻译 SYSTEM 指令
qwen-coder      ← 同一份模型 + temperature 0.2 + 代码审查 SYSTEM 指令
```

`ollama create` 只存几十字节的参数差异，不复制模型。切换瞬间完成，因为权重已经在内存里。

### 我的 Modelfile

位置：`~/.ollama/ollama-modelfiles/`

| 文件 | 注册名 | 用途 |
|------|--------|------|
| `coder.Modelfile` | `qwen-coder` | 代码审查和编写，按安全>逻辑>性能排序 |
| `translator.Modelfile` | `qwen-translator` | 中英双向翻译，只输出译文不加任何废话 |

### 创建新角色

```bash
# 1. 写 Modelfile
nano ~/.ollama/ollama-modelfiles/新角色.Modelfile
```

```dockerfile
FROM qwen2.5:7b
PARAMETER temperature 0.7
PARAMETER num_ctx 8192

SYSTEM """你是一个XXX。行为准则：..."""
```

```bash
# 2. 注册
ollama create 注册名 -f ~/.ollama/ollama-modelfiles/新角色.Modelfile

# 3. 验证
ollama list

# 4. 刷新网页，下拉框里就出现了
```

### 修改已有角色

```bash
# 编辑 Modelfile 后
ollama rm 注册名
ollama create 注册名 -f ~/.ollama/ollama-modelfiles/xxx.Modelfile
```

### 关键参数速查

| 参数 | 作用 | 建议值 |
|------|------|--------|
| `temperature` | 创造性。0=保守，1=发散 | 代码 0.2，聊天 0.7，创意 1.2 |
| `top_p` | 词汇选择范围 | 0.8-0.95 |
| `num_ctx` | 上下文窗口（token） | 4096 默认，可扩到 16384 |
| `SYSTEM` | 角色人设和行为准则 | 最实用的改造方式 |

---

## 五、API 集成

```bash
curl http://localhost:11434/api/chat \
  -H "Content-Type: application/json" \
  -d '{
    "model": "qwen-translator",
    "messages": [{"role": "user", "content": "你好"}],
    "stream": false
  }'
```

---

## 六、文件速查

```
~/.ollama/
├── models/                         # Ollama 模型存储（4.7G）
├── ollama-modelfiles/              # 我的角色配置
│   ├── README.md
│   ├── coder.Modelfile
│   └── translator.Modelfile
└── ollama-web-chat/                # 网页聊天
    ├── server.py                   # 代理服务器
    ├── index.html                  # 聊天界面
    └── GUIDE.md                    # 搭建文档
```
