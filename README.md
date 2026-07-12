<p align="center">
  <img src="https://raw.githubusercontent.com/zhengjie021/xiaoma-agent/main/assets/logo.png" width="120" alt="XiaoMa Agent">
</p>

<h1 align="center">🐎 XiaoMa Agent</h1>
<p align="center">
  <strong>万能拔插 AI Agent 工具箱</strong><br>
  六层内循环引擎 + 热插拔插件系统
</p>

<p align="center">
  <img src="https://img.shields.io/badge/license-MIT-blue.svg" alt="MIT License">
  <img src="https://img.shields.io/badge/python-3.10%2B-green.svg" alt="Python 3.10+">
  <img src="https://img.shields.io/badge/status-alpha-orange.svg" alt="Status">
</p>

---

## 🚀 一行启动

```bash
pip install xiaoma-agent
xiaoma serve        # 启动 HTTP API 服务
xiaoma chat         # CLI 对话模式
xiaoma info         # 查看已加载的插件和工具
```

## 🧠 架构

```
收到消息 → 六层内循环
  L1 🔍 感知     - 读记忆+系统状态
  L2 💡 理解     - 分析用户意图  
  L3 📋 规划     - 选工具 or 直接回复
  L4 🛠 执行     - 调模型/跑工具
  L5 ✅ 验证     - 检查结果+自动修复
  L6 📝 学习     - 更新记忆
```

## 🔌 插件系统

写一个插件只需要 3 步：

```python
# plugins/my_tools.py
from xiaoma.plugin_base import PluginBase, ToolDef

class MyPlugin(PluginBase):
    name = "my_tools"
    description = "我的专属工具集"
    version = "1.0"

    def get_tools(self):
        return [
            ToolDef(name="hello", description="打个招呼",
                    parameters={"name": {"type": "string"}}),
        ]

    def execute(self, name, params=None):
        if name == "hello":
            return f"你好，{params.get('name', '世界')}！"
```

把文件丢进 `plugins/` 目录，重启即加载。详见 [`examples/custom_plugin.py`](examples/custom_plugin.py)。

## 📦 内置插件

| 插件 | 工具数 | 功能 |
|:-----|:------:|:-----|
| `system` | 5 | 磁盘/内存/CPU/进程/运行时间 |
| `file` | 4 | 读文件/搜索/遍历/查看大小 |
| `web` | 2 | HTTP 请求/网页文本抓取 |
| `dev` | 3 | 执行命令/运行代码/pip list |
| `memory_tools` | 4 | 读写记忆/查看对话历史 |

## 🌐 API

启动 `xiaoma serve` 后：

```bash
POST /chat     {"message": "你好"}    →  {"reply": "..."}
POST /tool     {"name": "disk_usage"}  →  文本结果
GET  /health                           →  健康检查
GET  /tools                            →  工具列表
GET  /stats                            →  统计信息
```

## 🟡 前端悬浮球

配套的前端聊天组件 — 一行代码给你的网站加上 AI 悬浮球：

```html
<script src="https://your-domain.com/js/xiaoma.js"></script>
<script>Xiaoma.init({ chatApi: '/chat', name: '小马' });</script>
```

详见 [`frontend/`](frontend/) 目录。

## 📁 项目结构

```
xiaoma-agent/
├── xiaoma/                  # 🧠 后端核心框架
│   ├── __init__.py
│   ├── main.py              # CLI 入口
│   ├── kernel.py            # 六层内循环引擎
│   ├── gateway.py           # HTTP 网关
│   ├── config.py            # 配置管理器
│   ├── memory.py            # 记忆系统
│   ├── plugin_base.py       # 插件基类
│   └── plugin_loader.py     # 插件加载器
├── frontend/                # 🟡 前端悬浮球聊天组件
│   ├── xiaoma.js            # 1260行独立组件
│   └── README.md            # 接入文档
├── plugins/                 # 后端示例插件包
│   ├── system/              # 系统工具
│   ├── file/                # 文件工具
│   ├── web/                 # 网页工具
│   ├── dev/                 # 开发工具
│   └── memory_tools/        # 记忆工具
├── examples/
│   └── custom_plugin.py     # 插件示例
├── tests/
├── README.md
├── LICENSE
├── requirements.txt
├── .env.example
└── pyproject.toml
```

## 🔧 自定义模型

默认内核使用简单的回复模式。对接真实 LLM 只需重写 `_think` 方法：

```python
class MyKernel(XiaoMaKernel):
    def _think(self, messages):
        # 调用你的 LLM API
        response = your_llm_client.chat(messages)
        return {"content": response}
```

## 🤝 贡献

1. Fork 本仓库
2. 在 `plugins/` 下写你的插件
3. 提交 Pull Request

## 📄 许可证

MIT License — 随便用，随便改，随便发。
