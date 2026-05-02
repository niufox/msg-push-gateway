# 🚀 Message Push Gateway

> 统一管理钉钉、浙政钉、企业微信 Webhook 机器人的消息推送网关。  
> Unified webhook message push gateway for DingTalk, Zhejiang Gov DingTalk, and WeCom.

[![License](https://img.shields.io/badge/license-MIT-blue.svg)](LICENSE)
[![Python](https://img.shields.io/badge/python-3.9%2B-blue)](https://www.python.org/)
[![FastAPI](https://img.shields.io/badge/FastAPI-0.110%2B-green)](https://fastapi.tiangolo.com/)
[![PRs Welcome](https://img.shields.io/badge/PRs-welcome-brightgreen.svg)](https://makeapullrequest.com)

---

## 📖 简介 | Introduction

**Msg-Push-Gateway** 是一个轻量级的消息推送网关，通过统一的 API 管理多个平台的消息推送：

- 🔹 **钉钉** (DingTalk) — 支持 HMAC-SHA256 签名验证
- 🔹 **浙政钉** (Zhejiang Gov DingTalk) — 同钉钉协议
- 🔹 **企业微信** (WeCom) — 标准 Webhook 推送

### ✨ 功能特性

| 特性 | 说明 |
|------|------|
| 📊 **Web 管理页面** | Bootstrap 5 仪表盘，可视化 CRUD 管理机器人 |
| 🔌 **统一 API** | 单端点 `POST /api/send` 推送到任意平台 |
| 🛡️ **签名支持** | 钉钉/浙政钉 HMAC-SHA256 自动加签 |
| ⏱️ **频率限制** | 每个机器人独立配置每分钟推送上限 |
| 📋 **推送日志** | 完整记录推送历史，支持筛选查询 |
| 🐳 **Docker 部署** | 一键启动，数据持久化 |

---

## 🚀 快速开始 | Quick Start

### 方式一：Docker 部署（推荐）

```bash
git clone https://github.com/your-username/msg-push-gateway.git
cd msg-push-gateway
docker compose up -d
```

### 方式二：本地运行（推荐使用虚拟环境）

```bash
# 克隆仓库
git clone https://github.com/niufox/msg-push-gateway.git
cd msg-push-gateway

# 创建并激活虚拟环境
python3 -m venv venv
source venv/bin/activate        # Linux / macOS
# 或
# .\venv\Scripts\activate       # Windows

# 安装依赖
pip install -r requirements.txt

# 启动服务
python run.py
# 或
uvicorn app.main:app --host 0.0.0.0 --port 8765
```

> 💡 退出虚拟环境：`deactivate`

### 访问

- **Web 管理页面**: http://localhost:8765
- **API 健康检查**: http://localhost:8765/api/health

---

## 🔧 使用指南 | Usage

### 1. 添加机器人

通过 Web 页面 `http://localhost:8765/bots/new` 添加，需要配置：

| 字段 | 说明 |
|------|------|
| 名称 | 机器人唯一名称 |
| 平台 | dingtalk / zjgdingtalk / wecom |
| Webhook URL | 对应平台的 Webhook 地址 |
| 加签密钥 | 钉钉/浙政钉的安全签名密钥 |
| 频率限制 | 每分钟推送次数上限 |

### 2. 推送消息

```bash
# 查询可用机器人
curl http://your-server:8765/api/bots

# 推送文本消息
curl -X POST http://your-server:8765/api/send \
  -H "Content-Type: application/json" \
  -d '{
    "bot_id": "your-bot-uuid",
    "msg_type": "text",
    "content": "Hello World"
  }'

# 推送 Markdown 消息（钉钉支持标题）
curl -X POST http://your-server:8765/api/send \
  -H "Content-Type: application/json" \
  -d '{
    "bot_id": "your-bot-uuid",
    "msg_type": "markdown",
    "title": "告警通知",
    "content": "# 系统告警\n## CPU 使用率超过 90%\n- 时间：2024-01-01 12:00\n- 服务器：web-01"
  }'
```

### 3. API 参考

| 端点 | 方法 | 说明 |
|------|------|------|
| `/api/health` | GET | 健康检查 |
| `/api/bots` | GET | 列出已启用的机器人 |
| `/api/send` | POST | 推送消息 |

#### POST /api/send

```json
{
  "bot_id": "string (required)",
  "msg_type": "text | markdown (required)",
  "content": "string (required, max 10000)",
  "title": "string (optional, for markdown)"
}
```

#### 响应

```json
// 成功
{ "success": true, "message": "推送成功" }

// 失败
{ "detail": "推送失败: token is not exist" }

// 限流（HTTP 429）
{ "detail": "推送频率超限（每分钟限20次）" }
```

---

## 🐳 Docker 部署 | Docker Deployment

### 环境变量

| 变量 | 默认值 | 说明 |
|------|--------|------|
| `MSG_DB_PATH` | `/app/data/msg_gateway.db` | 数据库路径 |
| `TZ` | `Asia/Shanghai` | 容器时区 |

### 数据持久化

SQLite 数据库通过 volume 挂载到宿主机 `./data/` 目录，删除容器数据不丢失。

---

## 🏗️ 项目结构 | Project Structure

```
msg-push-gateway/
├── run.py                  # 启动入口
├── requirements.txt        # Python 依赖
├── Dockerfile              # Docker 构建文件
├── docker-compose.yml      # Docker Compose 配置
├── app/
│   ├── main.py             # FastAPI 主应用
│   ├── config.py           # 配置管理
│   ├── database.py         # 数据库初始化
│   ├── models/             # ORM 数据模型
│   │   ├── bot.py          # 机器人模型
│   │   └── log.py          # 推送日志模型
│   ├── routers/            # 路由
│   │   ├── admin.py        # Web 管理页面
│   │   └── api.py          # 外部推送 API
│   ├── services/           # 业务逻辑
│   │   ├── sender.py       # 统一消息发送
│   │   ├── dingtalk.py     # 钉钉签名与 Webhook
│   │   └── ratelimit.py    # 滑动窗口限流
│   ├── templates/          # Jinja2 模板
│   │   ├── base.html       # 母版页
│   │   ├── index.html      # 仪表盘
│   │   ├── bots.html       # 机器人列表
│   │   ├── bot_form.html   # 新增/编辑表单
│   │   └── logs.html       # 推送日志
│   └── static/
│       └── css/style.css   # 自定义样式
└── data/                   # 数据库持久化目录
```

---

## 🔗 与其他系统集成 | Integration

### Hermes Agent / OpenClaw 集成

在 Hermes skill 中直接调用：

```python
# 推送告警到钉钉
curl -X POST http://msg-gateway:8765/api/send \
  -H "Content-Type: application/json" \
  -d '{"bot_id":"xxx","msg_type":"markdown","content":"# 告警\n内容"}'
```

### CI/CD 集成

```yaml
# GitHub Actions 示例
- name: Send notification
  run: |
    curl -X POST ${{ secrets.MSG_GATEWAY_URL }}/api/send \
      -H "Content-Type: application/json" \
      -d '{
        "bot_id": "${{ secrets.BOT_ID }}",
        "msg_type": "markdown",
        "content": "部署完成 ✅"
      }'
```

---

## 📄 License

MIT License — see [LICENSE](LICENSE) for details.

---

## 🤝 贡献 | Contributing

PRs are welcome! If you have ideas for new platform support or improvements, feel free to open an issue or submit a PR.
