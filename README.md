<p align="center">
  <img src="https://raw.githubusercontent.com/zhengjie021/xiaoma-agent/master/assets/logo.svg" width="120" alt="XiaoMa Agent - 万能拔插AI Agent工具箱">
</p>

<h1 align="center">🐎 XiaoMa Agent</h1>
<p align="center">
  <strong>万能拔插 AI Agent 工具箱 · 六层内循环引擎 · 热插拔插件系统</strong><br>
  <em>轻量级 Python AI Agent 框架 · 可嵌入网站的前端聊天悬浮球 · 开源可商用</em>
</p>

<p align="center">
  <img src="https://img.shields.io/badge/license-MIT-blue.svg" alt="MIT License">
  <img src="https://img.shields.io/badge/python-3.10%2B-green.svg" alt="Python 3.10+">
  <img src="https://img.shields.io/badge/build-passing-brightgreen.svg" alt="Build">
  <img src="https://img.shields.io/github/stars/zhengjie021/xiaoma-agent?style=social" alt="Stars">
</p>

<p align="center">
  <a href="#-快速开始">快速开始</a> ·
  <a href="docs/plugin-dev.md">插件开发</a> ·
  <a href="docs/api.md">API文档</a> ·
  <a href="docs/deploy.md">部署指南</a> ·
  <a href="frontend/README.md">前端接入</a>
</p>

---

**XiaoMa Agent** 是一个**轻量级可插拔 AI Agent 框架**，配套**前端聊天悬浮球组件**。  
用它，你可以快速给自己的网站加上一个**智能聊天助手**，或者搭建自己的 **AI 代理系统**。

专为**中文开发者**设计，文档和代码注释全中文，零门槛上手。

> 🎯 **关键词**：AI Agent框架 · Python智能代理 · 聊天机器人开源 · 网站悬浮球 · 可插拔工具系统 · 六层内循环 · 轻量级AI助手 · 开源免费

---

## 🚀 快速开始

```bash
# 安装
pip install xiaoma-agent

# 启动 HTTP API 服务
xiaoma serve

# CLI 对话模式
xiaoma chat

# 查看已加载的插件和工具
xiaoma info
```

> 详细文档：[部署指南](docs/deploy.md) · [API 文档](docs/api.md) · [插件开发](docs/plugin-dev.md)

---

## 🧠 核心架构

### 六层内循环引擎

收到用户消息后，内核自动走完六层流程：

| 层级 | 名称 | 作用 |
|:----:|:-----|:------|
| L1 | 🔍 **感知** | 读取记忆 + 系统状态 |
| L2 | 💡 **理解** | 分析用户意图 |
| L3 | 📋 **规划** | 选工具 or 直接回复 |
| L4 | 🛠 **执行** | 调用模型 / 执行插件工具 |
| L5 | ✅ **验证** | 检查结果 + 自动修复错误 |
| L6 | 📝 **学习** | 更新短时/长时记忆 |

### 插件系统

每个插件提供一组工具，内核自动发现和加载：

```
plugins/
├── system/          → 5个工具（磁盘/内存/CPU/进程/运行时间）
├── file/            → 4个工具（读文件/搜索/遍历/查看大小）
├── web/             → 2个工具（HTTP请求/网页文本抓取）
├── dev/             → 3个工具（执行命令/运行代码/pip list）
└── memory_tools/    → 4个工具（读写记忆/查看对话历史）
```

> **共 5 个内置插件，18 个开箱即用的工具**

---

## 🔌 写一个插件有多简单？

```python
# plugins/my_tools/__init__.py
from xiaoma.plugin_base import PluginBase, ToolDef

class GreetingPlugin(PluginBase):
    name = "greeting"
    description = "打招呼工具"
    version = "1.0"

    def get_tools(self):
        return [
            ToolDef(name="hello", description="打个招呼",
                    parameters={"name": {"type": "string", "description": "你的名字"}}),
        ]

    def execute(self, name, params=None):
        if name == "hello":
            who = params.get("name", "世界") if params else "世界"
            return f"你好，{who}！我是 XiaoMa Agent 🤠"
```

> 📖 完整教程：[插件开发指南](docs/plugin-dev.md) · 代码示例：[examples/custom_plugin.py](examples/custom_plugin.py)

---

## 🟡 前端悬浮球组件

配套的**黄色聊天悬浮球**，一行代码嵌入你的网站：

