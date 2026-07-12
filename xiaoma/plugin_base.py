"""
XiaoMa Agent — 插件基类

任何人写一个插件只需要:
1. 继承 PluginBase
2. 实现 get_tools() 和 execute()
3. 丢进 plugins/ 目录，自动加载
"""

from dataclasses import dataclass, field
from typing import Any


@dataclass
class ToolDef:
    """工具定义"""
    name: str                                      # 工具名，全小写+下划线
    description: str                               # 一句话描述（给模型看的）
    parameters: dict = field(default_factory=dict)  # JSON Schema 格式参数定义
    examples: list = field(default_factory=list)    # 可选：用法示例

    def to_dict(self) -> dict:
        return {
            "name": self.name,
            "description": self.description,
            "parameters": self.parameters,
        }


class PluginBase:
    """所有插件的基类"""

    name: str = "unnamed_plugin"
    description: str = ""
    version: str = "1.0"

    def get_tools(self) -> list[ToolDef]:
        """返回此插件提供的所有工具定义"""
        raise NotImplementedError

    def execute(self, name: str, params: dict | None = None) -> str:
        """执行指定的工具，返回文本结果"""
        raise NotImplementedError

    def on_load(self):
        """插件被加载时调用，做初始化"""
        pass

    def on_unload(self):
        """插件被卸载时调用，做清理"""
        pass
