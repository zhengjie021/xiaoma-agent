"""
自定义插件示例 — 5 行写一个插件

用法:
  1. 把这个文件放到 plugins/ 目录下
  2. 启动 xiaoma，自动加载
  3. kernel 会自动发现你的插件和工具
"""

from xiaoma.plugin_base import PluginBase, ToolDef


class GreetingPlugin(PluginBase):
    """打招呼插件"""
    name = "greeting"
    description = "示例插件：打招呼"
    version = "1.0"

    def get_tools(self):
        return [
            ToolDef(name="hello", description="打个招呼", parameters={
                "name": {"type": "string", "description": "你的名字"}
            }),
            ToolDef(name="weather", description="查看天气（示例）", parameters={
                "city": {"type": "string", "description": "城市名"}
            }),
        ]

    def execute(self, name, params=None):
        params = params or {}
        if name == "hello":
            who = params.get("name", "世界")
            return f"你好，{who}！我是 XiaoMa Agent 🤠"
        if name == "weather":
            city = params.get("city", "北京")
            return f"☀️ {city} 今天晴转多云，25-30°C（示例数据）"
        return f"❌ 未知工具: {name}"
