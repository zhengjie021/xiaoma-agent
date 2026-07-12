"""
网页工具插件 — HTTP 请求/网页抓取/下载
"""
import json
import urllib.request
from xiaoma.plugin_base import PluginBase, ToolDef


class WebToolsPlugin(PluginBase):
    name = "web"
    description = "网页工具：HTTP请求、网页内容抓取"
    version = "1.0"

    def get_tools(self):
        return [
            ToolDef(name="http_get", description="发送HTTP GET请求",
                    parameters={"url": {"type": "string", "description": "目标URL"},
                                "timeout": {"type": "integer", "description": "超时秒数"}}),
            ToolDef(name="fetch_text", description="抓取网页纯文本内容",
                    parameters={"url": {"type": "string", "description": "网页URL"}}),
        ]

    def execute(self, name, params=None):
        params = params or {}
        return getattr(self, f"_{name}")(**params)

    def _http_get(self, url="", timeout=10):
        if not url:
            return "❌ 需要提供 url"
        try:
            req = urllib.request.Request(url, headers={
                "User-Agent": "Mozilla/5.0 XiaoMa-Agent/1.0"})
            resp = urllib.request.urlopen(req, timeout=timeout)
            data = resp.read().decode("utf-8", errors="replace")
            return f"✅ HTTP {resp.status} ({len(data)} 字节)\n{data[:1000]}"
        except urllib.request.HTTPError as e:
            return f"❌ HTTP {e.code}: {e.reason}"
        except Exception as e:
            return f"❌ 请求失败: {e}"

    def _fetch_text(self, url=""):
        if not url:
            return "❌ 需要提供 url"
        try:
            import re
            req = urllib.request.Request(url, headers={
                "User-Agent": "Mozilla/5.0 XiaoMa-Agent/1.0"})
            resp = urllib.request.urlopen(req, timeout=15)
            html = resp.read().decode("utf-8", errors="replace")
            # 粗略提取纯文本
            text = re.sub(r"<style[^>]*>.*?</style>", "", html, flags=re.DOTALL)
            text = re.sub(r"<script[^>]*>.*?</script>", "", text, flags=re.DOTALL)
            text = re.sub(r"<[^>]+>", " ", text)
            text = re.sub(r"\s+", " ", text).strip()
            if len(text) > 2000:
                text = text[:2000] + f"\n...（共{len(text)}字符）"
            return text
        except Exception as e:
            return f"❌ 抓取失败: {e}"
