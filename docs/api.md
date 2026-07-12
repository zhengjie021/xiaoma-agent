# 🐎 XiaoMa Agent — API 接口文档

> 前后端通信协议，对接前端悬浮球或第三方系统

---

## 基础信息

| 项目 | 说明 |
|:-----|:------|
| 默认端口 | `8898` |
| 基础路径 | `http://localhost:8898` |
| 数据格式 | JSON |
| 字符编码 | UTF-8 |

---

## 1. POST /chat — 对话接口

前端发送用户消息，后端返回 AI 回复。

### 请求

```json
POST /chat
Content-Type: application/json

{
  "message": "今天服务器状态怎么样？"
}
```

| 字段 | 类型 | 必填 | 说明 |
|:-----|:----:|:----:|:------|
| `message` | string | ✅ | 用户输入文本 |
| `content` | string | ❌ | `message` 的别名，二选一 |

### 响应

```json
{
  "reply": "💾 磁盘: 12G/40G (30%)\n🧠 内存: 2.1G/4G (52%)\n⚡ CPU负载: 0.5/4核\n📋 进程数: 128",
  "turn": 3
}
```

| 字段 | 类型 | 说明 |
|:-----|:----:|:------|
| `reply` | string | AI 回复内容（纯文本） |
| `turn` | number | 当前对话轮数 |

### 错误响应

```json
{
  "error": "message required"
}
```

HTTP 状态码: `400` 参数错误 / `500` 服务端异常

### 前端对接示例

```html
<script>
async function sendMessage(text) {
  const resp = await fetch('/chat', {
    method: 'POST',
    headers: {'Content-Type': 'application/json'},
    body: JSON.stringify({message: text})
  });
  const data = await resp.json();
  return data.reply;
}
</script>
```

---

## 2. POST /tool — 执行工具

直接调用某个工具，不经过 AI 对话流程。

### 请求

```json
POST /tool
Content-Type: application/json

{
  "name": "disk_usage",
  "params": {}
}
```

| 字段 | 类型 | 必填 | 说明 |
|:-----|:----:|:----:|:------|
| `name` | string | ✅ | 工具名称（见 GET /tools） |
| `params` | object | ❌ | 工具参数 |

### 响应

```
💾 磁盘: 12G/40G (30%)
```

纯文本返回，无 JSON 包装。

---

## 3. GET /tools — 获取工具列表

查看当前加载了哪些工具。

### 响应

```json
{
  "tools": [
    {
      "name": "disk_usage",
      "description": "查看磁盘使用情况",
      "parameters": {}
    },
    {
      "name": "read_file",
      "description": "读取文件内容",
      "parameters": {
        "path": {"type": "string", "description": "文件路径"}
      }
    }
  ]
}
```

---

## 4. GET /health — 健康检查

### 响应

```json
{
  "status": "ok",
  "name": "XiaoMa Agent",
  "version": "1.0.0"
}
```

---

## 5. GET /stats — 统计信息

### 响应

```json
{
  "turn": 0,
  "tools": 18,
  "plugins": ["system", "file", "web", "dev", "memory_tools"]
}
```

| 字段 | 类型 | 说明 |
|:-----|:----:|:------|
| `turn` | number | 总对话轮数 |
| `tools` | number | 工具总数 |
| `plugins` | array | 已加载的插件列表 |

---

## 前端悬浮球对接协议

`POST /chat` 是前端 `xiaoma.js` 的默认对接接口。

```javascript
// xiaoma.js 初始化配置
Xiaoma.init({
  chatApi: '/chat',        // 指向 POST /chat
  name: '小马',
  color: '#FFD93D',
  welcomeMessage: '你好呀~ 👋'
});
```

> 详细配置项见 [`frontend/README.md`](../frontend/README.md)

---

## 部署建议

### Nginx 反代

```nginx
location /chat {
    proxy_pass http://127.0.0.1:8898/chat;
    proxy_http_version 1.1;
    proxy_set_header Host $host;
    proxy_set_header X-Real-IP $remote_addr;
    proxy_read_timeout 120s;
}

location /tool {
    proxy_pass http://127.0.0.1:8898/tool;
    proxy_http_version 1.1;
    proxy_set_header Host $host;
}
```

### Docker

```dockerfile
FROM python:3.11-slim
WORKDIR /app
COPY . .
RUN pip install -r requirements.txt
EXPOSE 8898
CMD ["xiaoma", "serve"]
```

---

## 常见问题

**Q: 返回中文乱码怎么办？**
A: 确保 HTTP 响应头包含 `Content-Type: application/json; charset=utf-8`，框架默认已设置。

**Q: 超时时间怎么调整？**
A: 在 `config.yaml` 中修改 `model.timeout`，或在 Nginx 层加大 `proxy_read_timeout`。

**Q: 如何添加自定义 API 端点？**
A: 继承 `GatewayHandler` 重写 `do_GET`/`do_POST`，或直接通过插件暴露工具。
