"""XiaoMa Agent — 万能拔插 AI Agent 工具箱"""

__version__ = "1.0.0"
__author__ = "zhengjie021"
__license__ = "MIT"

from .plugin_base import PluginBase, ToolDef
from .plugin_loader import PluginLoader
from .kernel import XiaoMaKernel
from .config import Config
from .memory import XiaoMaMemory
