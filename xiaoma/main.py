"""
XiaoMa Agent — 命令行入口

用法:
  xiaoma chat          CLI 对话模式
  xiaoma serve         HTTP 服务模式
  xiaoma info          查看加载的工具
"""

import argparse
import logging
import sys
from pathlib import Path

from .config import Config
from .console import safe_print
from .kernel import XiaoMaKernel
from .plugin_loader import PluginLoader


def main():
    parser = argparse.ArgumentParser(description="🐎 XiaoMa Agent — 万能拔插工具箱")
    parser.add_argument("cmd", nargs="?", default="serve",
                        choices=["chat", "serve", "info", "version"])
    parser.add_argument("--config", default="xiaoma.yaml",
                        help="配置文件路径")
    parser.add_argument("--plugins", default="plugins",
                        help="插件目录路径")
    parser.add_argument("--port", type=int, default=8898)
    parser.add_argument("--host", default="0.0.0.0")
    args = parser.parse_args()

    if args.cmd == "version":
        from . import __version__
        safe_print(f"XiaoMa Agent v{__version__}")
        return

    # 加载配置
    config = Config(config_path=args.config)
    logging.basicConfig(level=config.get("logging.level", "INFO"))

    # 加载插件
    plugins = PluginLoader([Path(args.plugins)])
    plugins.load_all()

    # 初始化内核
    kernel = XiaoMaKernel(config=config, plugins=plugins)

    if args.cmd == "info":
        safe_print("🐎 XiaoMa Agent")
        safe_print(f"   工具: {len(plugins.all_tools)} 个")
        for t in plugins.all_tools:
            safe_print(f"     - {t.name}: {t.description}")
        safe_print(f"   插件: {list(plugins._plugins.keys())}")
        return

    if args.cmd == "serve":
        from .gateway import run_server
        run_server(kernel, host=args.host, port=args.port)
        return

    if args.cmd == "chat":
        safe_print("🐎 XiaoMa Agent CLI 模式 (输入 exit 退出)")
        while True:
            try:
                user = input("\n> ")
            except (EOFError, KeyboardInterrupt):
                break
            if user.lower() in ("exit", "quit", "q"):
                break
            if not user.strip():
                continue
            reply = kernel.chat(user, platform="cli")
            safe_print(">", reply)


if __name__ == "__main__":
    main()
