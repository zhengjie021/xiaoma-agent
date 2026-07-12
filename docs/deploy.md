# 🚀 XiaoMa Agent — 部署指南

> 从零开始部署 XiaoMa Agent 前后端，支持开发机、云服务器、Docker 三种场景。

---

## 目录

1. [环境要求](#1-环境要求)
2. [快速安装](#2-快速安装)
3. [配置说明](#3-配置说明)
4. [后端部署](#4-后端部署)
5. [前端集成](#5-前端集成)
6. [Nginx 反代](#6-nginx-反代)
7. [Docker 部署](#7-docker-部署)
8. [HTTPS 配置](#8-https-配置)
9. [性能调优](#9-性能调优)
10. [监控与日志](#10-监控与日志)

---

## 1. 环境要求

| 项目 | 最低 | 推荐 |
|:-----|:----:|:----:|
| Python | 3.10 | 3.11+ |
| 内存 | 128MB | 512MB+ |
| 磁盘 | 50MB | 200MB |
| 操作系统 | Linux / macOS | Ubuntu 22.04+ |

### 依赖

```bash
# 核心依赖（纯框架）
pip install pyyaml

# 如果用 LLM 模型（按需选装）
pip install openai            # OpenAI / DeepSeek / 兼容API
pip install openai-whisper    # 语音转文字（仅 dev 插件需要）
pip install requests          # web 插件需要
```

---

## 2. 快速安装

### 从 GitHub 安装

```bash
git clone https://github.com/zhengjie021/xiaoma-agent.git
cd xiaoma-agent
pip install -e .
```

### 一行启动

```bash
# 启动 HTTP API 服务（默认 8898 端口）
xiaoma serve

# CLI 对话模式
xiaoma chat

# 查看已加载的插件和工具
xiaoma info
```

---

## 3. 配置说明

### 配置文件 `xiaoma.yaml`

```yaml
name: "XiaoMa Agent"
version: "1.0.0"

loop:
  max_turns: 20                # 单次对话最大轮数
  compact_threshold: 3072      # 上下文压缩阈值

memory:
  short_max: 50                # 短时记忆条数上限
  long_max: 500                # 长时记忆条数上限

server:
  host: "0.0.0.0"
  port: 8898

logging:
  level: "INFO"                # DEBUG / INFO / WARNING / ERROR
```

### 环境变量 `.env`

```bash
# 模型配置（${VAR:default} 语法）
LOCAL_MODEL=qwen35-4b:latest
OLLAMA_URL=http://localhost:11434

# 备用 API 模型
FALLBACK_API_KEY=replace-with-your-api-key
FALLBACK_MODEL=gpt-4o-mini
FALLBACK_BASE_URL=https://api.openai.com/v1
```

### 配置加载顺序

1. 默认配置（代码内置）
2. `xiaoma.yaml` 文件（覆盖默认值）
3. 环境变量 `${VAR}` / `${VAR:default}`（最高优先级）

---

## 4. 后端部署

### 开发环境

```bash
xiaoma serve --port 8898
```

### 生产环境 — Systemd 服务

```ini
# /etc/systemd/system/xiaoma.service
[Unit]
Description=XiaoMa Agent
After=network.target

[Service]
Type=simple
User=www-data
WorkingDirectory=/opt/xiaoma-agent
ExecStart=/usr/local/bin/xiaoma serve
Restart=always
RestartSec=5

[Install]
WantedBy=multi-user.target
```

```bash
sudo systemctl daemon-reload
sudo systemctl enable --now xiaoma
```

### 生产环境 — PM2

```bash
npm install -g pm2
pm2 start "xiaoma serve" --name xiaoma
pm2 save
pm2 startup
```

---

## 5. 前端集成

### 直接引入（推荐）

把 `frontend/xiaoma.js` 放到你的静态资源目录：

```html
<script src="/js/xiaoma.js"></script>
<script>
Xiaoma.init({
  chatApi: '/api/chat',        // 指向你的后端
  name: '小马',
  color: '#FFD93D',
  welcomeMessage: '你好呀~ 👋'
});
</script>
```

### 通过 CDN

```html
<script src="https://cdn.jsdelivr.net/gh/zhengjie021/xiaoma-agent@v1.0/frontend/xiaoma.js"></script>
```

### 自定义样式

xiaoma.js 支持通过配置项自定义外观：

```javascript
Xiaoma.init({
  color: '#4CAF50',            // 改成绿色主题
  size: 100,                   // 更小的球
  position: 'left',            // 左侧显示
  idleMessages: [
    '需要帮忙吗？',
    '我在线~ 随时找我聊'
  ],
  scrollTriggers: [
    {selector: '#pricing', text: '对价格有疑问吗？'},
    {selector: '#footer', text: '感谢访问，有什么可以帮你的？'}
  ]
});
```

---

## 6. Nginx 反代

### 前后端同域名

```nginx
# /etc/nginx/sites-available/xiaoma
server {
    listen 80;
    server_name your-domain.com;

    # 前端静态文件
    location / {
        root /var/www/your-site;
        index index.html;
    }

    # 后端 API
    location /api/ {
        proxy_pass http://127.0.0.1:8898/;
        proxy_http_version 1.1;
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
        proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
        proxy_read_timeout 120s;
    }
}
```

### 前后端分离

```nginx
# API 子域名
server {
    listen 80;
    server_name api.your-domain.com;

    location / {
        proxy_pass http://127.0.0.1:8898;
        proxy_http_version 1.1;
        proxy_set_header Upgrade $http_upgrade;
        proxy_set_header Connection 'upgrade';
    }
}
```

前端配置：

```javascript
Xiaoma.init({
  chatApi: 'https://api.your-domain.com/chat'
});
```

---

## 7. Docker 部署

### 方式一：一行命令

```bash
docker run -d \
  --name xiaoma \
  -p 8898:8898 \
  -v ./plugins:/app/plugins \
  -v ./config.yaml:/app/xiaoma.yaml \
  -e FALLBACK_API_KEY=replace-with-your-api-key \
  zhengjie021/xiaoma-agent
```

### 方式二：Docker Compose

```yaml
# docker-compose.yml
version: '3.8'
services:
  xiaoma:
    image: zhengjie021/xiaoma-agent:latest
    ports:
      - "8898:8898"
    volumes:
      - ./plugins:/app/plugins
      - ./xiaoma.yaml:/app/xiaoma.yaml
      - xiaoma_data:/app/data
    environment:
      - FALLBACK_API_KEY=${FALLBACK_API_KEY}
    restart: unless-stopped

volumes:
  xiaoma_data:
```

### 方式三：自建镜像

```dockerfile
FROM python:3.11-slim

WORKDIR /app

# 安装依赖
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# 复制源码
COPY . .

# 安装项目
RUN pip install -e .

# 暴露端口
EXPOSE 8898

# 启动
CMD ["xiaoma", "serve"]
```

```bash
docker build -t xiaoma-agent .
```

---

## 8. HTTPS 配置

### 使用 Let's Encrypt

```bash
sudo apt install certbot python3-certbot-nginx
sudo certbot --nginx -d your-domain.com
```

### 手动配置 SSL

```nginx
server {
    listen 443 ssl http2;
    server_name your-domain.com;

    ssl_certificate /etc/letsencrypt/live/your-domain.com/fullchain.pem;
    ssl_certificate_key /etc/letsencrypt/live/your-domain.com/privkey.pem;
    ssl_protocols TLSv1.2 TLSv1.3;
    ssl_ciphers HIGH:!aNULL:!MD5;

    location /api/ {
        proxy_pass http://127.0.0.1:8898/;
    }
}

server {
    listen 80;
    server_name your-domain.com;
    return 301 https://$server_name$request_uri;
}
```

---

## 9. 性能调优

### 并发优化

```bash
# 使用 gunicorn 替代内置 HTTP 服务器
pip install gunicorn
gunicorn -w 4 -b 0.0.0.0:8898 "xiaoma.gateway:GatewayHandler.kernel"
```

### 内存优化

```yaml
# xiaoma.yaml
memory:
  short_max: 20     # 减少短时记忆
  long_max: 100     # 减少长时记忆
```

### 超时配置

```yaml
# xiaoma.yaml
loop:
  max_turns: 10                # 减少对话轮数
  compact_threshold: 2048      # 更早压缩上下文

models:
  local:
    timeout: 30                # 本地模型超时
  fallback:
    timeout: 15                # API 模型超时
```

---

## 10. 监控与日志

### 查看日志

```bash
# Systemd
journalctl -u xiaoma -f

# PM2
pm2 logs xiaoma

# Docker
docker logs -f xiaoma
```

### 健康检查 API

```bash
curl http://localhost:8898/health
# {"status": "ok", "name": "XiaoMa Agent", "version": "1.0.0"}
```

### 接入 Prometheus（可选）

```python
# 在 gateway.py 中加 metrics 端点
class GatewayHandler(BaseHTTPRequestHandler):
    def do_GET(self):
        if path == "/metrics":
            # 返回 Prometheus 格式指标
            ...
```

---

## 常见部署问题

| 问题 | 原因 | 解决 |
|:-----|:-----|:------|
| 端口被占用 | 8898 已被其他进程使用 | 换端口 `xiaoma serve --port 8900` |
| 502 Bad Gateway | Nginx 没连上后端 | 检查后端是否启动、端口是否正确 |
| 跨域报错 | 前后端不同域名 | Nginx 加 `add_header Access-Control-Allow-Origin *` |
| 模型超时 | 网络或模型响应慢 | 加大 `timeout` 配置 |
| 磁盘写满 | 日志/记忆文件增长 | 配 logrotate / 减小 `memory.long_max` |
