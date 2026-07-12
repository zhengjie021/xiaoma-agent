"""
XiaoMa Agent — 配置管理器

支持 yaml 文件 + 环境变量双重来源。
环境变量优先级高于文件配置。
"""

import os
from pathlib import Path
from typing import Any


class Config:
    """配置管理器"""

    DEFAULTS = {
        "name": "XiaoMa Agent",
        "version": "1.0.0",
        "loop": {
            "max_turns": 20,
            "max_context_window": 4096,
            "compact_threshold": 3072,
        },
        "memory": {
            "short_max": 50,
            "long_max": 500,
        },
        "server": {
            "host": "0.0.0.0",
            "port": 8898,
            "workers": 1,
        },
        "models": {
            "local": {
                "name": "${LOCAL_MODEL:qwen35-4b:latest}",
                "url": "${OLLAMA_URL}/api/chat",
                "timeout": 120,
                "priority": 0,
            },
            "fallback": {
                "name": "${FALLBACK_MODEL}",
                "api_key_env": "FALLBACK_API_KEY",
                "base_url": "${FALLBACK_BASE_URL}",
                "timeout": 60,
                "priority": 1,
            },
        },
        "logging": {
            "level": "INFO",
        },
    }

    def __init__(self, config_path: str | Path | None = None):
        self._data = dict(self.DEFAULTS)
        if config_path:
            self._load_file(Path(config_path))
        self._resolve_env()

    def _load_file(self, path: Path):
        """从 yaml 文件加载配置"""
        if not path.exists():
            return
        try:
            import yaml
            with open(path) as f:
                user_config = yaml.safe_load(f) or {}
            self._deep_merge(self._data, user_config)
        except Exception:
            pass

    def _resolve_env(self):
        """递归解析 ${ENV_VAR:default} 占位符"""
        def _resolve(value):
            if isinstance(value, str) and "${" in value:
                import re
                def _replace(m):
                    expr = m.group(1)
                    if ":" in expr:
                        env_name, default = expr.split(":", 1)
                        return os.environ.get(env_name.strip(), default)
                    return os.environ.get(expr.strip(), "")
                return re.sub(r"\$\{([^}]+)\}", _replace, value)
            if isinstance(value, dict):
                return {k: _resolve(v) for k, v in value.items()}
            if isinstance(value, list):
                return [_resolve(v) for v in value]
            return value
        self._data = _resolve(self._data)

    def _deep_merge(self, base: dict, override: dict):
        """深度合并字典"""
        for key, value in override.items():
            if key in base and isinstance(base[key], dict) and isinstance(value, dict):
                self._deep_merge(base[key], value)
            else:
                base[key] = value

    def get(self, key: str, default: Any = None) -> Any:
        """点号分隔的键访问: config.get('server.port')"""
        parts = key.split(".")
        data = self._data
        for part in parts:
            if isinstance(data, dict):
                data = data.get(part)
            else:
                return default
        return data if data is not None else default

    @property
    def raw(self) -> dict:
        return self._data
