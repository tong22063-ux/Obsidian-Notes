# 本地 Ollama 网页聊天搭建指南

通过网页界面调用本地 Ollama 模型的完整步骤。

---

## 第 1 步：确认 Ollama 已安装并运行

打开终端，检查 Ollama 是否启动：

```bash
curl http://localhost:11434/api/tags
```

如果返回模型列表（包含你的 `qwen2.5:7b`），说明 Ollama 已运行，跳过本步骤。

如果提示 `Connection refused`，先启动 Ollama：

```bash
ollama serve
```

确认模型已下载：

```bash
ollama list
```

如果没有模型，先下载：

```bash
ollama pull qwen2.5:7b
```

---

## 第 2 步：搭建项目的核心问题

让浏览器直接调用 Ollama 的 `localhost:11434` 会遇到 **CORS 跨域问题**。直接打开 HTML 文件（`file://` 协议）发请求会被浏览器拦截。

**解决方案：** 用一个本地代理服务器，浏览器访问代理服务器（端口 8080），代理服务器转发请求给 Ollama（端口 11434）。

```
浏览器  →  localhost:8080（server.py）  →  localhost:11434（Ollama）
```

---

## 第 3 步：创建项目文件

创建目录：

```bash
mkdir ~/ollama-web-chat
cd ~/ollama-web-chat
```

### 创建 server.py（代理服务器）

```bash
nano server.py
```

粘贴以下内容，保存（Ctrl+O，Ctrl+X）：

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

### 创建 index.html（网页界面）

```bash
nano index.html
```

粘贴以下完整内容，保存：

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
  .message .content pre code {
    background: none;
    padding: 0;
  }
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

---

## 第 4 步：启动服务

```bash
cd ~/ollama-web-chat
python3 server.py
```

终端会显示：

```
Ollama Chat Server running at http://localhost:8080
Using model: qwen2.5:7b
Press Ctrl+C to stop
```

打开浏览器，访问 **http://localhost:8080**，就可以开始聊天了。

---

## 常见问题排查

### 1. 网页打不开（浏览器显示无法连接）

检查服务器是否在运行：

```bash
lsof -i :8080
```

如果没有输出，说明 server.py 没启动，重新执行 `python3 server.py`。

### 2. 网页能打开，但发消息报错

先确认 Ollama 在运行：

```bash
curl http://localhost:11434/api/tags
```

如果 `Connection refused`，先启动 Ollama：

```bash
ollama serve
```

### 3. 模型名字不对

如果你用的不是 `qwen2.5:7b`，需要修改两个地方：

- `server.py` 里 `OLLAMA_BASE` 不用改
- `index.html` 里搜索 `qwen2.5:7b`，换成你的模型名（如 `llama3:8b`）

### 4. 端口被占用

如果 8080 端口被其他程序占用，修改 `server.py` 中的 `PORT = 8080` 为其他端口（如 `PORT = 3000`），然后访问对应端口。

### 5. 想开机自启动（macOS）

创建 LaunchAgent 配置文件：

```bash
mkdir -p ~/Library/LaunchAgents
nano ~/Library/LaunchAgents/com.ollama.chat.plist
```

粘贴以下内容（注意把 `/Users/你的用户名` 换成实际路径）：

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

加载并启动：

```bash
launchctl load ~/Library/LaunchAgents/com.ollama.chat.plist
launchctl start com.ollama.chat
```

停止自启动：

```bash
launchctl unload ~/Library/LaunchAgents/com.ollama.chat.plist
```

---

## 架构说明

为什么需要一个 server.py 而不能直接用 HTML 文件？

```
直接打开 HTML 文件的问题：
  浏览器（file://）──POST──✗── localhost:11434（Ollama）
                    CORS 拦截，请求发不出去

加上代理服务器：
  浏览器（localhost:8080）──POST──→ server.py ──转发──→ localhost:11434
                              ←── 响应  ←──响应──
  同源访问，没有 CORS 问题
```

- **index.html**：聊天界面，浏览器渲染
- **server.py**：做两件事
  1. 提供 HTML 文件（静态文件服务）
  2. 把 `/api/*` 的请求转发给 Ollama（反向代理）
- **Ollama**：实际跑模型的进程（端口 11434）
