"""
记忆工具插件 — 读写 XiaoMa 记忆
"""
from xiaoma.plugin_base import PluginBase, ToolDef


class MemoryToolsPlugin(PluginBase):
    name = "memory_tools"
    description = "记忆工具：读写短时/长时记忆"
    version = "1.0"

    # 会在注册后被注入 kernel 引用
    kernel = None

    def get_tools(self):
        return [
            ToolDef(name="remember", description="记住一条信息（长时记忆）",
                    parameters={"key": {"type": "string", "description": "记忆键"},
                                "value": {"type": "string", "description": "记忆内容"}}),
            ToolDef(name="recall", description="回想之前记住的信息",
                    parameters={"key": {"type": "string", "description": "记忆键"}}),
            ToolDef(name="list_memories", description="列出所有长时记忆", parameters={}),
            ToolDef(name="recent_chat", description="查看最近对话记录",
                    parameters={"count": {"type": "integer", "description": "条数"}}),
        ]

    def execute(self, name, params=None):
        params = params or {}
        return getattr(self, f"_{name}")(**params)

    def on_load(self):
        """加载时获取 kernel 引用"""
        # 会在外部设置
        pass

    def _remember(self, key="", value=""):
        if not key or not value:
            return "❌ 需要 key 和 value"
        if self.kernel:
            self.kernel.memory.set_long(key, value)
            return f"✅ 已记住: {key}"
        return "❌ 记忆系统未初始化"

    def _recall(self, key=""):
        if not key:
            return "❌ 需要 key"
        if self.kernel:
            value = self.kernel.memory.get_long(key)
            if value:
                return f"📝 {key}: {value}"
            return f"❌ 未找到: {key}"
        return "❌ 记忆系统未初始化"

    def _list_memories(self):
        if self.kernel and self.kernel.memory.long:
            lines = ["📝 长时记忆:"]
            for k, v in sorted(self.kernel.memory.long.items(),
                               key=lambda x: -x[1]["ts"])[:20]:
                lines.append(f"  {k}: {str(v['value'])[:80]}")
            return "\n".join(lines)
        return "📝 暂无长时记忆"

    def _recent_chat(self, count=5):
        if self.kernel:
            recent = self.kernel.memory.get_recent(count)
            if not recent:
                return "💬 暂无对话记录"
            lines = [f"💬 最近 {len(recent)} 条对话:"]
            for m in recent:
                label = "👤" if m["role"] == "user" else "🤖"
                lines.append(f"  {label} {m['content'][:100]}")
            return "\n".join(lines)
        return "❌ 记忆系统未初始化"
