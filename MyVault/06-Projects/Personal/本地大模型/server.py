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
