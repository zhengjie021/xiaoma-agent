"""
XiaoMa Agent — 记忆系统

短时记忆（对话上下文）+ 长时记忆（结构化经验持久化）。
干净版，零业务依赖，纯 JSON 文件存储。
"""

import json
import logging
import time
from pathlib import Path
from typing import Any

logger = logging.getLogger("xiaoma.memory")


class XiaoMaMemory:
    """记忆系统"""

    def __init__(self, data_dir: str | Path, short_max: int = 50, long_max: int = 500):
        self.data_dir = Path(data_dir)
        self.data_dir.mkdir(parents=True, exist_ok=True)
        self.short_max = short_max
        self.long_max = long_max

        self.short_file = self.data_dir / "short.json"
        self.long_file = self.data_dir / "long.json"

        self.short: list[dict] = self._load(self.short_file, [])
        self.long: dict[str, dict] = self._load(self.long_file, {})

    def _load(self, path: Path, default: Any) -> Any:
        try:
            if path.exists():
                with open(path) as f:
                    return json.load(f)
        except Exception as e:
            logger.warning("读取 %s 失败: %s", path, e)
        return default

    def _save(self, data: Any, path: Path):
        try:
            with open(path, "w") as f:
                json.dump(data, f, ensure_ascii=False, indent=2)
        except Exception as e:
            logger.warning("保存 %s 失败: %s", path, e)

    # ---- 短时记忆 ----

    def add_short(self, role: str, content: str, turn: int = 0):
        self.short.append({
            "role": role,
            "content": content[:500],
            "turn": turn,
            "ts": time.time(),
        })
        if len(self.short) > self.short_max:
            self.short = self.short[-self.short_max:]
        self._save(self.short, self.short_file)

    def get_recent(self, n: int = 10) -> list[dict]:
        return self.short[-n:] if self.short else []

    def summarize(self) -> str:
        if not self.short:
            return ""
        turns = set(m["turn"] for m in self.short)
        return f"最近对话: {len(turns)}轮, {len(self.short)}条消息"

    # ---- 长时记忆 ----

    def set_long(self, key: str, value: Any):
        self.long[key] = {"value": value, "ts": time.time()}
        if len(self.long) > self.long_max:
            oldest = min(self.long.keys(), key=lambda k: self.long[k]["ts"])
            del self.long[oldest]
        self._save(self.long, self.long_file)

    def get_long(self, key: str, default: Any = None) -> Any:
        entry = self.long.get(key)
        return entry["value"] if entry else default

    def get_context(self) -> str:
        """构建上下文文本供模型用"""
        parts = []
        if self.long:
            items = []
            for k, v in sorted(self.long.items(), key=lambda x: -x[1]["ts"])[:5]:
                items.append(f"  {k}: {str(v['value'])[:100]}")
            if items:
                parts.append("[记忆]")
                parts.extend(items)
        summary = self.summarize()
        if summary:
            parts.append(f"[对话] {summary}")
            for m in self.short[-3:]:
                label = "用户" if m["role"] == "user" else "助手"
                parts.append(f"  [{label}] {m['content'][:100]}")
        return "\n".join(parts)

    # ---- 经验学习 ----

    def learn(self, category: str, key: str, solution: str):
        """记录经验"""
        exp = self.get_long("experience", {})
        if category not in exp:
            exp[category] = {}
        prev = exp[category].get(key, {})
        exp[category][key] = {
            "solution": solution,
            "ts": time.time(),
            "count": prev.get("count", 0) + 1,
        }
        self.set_long("experience", exp)

    def recall(self, category: str, key: str) -> str:
        """回想经验"""
        exp = self.get_long("experience", {})
        entry = exp.get(category, {}).get(key, {})
        return entry.get("solution", "")
