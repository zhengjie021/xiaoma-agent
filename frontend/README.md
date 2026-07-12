# 🟡 Xiaoma.js — 悬浮球聊天组件

一行代码给你的网站加上 AI 聊天悬浮球。

## 效果
- 右下角黄色悬浮球，点击展开聊天窗口
- 闲时自动弹出气泡消息
- 滚动到达指定位置触发对话气泡
- 全屏移动端适配

## 接入方式

```html
<script src="https://your-domain.com/js/xiaoma.js"></script>
<script>
Xiaoma.init({
  chatApi: 'https://your-api.com/chat',  // 后端 API 地址
  name: '小马',
  color: '#FFD93D',
  size: 125,
  welcomeMessage: '你好呀~ 👋',
  greetingText: '有什么我可以帮你的？',
  idleMessages: ['还在看？有问题随时问我~', '有什么想聊的吗？'],
  scrollTriggers: [
    {selector: '#contact', text: '需要帮助吗？'}
  ]
});
</script>
```

## 配置项

| 参数 | 类型 | 默认 | 说明 |
|:-----|:----:|:----:|:------|
| `chatApi` | string | `/api/xiaoma` | 后端聊天 API |
| `name` | string | `小马` | Bot 名称 |
| `color` | string | `#FFD93D` | 主题色 |
| `size` | number | `125` | 悬浮球大小(px) |
| `position` | string | `right` | `right` 右下角 / `left` 左下角 |
| `welcomeMessage` | string | `你好呀~` | 气泡欢迎语 |
| `greetingText` | string | `''` | 聊天窗口开场白 |
| `idleMessages` | array | `[...]` | 闲时气泡轮播 |
| `scrollTriggers` | array | `[]` | 滚动触发气泡 |

## 后端对接

后端 API 需要实现 `POST {chatApi}`，接收：

```json
{"message": "用户输入"}
```

返回：

```json
{"reply": "AI 回复内容"}
```

xiao-ma 后端默认就是这套协议（`xiaoma/gateway.py` 的 `POST /chat`）。
