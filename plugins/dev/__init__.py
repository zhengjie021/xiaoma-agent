"""
开发工具插件 — 执行命令/运行代码
"""
import subprocess
import sys
import tempfile
from xiaoma.plugin_base import PluginBase, ToolDef


class DevToolsPlugin(PluginBase):
    name = "dev"
    description = "开发工具：执行系统命令、运行Python代码"
    version = "1.0"

    def get_tools(self):
        return [
            ToolDef(name="run_command", description="执行系统命令（只读操作，谨慎使用）",
                    parameters={"command": {"type": "string", "description": "要执行的命令"}}),
            ToolDef(name="run_python", description="运行一段Python代码",
                    parameters={"code": {"type": "string", "description": "Python代码"}}),
            ToolDef(name="pip_list", description="列出已安装的Python包", parameters={}),
        ]

    def execute(self, name, params=None):
        params = params or {}
        return getattr(self, f"_{name}")(**params)

    def _run_command(self, command=""):
        if not command:
            return "❌ 需要提供命令"
        if "rm -rf" in command or "mkfs" in command or "dd" in command:
            return "❌ 危险命令被阻止"
        try:
            result = subprocess.run(
                command, shell=True, capture_output=True, text=True, timeout=30)
            out = result.stdout[-1500:] if result.stdout else ""
            err = result.stderr[-500:] if result.stderr else ""
            if result.returncode != 0:
                return f"⚠️ 退出码 {result.returncode}\n{out}\n{err}"
            return out[:1500] if out else f"✅ 执行成功（无输出）"
        except subprocess.TimeoutExpired:
            return "⏰ 命令超时(30s)"
        except Exception as e:
            return f"❌ 执行失败: {e}"

    def _run_python(self, code=""):
        if not code.strip():
            return "❌ 需要提供 Python 代码"
        try:
            import io
            old_stdout = sys.stdout
            sys.stdout = captured = io.StringIO()
            try:
                exec(code, {"__builtins__": __builtins__})
            finally:
                sys.stdout = old_stdout
            output = captured.getvalue()
            return output[:1500] if output else "✅ 执行成功（无输出）"
        except Exception as e:
            return f"❌ 代码异常: {e}"

    def _pip_list(self):
        try:
            result = subprocess.run(
                [sys.executable, "-m", "pip", "list", "--format=columns"],
                capture_output=True, text=True, timeout=10)
            return result.stdout[:1500] if result.stdout else "无输出"
        except Exception as e:
            return f"❌ 查询失败: {e}"
