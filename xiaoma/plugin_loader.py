"""
XiaoMa Agent — 插件加载器

自动扫描 plugins/ 目录，加载所有 PluginBase 子类。
支持目录扫描和显式注册两种模式。
"""

import importlib
import inspect
import logging
import pkgutil
from pathlib import Path
from typing import Any

from .plugin_base import PluginBase, ToolDef

logger = logging.getLogger("xiaoma.plugins")


class PluginLoader:
    """插件加载器 — 扫目录/注册/卸载"""

    def __init__(self, plugin_dirs: list[str | Path] | None = None):
        self._plugins: dict[str, PluginBase] = {}
        self._plugin_dirs = [Path(d) for d in (plugin_dirs or [])]

    @property
    def all_tools(self) -> list[ToolDef]:
        """所有已加载插件的工具合并列表"""
        tools = []
        for plugin in self._plugins.values():
            tools.extend(plugin.get_tools())
        return tools

    @property
    def tool_map(self) -> dict[str, tuple[str, PluginBase]]:
        """{tool_name: (plugin_name, plugin_instance)}"""
        m = {}
        for pname, plugin in self._plugins.items():
            for tool in plugin.get_tools():
                m[tool.name] = (pname, plugin)
        return m

    # ---- 加载 ----

    def load_all(self, extra_dirs: list[str | Path] | None = None):
        """加载所有插件"""
        dirs = list(self._plugin_dirs)
        if extra_dirs:
            dirs.extend(Path(d) for d in extra_dirs)
        for d in dirs:
            self._scan_dir(d)
        logger.info("已加载 %d 个插件, %d 个工具", len(self._plugins), len(self.all_tools))

    def register(self, plugin: PluginBase):
        """显式注册一个插件实例"""
        if plugin.name in self._plugins:
            logger.warning("插件 %s 已存在，覆盖", plugin.name)
        plugin.on_load()
        self._plugins[plugin.name] = plugin
        logger.info("注册插件: %s v%s (%d 工具)", plugin.name, plugin.version,
                     len(plugin.get_tools()))

    def unregister(self, name: str):
        """卸载指定插件"""
        plugin = self._plugins.pop(name, None)
        if plugin:
            plugin.on_unload()
            logger.info("卸载插件: %s", name)

    def unload_all(self):
        """卸载所有插件"""
        for name in list(self._plugins.keys()):
            self.unregister(name)

    # ---- 执行 ----

    def execute(self, tool_name: str, params: dict | None = None) -> str:
        """按工具名执行"""
        tool_map = self.tool_map
        if tool_name not in tool_map:
            return f"❌ 未知工具: {tool_name}，可用工具: {', '.join(sorted(tool_map.keys()))}"
        pname, plugin = tool_map[tool_name]
        try:
            result = plugin.execute(tool_name, params or {})
            return result
        except Exception as e:
            logger.exception("工具 %s/%s 执行异常", pname, tool_name)
            return f"❌ {tool_name} 执行异常: {e}"

    # ---- 内部 ----

    def _scan_dir(self, directory: Path):
        """扫描目录下的所有插件包（子目录含 __init__.py）"""
        if not directory.exists():
            logger.debug("插件目录不存在: %s", directory)
            return
        for item in sorted(directory.iterdir()):
            if not item.is_dir():
                continue
            init_py = item / "__init__.py"
            if not init_py.exists():
                continue
            self._load_package(item)

    def _load_package(self, pkg_dir: Path):
        """加载一个插件包，注册其中的 PluginBase 子类"""
        pkg_name = pkg_dir.name
        sys_path_backup = list(__import__("sys").path)
        try:
            __import__("sys").path.insert(0, str(pkg_dir.parent))
            spec = importlib.util.spec_from_file_location(
                pkg_name, pkg_dir / "__init__.py"
            )
            if spec is None:
                return
            mod = importlib.util.module_from_spec(spec)
            spec.loader.exec_module(mod)
            for _, obj in inspect.getmembers(mod, inspect.isclass):
                if (issubclass(obj, PluginBase) and obj is not PluginBase
                        and not inspect.isabstract(obj)):
                    plugin = obj()
                    self.register(plugin)
        except Exception as e:
            logger.warning("加载插件 %s 失败: %s", pkg_name, e)
        finally:
            __import__("sys").path = sys_path_backup
