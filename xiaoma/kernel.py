"""
XiaoMa Agent — 六层内循环引擎

收到消息 → 进入循环
  L1 🔍 感知     - 读记忆+状态
  L2 💡 理解     - 分析意图
  L3 📋 规划     - 选工具 or 回复
  L4 🛠 执行     - 调模型/跑工具
  L5 ✅ 验证     - 检查结果+修复
  L6 📝 学习     - 更新记忆

终止条件: 10种  恢复路径: 7条
"""

import json
import logging
import re
import time
from typing import Any

from .config import Config
from .memory import XiaoMaMemory
from .plugin_loader import PluginLoader

logger = logging.getLogger("xiaoma.kernel")

# ---- 终止条件 ----
STOP_COMPLETED = "completed"
STOP_MAX_TURNS = "max_turns"
STOP_BLOCKING_LIMIT = "blocking_limit"
STOP_MODEL_ERROR = "model_error"
STOP_PROMPT_TOO_LONG = "prompt_too_long"
STOP_TOOLS_ABORTED = "tools_aborted"

# ---- 恢复路径 ----
RECOVERY_COLLAPSE = "collapse_drain"
RECOVERY_COMPACT = "reactive_compact"
RECOVERY_ESCALATE = "max_tokens_escalate"
RECOVERY_TOKEN_RETRY = "token_retry"
RECOVERY_BUDGET_CONTINUE = "budget_continue"
RECOVERY_NORMAL = "normal_next"


class XiaoMaKernel:
    """小马内核 — 六层内循环"""

    def __init__(self, config: Config | None = None, plugins: PluginLoader | None = None):
        self.config = config or Config()
        self.memory = XiaoMaMemory(
            data_dir=".",
            short_max=self.config.get("memory.short_max", 50),
            long_max=self.config.get("memory.long_max", 500),
        )
        self.plugins = plugins or PluginLoader()
        self.state: dict[str, Any] = {
            "turn": 0,
            "max_turns": self.config.get("loop.max_turns", 20),
            "stop_reason": None,
            "recoveries": [],
        }

    @property
    def tool_descriptions(self) -> str:
        tools = self.plugins.all_tools
        if not tools:
            return "(暂无工具)"
        return "\n".join(f"- {t.name}: {t.description}" for t in tools)

    # ==================== 公开入口 ====================

    def chat(self, user_input: str, platform: str = "cli") -> str:
        """对话入口"""
        self.state["turn"] = 0
        self.state["stop_reason"] = None
        self.state["recoveries"] = []
        try:
            return self._run_loop(user_input, platform)
        except Exception as e:
            logger.exception("内核异常")
            return f"❌ 内核异常: {e}"

    # ==================== 六层循环 ====================

    def _run_loop(self, user_input: str, platform: str) -> str:
        """主循环: L1→L2+L3→L4→L5→L6"""
        final = ""

        while self.state["turn"] < self.state["max_turns"]:
            self.state["turn"] += 1

            # L1: 感知
            context = self._perceive(user_input)

            # L2+L3: 理解+规划（一次模型调用）
            action = self._think(self._build_think_prompt(user_input, context))
            if "error" in action:
                return f"❌ 思考失败: {action['error']}"

            action_type, action_name, action_params, reply_text = self._parse_action(action)

            if action_type == "reply":
                final = reply_text
                break

            # L4: 执行工具
            tool_result = self._execute(action_name, action_params)

            # L5: 验证+修复
            if tool_result.startswith("❌") or tool_result.startswith("⚠️"):
                fix_action = self._think(self._build_fix_prompt(action_name, tool_result))
                if "error" not in fix_action:
                    ft, fn, fp, _ = self._parse_action(fix_action)
                    if ft == "tool":
                        tool_result = self._execute(fn, fp)
                        if not tool_result.startswith("❌"):
                            self.memory.learn("auto_fix", action_name, f"{fn}修复成功")

            if tool_result.startswith("❌"):
                return f"❌ {action_name} 执行失败: {tool_result}"

            # 润色回复
            respond = self._think(self._build_respond_prompt(user_input, action_name, tool_result))
            if "error" not in respond:
                rt, _, _, rtext = self._parse_action(respond)
                final = rtext if rt == "reply" and rtext else tool_result
            else:
                final = tool_result
            break

        # L6: 学习
        self._learn(user_input, final)
        return final

    # ==================== L1: 感知 ====================

    def _perceive(self, user_input: str) -> str:
        parts = []
        mem = self.memory.get_context()
        if mem:
            parts.append(mem)
        parts.append(f"[用户输入]\n{user_input}")
        return "\n".join(parts)

    # ==================== L2+L3: 理解+规划 ====================

    def _build_think_prompt(self, user_input: str, context: str) -> list[dict]:
        tools_desc = self.tool_descriptions
        system = f"""你是一个通用的AI助手，可以通过工具完成各种任务。

【可用工具】
{tools_desc}

【输出格式】
如果需要用工具:
```json
{{"action": "tool", "name": "工具名", "params": {{...}}}}
```
如果直接回复:
```json
{{"action": "reply", "content": "回复内容"}}
```

注意: 只输出json，不要其他文字。"""
        return [
            {"role": "system", "content": system},
            {"role": "user", "content": f"{context}\n\n请分析并决定动作。"},
        ]

    def _think(self, messages: list[dict]) -> dict:
        """调用模型思考。子类可覆盖此方法来自定义模型调用逻辑"""
        # 默认实现：返回一个简单的回复动作
        # 实际使用时，子类应重写此方法，对接真实的 LLM
        return {"content": '{"action": "reply", "content": "思考模式已启动（需配置模型）"}'}

    def _parse_action(self, model_response: dict) -> tuple:
        content = model_response.get("content", "").strip()
        # 尝试提取 json
        m = re.search(r'```(?:json)?\s*(\{.*?\})\s*```', content, re.DOTALL)
        if not m:
            m = re.search(r'(\{[\s\S]*"action"[\s\S]*\})', content)
        if m:
            try:
                parsed = json.loads(m.group(1))
                if parsed.get("action") == "tool":
                    return ("tool", parsed.get("name", ""), parsed.get("params", {}), "")
                return ("reply", None, {}, parsed.get("content", content))
            except json.JSONDecodeError:
                pass
        return ("reply", None, {}, content)

    # ==================== L4: 执行 ====================

    def _execute(self, name: str, params: dict | None = None) -> str:
        if not name:
            return "❌ 工具名称为空"
        return self.plugins.execute(name, params)

    # ==================== L5: 验证 ====================

    def _build_fix_prompt(self, tool_name: str, error_msg: str) -> list[dict]:
        return [
            {"role": "system",
             "content": f"工具 {tool_name} 出错，请决定如何修复。可用工具:\n{self.tool_descriptions}"},
            {"role": "user", "content": f"错误:\n{error_msg}\n\n输出修复动作json。"},
        ]

    # ==================== L6: 学习 ====================

    def _learn(self, user_input: str, response: str):
        self.memory.add_short("user", user_input, self.state["turn"])
        self.memory.add_short("assistant", response[:500], self.state["turn"])
        if "❌" in response or "失败" in response:
            self.memory.learn("failure_pattern", user_input[:50], f"反馈: {response[:100]}")
