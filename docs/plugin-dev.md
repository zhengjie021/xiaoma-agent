# 🔌 XiaoMa Agent — 插件开发指南

> 万能拔插 AI Agent 工具箱的核心就是插件系统。  
> 任何人都可以用几行 Python 给 Agent 增加新能力。

---

## 目录

1. [快速开始：5 分钟写一个插件](#1-快速开始5-分钟写一个插件)
2. [PluginBase 详解](#2-pluginbase-详解)
3. [ToolDef 参数定义](#3-tooldf-参数定义)
4. [插件生命周期](#4-插件生命周期)
5. [最佳实践](#5-最佳实践)
6. [高级：跨插件通信](#6-高级跨插件通信)
7. [发布你的插件](#7-发布你的插件)

---

## 1. 快速开始：5 分钟写一个插件

在 `plugins/` 目录下创建一个 Python 包：

```
plugins/my_tools/
└── __init__.py
```

```python
# plugins/my_tools/__init__.py
from xiaoma.plugin_base import PluginBase, ToolDef

class MyToolsPlugin(PluginBase):
    """我的专属工具集"""
    name = "my_tools"          # 插件唯一标识
    description = "我的自定义工具"  # 一句话描述
    version = "1.0"

    def get_tools(self):
        return [
            ToolDef(name="hello", description="打个招呼",
                    parameters={
                        "name": {
                            "type": "string",
                            "description": "你的名字（可选）"
                        }
                    }),
        ]

    def execute(self, name, params=None):
        if name == "hello":
            who = params.get("name", "世界") if params else "世界"
            return f"你好，{who}！我从插件来的 🤠"
        return f"❌ 未知工具: {name}"
```

启动后自动加载：

```bash
xiaoma info
# 输出:
#   工具: 19 个
#     - hello: 打个招呼
#   插件: ['my_tools', 'system', 'file', ...]
```

---

## 2. PluginBase 详解

### 必须实现的属性和方法

| 方法 | 返回值 | 说明 |
|:-----|:------:|:------|
| `name` | `str` | 插件唯一名称，全小写+下划线 |
| `description` | `str` | 插件描述（给用户和 AI 模型看的） |
| `version` | `str` | 语义化版本号 |
| `get_tools()` | `list[ToolDef]` | 返回此插件提供的所有工具定义 |
| `execute(name, params)` | `str` | 执行工具，返回文本结果 |

### 可选钩子

| 方法 | 触发时机 | 用途 |
|:-----|:---------|:------|
| `on_load()` | 插件被加载时 | 初始化资源、连接数据库、读取配置 |
| `on_unload()` | 插件被卸载时 | 释放资源、关闭连接 |

### 完整示例

```python
class DatabasePlugin(PluginBase):
    name = "database"
    description = "数据库查询工具"
    version = "1.0"

    def on_load(self):
        # 插件加载时连接数据库
        import sqlite3
        self.conn = sqlite3.connect("/path/to/db.sqlite")
        self.conn.row_factory = sqlite3.Row

    def get_tools(self):
        return [
            ToolDef(name="query_db", description="执行 SQL 查询",
                    parameters={
                        "sql": {
                            "type": "string",
                            "description": "SQL 查询语句"
                        }
                    }),
        ]

    def execute(self, name, params=None):
        if name == "query_db":
            sql = params.get("sql", "")
            try:
                cur = self.conn.execute(sql)
                rows = [dict(r) for r in cur.fetchmany(10)]
                return f"✅ 查询结果 ({len(rows)} 行):\n" + "\n".join(str(r) for r in rows)
            except Exception as e:
                return f"❌ 查询失败: {e}"
        return f"❌ 未知工具: {name}"

    def on_unload(self):
        self.conn.close()
```

---

## 3. ToolDef 参数定义

`ToolDef` 的 `parameters` 字段使用 **JSON Schema** 格式。

### 基础类型

```python
ToolDef(name="weather", description="查询天气",
        parameters={
            "city": {
                "type": "string",
                "description": "城市名，如：北京"
            },
            "days": {
                "type": "integer",
                "description": "预报天数（1-7）",
            }
        })
```

### 可选参数

不给默认值即为必填。要给默认值：

```python
ToolDef(name="search", description="搜索文件",
        parameters={
            "pattern": {"type": "string", "description": "搜索模式"},
            "path": {"type": "string", "description": "搜索路径（默认为当前目录）"},
        })
```

### 无参数工具

```python
ToolDef(name="ping", description="检查服务是否在线",
        parameters={})
```

### 参数类型对照

| JSON Schema 类型 | Python 类型 | 示例 |
|:-----------------|:-----------|:-----|
| `string` | `str` | `"北京"` |
| `integer` | `int` | `42` |
| `number` | `float` | `3.14` |
| `boolean` | `bool` | `true` |
| `array` | `list` | `["a","b"]` |
| `object` | `dict` | `{"key":"val"}` |

---

## 4. 插件生命周期

```
启动
  │
  ▼
PluginLoader.load_all()
  │
  ├─ 扫描 plugins/ 目录
  ├─ 找到 PluginBase 子类
  ├─ 实例化: plugin = MyPlugin()
  ├─ 调用: plugin.on_load()     ← 初始化资源
  └─ 注册: self._plugins[name] = plugin
  │
  ▼
运行时
  │
  ├─ execute(name, params)       ← 执行工具
  └─ 内核自动调用
  │
  ▼
PluginLoader.unload_all()
  │
  ├─ 调用: plugin.on_unload()   ← 释放资源
  └─ 从注册表中移除
```

---

## 5. 最佳实践

### ✅ 推荐的写法

**单一职责** — 一个插件只做一件事：

```python
# ✅ 好：图片处理一个插件，文本处理另一个插件
class ImageToolsPlugin(PluginBase): ...
class TextToolsPlugin(PluginBase): ...
```

**工具名全局唯一** — 不同插件的工具名不能重复：

```python
# ✅ 好：带插件前缀
class ImageToolsPlugin(PluginBase):
    def get_tools(self):
        return [ToolDef(name="image_resize"), ToolDef(name="image_compress")]

# ❌ 不要：跟内置插件的 disk_usage 重名
def get_tools(self):
    return [ToolDef(name="disk_usage")]  # 会覆盖内置的
```

**结果返回纯文本** — 不要返回 Python 对象或 JSON：

```python
# ✅ 好
return "✅ 文件已保存: /tmp/output.txt (1.2MB)"

# ❌ 不要
return {"status": "ok", "path": "/tmp/output.txt", "size": "1.2MB"}
```

**工具描述要清晰** — 模型靠描述来选工具：

```python
# ✅ 好：包含了使用场景
ToolDef(name="extract_zip", description="解压ZIP文件到指定目录，支持密码保护的文件")

# ❌ 差：太模糊
ToolDef(name="extract_zip", description="解压工具")
```

### ❌ 常见的坑

| 问题 | 表现 | 解决 |
|:-----|:-----|:------|
| 没加 `__init__.py` | 插件不加载 | 确保目录下有 `__init__.py` |
| `execute` 返回非字符串 | 内核报错 | 始终返回 `str` |
| 硬编码路径 | 换机器就崩 | 路径写在 `config.yaml` 或环境变量 |
| 工具名不加前缀 | 跟内置工具冲突 | 用插件名作前缀 |
| 耗时操作阻塞内核 | 对话卡住 | 短任务直接跑，长任务用异步 |

---

## 6. 高级：跨插件通信

插件之间可以通过 `self.kernel` 访问内核和共享状态：

```python
class LoggerPlugin(PluginBase):
    name = "logger"
    description = "日志记录"
    version = "1.0"
    kernel = None  # 由 PluginLoader 注入

    def get_tools(self):
        return [ToolDef(name="log", description="记录一条日志",
                        parameters={"msg": {"type": "string"}})]

    def execute(self, name, params=None):
        if name == "log":
            msg = params.get("msg", "")
            # 写长时记忆
            self.kernel.memory.set_long(f"log_{int(time.time())}", msg)
            return f"✅ 已记录: {msg}"
```

需要在加载时注入 kernel 引用：

```python
# 修改 plugin_loader.py 的 register 方法
def register(self, plugin):
    plugin.kernel = self.kernel  # 注入 kernel
    ...
```

---

## 7. 发布你的插件

### 分享方式

1. **PR 到主仓库** — 提交到 `plugins/` 目录
2. **独立 pip 包** — 发布到 PyPI，用户 `pip install` 后指定插件路径
3. **GitHub Gist** — 小型插件直接分享代码

### 插件检查清单

- [ ] 目录下有 `__init__.py`
- [ ] `name` 全局唯一
- [ ] 所有 `ToolDef` 的 `name` 不跟其他插件冲突
- [ ] 工具描述包含场景关键词
- [ ] `execute` 始终返回字符串
- [ ] 敏感信息（密码/Token）通过环境变量传入
- [ ] 耗时超过 10 秒的操作有超时保护

---

> 💡 写好了插件？欢迎提交 Pull Request！