```html
<script src="https://your-domain.com/js/xiaoma.js"></script>
<script>
Xiaoma.init({
  chatApi: '/chat',        // 后端 API 地址
  name: '小马',
  color: '#FFD93D',
  welcomeMessage: '你好呀~ 👋'
});
</script>
```

### 功能特性

| 特性 | 说明 |
|:-----|:------|
| 🎨 **可自定义** | 颜色、大小、位置、欢迎语全部可配 |
| 💬 **闲时气泡** | 用户没操作时自动弹出消息 |
| 📜 **滚动触发** | 滚动到指定位置弹出对话气泡 |
| 📱 **移动端适配** | 自动缩小尺寸，全屏体验 |
| 🔌 **独立组件** | 1260行纯 JS，无任何外部依赖 |

> 详细配置：[前端接入文档](frontend/README.md)

---

## 🌐 API 概览

| 端点 | 方法 | 说明 |
|:-----|:----:|:------|
| `/chat` | POST | 对话接口（前端悬浮球对接这个） |
| `/tool` | POST | 直接执行指定工具 |
| `/health` | GET | 健康检查 |
| `/tools` | GET | 获取所有工具列表 |
| `/stats` | GET | 统计信息 |

> 完整 API 文档：[docs/api.md](docs/api.md)

---

## 📖 详细文档

| 文档 | 说明 | 
|:-----|:------|
| 📘 [API 接口文档](docs/api.md) | 前后端通信协议，对接第三方系统 |
| 🔌 [插件开发指南](docs/plugin-dev.md) | 从入门到进阶，写插件的完整教程 |
| 🚀 [部署指南](docs/deploy.md) | Nginx/Docker/Systemd/HTTPS 全场景 |
| 🟡 [前端接入文档](frontend/README.md) | xiaoma.js 配置项和集成说明 |
| 🎨 [AI出图流水线](pipelines/kling-ai/README.md) | 可灵AI全自动生图系统（8个脚本） |

---

## 🏗 项目结构

```
xiaoma-agent/
├── xiaoma/                  # 🧠 后端 Agent 框架
│   ├── kernel.py            # 六层内循环引擎（核心）
│   ├── gateway.py           # HTTP API 服务
│   ├── plugin_base.py       # 插件基类（所有人都继承这个）
│   ├── plugin_loader.py     # 插件加载器（自动扫描目录）
│   ├── memory.py            # 短时/长时记忆系统
│   ├── config.py            # 配置管理器（YAML+环境变量）
│   └── main.py              # CLI 入口
├── frontend/                # 🟡 前端悬浮球组件
│   ├── xiaoma.js            # 1260 行独立 JS 组件
│   └── README.md            # 接入说明
├── plugins/                 # 🔌 内置示例插件（5个/18工具）
│   ├── system/              # 系统监控工具
│   ├── file/                # 文件操作工具
│   ├── web/                 # 网页抓取工具
│   ├── dev/                 # 开发工具
│   └── memory_tools/        # 记忆读写工具
├── docs/                    # 📖 详细文档
│   ├── api.md               # API 接口文档
│   ├── plugin-dev.md        # 插件开发指南
│   └── deploy.md            # 部署指南
├── examples/                # 示例代码
│   └── custom_plugin.py     # 自定义插件示例
├── tests/                   # 测试
└── ... 项目配置文件
```

---

## 🛠 自定义模型对接

默认内核支持自定义 LLM 对接，只需重写一个方法：

```python
from xiaoma import XiaoMaKernel

class MyKernel(XiaoMaKernel):
    def _think(self, messages):
        """对接你自己的 LLM API"""
        response = your_llm_client.chat(messages)
        return {"content": response}

# 启动
kernel = MyKernel()
kernel.chat("你好")
```

支持任何 OpenAI 兼容 API（DeepSeek / 智谱 / 通义千问 / Ollama 本地模型等）。

---

## 🤝 贡献指南

我们欢迎任何贡献！

1. **写插件** — 在 `plugins/` 下开发你的工具集
2. **提 Issue** — 发现 bug 或有新想法
3. **提交 PR** — 改进框架或文档

> 贡献指南：[CONTRIBUTING.md](CONTRIBUTING.md)（规划中）

---

## 📄 许可证

MIT License — 可以商用、修改、再发布，无需授权。

Copyright © 2026 [zhengjie021](https://github.com/zhengjie021)

---

<p align="center">
  <strong>⭐ 如果 XiaoMa Agent 对你有帮助，请给一个 Star！</strong><br>
  <sub>让更多开发者发现这个项目</sub>
</p>
