"""
文件工具插件 — 读/写/搜索/遍历
"""
from pathlib import Path
from xiaoma.plugin_base import PluginBase, ToolDef


class FileToolsPlugin(PluginBase):
    name = "file"
    description = "文件工具：读文件、搜索文件、列出目录"
    version = "1.0"

    def get_tools(self):
        return [
            ToolDef(name="read_file", description="读取文件内容",
                    parameters={"path": {"type": "string", "description": "文件路径"}}),
            ToolDef(name="list_dir", description="列出目录内容",
                    parameters={"path": {"type": "string", "description": "目录路径"},
                                "depth": {"type": "integer", "description": "递归深度(默认1)"}}),
            ToolDef(name="search_files", description="按名称搜索文件",
                    parameters={"pattern": {"type": "string", "description": "文件名模式"},
                                "path": {"type": "string", "description": "搜索根目录"}}),
            ToolDef(name="file_size", description="查看文件/目录大小",
                    parameters={"path": {"type": "string", "description": "路径"}}),
        ]

    def execute(self, name, params=None):
        params = params or {}
        return getattr(self, f"_{name}")(**params)

    def _read_file(self, path="."):
        p = Path(path)
        if not p.exists():
            return f"❌ 文件不存在: {path}"
        if p.is_dir():
            return f"❌ {path} 是目录不是文件"
        try:
            content = p.read_text(encoding="utf-8", errors="replace")
            if len(content) > 2000:
                content = content[:2000] + f"\n...（共{len(content)}字符，截断显示前2000）"
            return content
        except Exception as e:
            return f"❌ 读取失败: {e}"

    def _list_dir(self, path=".", depth=1):
        p = Path(path)
        if not p.exists():
            return f"❌ 目录不存在: {path}"
        if not p.is_dir():
            return f"❌ {path} 不是目录"
        result = []
        try:
            if depth <= 1:
                for item in sorted(p.iterdir()):
                    suffix = "/" if item.is_dir() else ""
                    result.append(f"  {item.name}{suffix}")
            else:
                result.append(f"  {p.name}/")
                self._walk(p, result, 1, depth)
        except Exception as e:
            return f"❌ 遍历失败: {e}"
        return "\n".join(result) if result else "(空目录)"

    def _walk(self, path, result, current, max_depth):
        if current > max_depth:
            return
        for item in sorted(path.iterdir()):
            indent = "  " * (current + 1)
            suffix = "/" if item.is_dir() else ""
            result.append(f"{indent}{item.name}{suffix}")
            if item.is_dir():
                self._walk(item, result, current + 1, max_depth)

    def _search_files(self, pattern="", path="."):
        p = Path(path)
        if not p.exists():
            return f"❌ 目录不存在: {path}"
        matches = list(p.rglob(pattern))
        if not matches:
            return f"🔍 未找到匹配 {pattern} 的文件"
        lines = [f"🔍 找到 {len(matches)} 个文件:"]
        for m in matches[:30]:
            lines.append(f"  {m.relative_to(p)}")
        if len(matches) > 30:
            lines.append(f"  ... 还有 {len(matches)-30} 个")
        return "\n".join(lines)

    def _file_size(self, path="."):
        p = Path(path)
        if not p.exists():
            return f"❌ 不存在: {path}"
        if p.is_file():
            size = p.stat().st_size
        else:
            size = sum(f.stat().st_size for f in p.rglob("*") if f.is_file())
        for unit in ["B", "KB", "MB", "GB"]:
            if size < 1024:
                return f"📦 {size:.1f} {unit}"
            size /= 1024
        return f"📦 {size:.1f} TB"
