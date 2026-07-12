"""
XiaoMa Agent — HTTP 网关

提供 REST API 供外部调用。
"""

import json
import logging
from http.server import HTTPServer, BaseHTTPRequestHandler
from urllib.parse import urlparse
from typing import Any

from .console import safe_print
from .kernel import XiaoMaKernel

logger = logging.getLogger("xiaoma.gateway")


class GatewayHandler(BaseHTTPRequestHandler):

    kernel: XiaoMaKernel | None = None  # 类变量，由外部注入

    def _json(self, code: int, data: dict):
        self.send_response(code)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Access-Control-Allow-Origin", "*")
        self.end_headers()
        self.wfile.write(json.dumps(data, ensure_ascii=False).encode())

    def _text(self, code: int, text: str):
        self.send_response(code)
        self.send_header("Content-Type", "text/plain; charset=utf-8")
        self.end_headers()
        self.wfile.write(text.encode())

    def do_GET(self):
        path = urlparse(self.path).path
        k = GatewayHandler.kernel
        if path == "/health":
            self._json(200, {"status": "ok", "name": "XiaoMa Agent", "version": "1.0.0"})
        elif path == "/stats":
            self._json(200, {
                "turn": k.state["turn"] if k else 0,
                "tools": len(k.plugins.all_tools) if k and k.plugins else 0,
                "plugins": list(k.plugins._plugins.keys()) if k and k.plugins else [],
            } if k else {"error": "kernel not initialized"})
        elif path == "/tools":
            tools = [t.to_dict() for t in k.plugins.all_tools] if k and k.plugins else []
            self._json(200, {"tools": tools})
        else:
            self._json(404, {"error": "not_found"})

    def do_POST(self):
        path = urlparse(self.path).path
        length = int(self.headers.get("Content-Length", 0))
        body = self.rfile.read(length).decode() if length > 0 else "{}"
        try:
            data = json.loads(body)
        except json.JSONDecodeError:
            data = {"message": body}

        k = GatewayHandler.kernel
        if not k:
            self._json(500, {"error": "kernel not initialized"})
            return

        if path == "/chat":
            msg = data.get("message", data.get("content", ""))
            if not msg:
                self._json(400, {"error": "message required"})
                return
            reply = k.chat(msg, platform="api")
            self._json(200, {"reply": reply, "turn": k.state["turn"]})

        elif path == "/tool":
            result = k._execute(data.get("name", ""), data.get("params", {}))
            self._text(200, result)

        else:
            self._json(404, {"error": "not_found"})

    def log_message(self, fmt, *args):
        pass


def run_server(kernel: XiaoMaKernel, host: str = "0.0.0.0", port: int = 8898):
    """启动 HTTP 服务"""
    GatewayHandler.kernel = kernel
    server = HTTPServer((host, port), GatewayHandler)
    safe_print(f"\n🐎 XiaoMa Agent Gateway: http://{host}:{port}")
    safe_print("   POST /chat    对话")
    safe_print("   POST /tool    执行工具")
    safe_print("   GET  /health  健康检查")
    safe_print("   GET  /tools   查看工具列表")
    safe_print("   GET  /stats   统计信息")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        safe_print("\n🛑 已停止")
        server.server_close()
