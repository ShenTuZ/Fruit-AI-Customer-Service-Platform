# 🍎 果果 - AI 水果客服智能体

[![Python](https://img.shields.io/badge/Python-3.10+-blue.svg)](https://www.python.org/)
[![FastAPI](https://img.shields.io/badge/FastAPI-0.115-green.svg)](https://fastapi.tiangolo.com/)
[![Vue.js](https://img.shields.io/badge/Vue.js-3.5-brightgreen.svg)](https://vuejs.org/)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](LICENSE)

基于 **DeepSeek + RAG + Vue 3** 的智能水果客服演示系统，支持向量检索和关键词匹配双模式。

## ✨ 核心特性

- 🤖 **AI 智能问答** - 基于 DeepSeek 大模型的自然语言对话
- 🔍 **RAG 向量检索** - Ollama bge-m3 + ChromaDB 语义搜索
- 🔄 **智能降级** - 向量检索不可用时自动切换关键词匹配
- 📚 **知识库管理** - Markdown 格式水果知识库，支持 CRUD
- 🌊 **流式输出** - SSE 实时逐字显示，打字机效果
- 📊 **来源标注** - 回答时标注引用的知识来源
- 👥 **双端界面** - 客户聊天界面 + 管理员后台
- 💬 **多轮对话** - 支持上下文记忆的连续对话
- 🔒 **安全防护** - JWT 认证、XSS 防护、暴力破解锁定

## 📸 系统截图

### 用户对话界面

![用户对话界面](用户对话界面.png)

### 后台管理界面

![后台管理界面](后台管理界面.png)

## 🏗️ 技术架构

```
┌─────────────────────────────────────────────────────────────┐
│                    Vue 3 + Element Plus 前端                   │
│  ┌──────────────────┐          ┌──────────────────┐          │
│  │    客户聊天界面    │          │    管理员后台      │          │
│  │  (流式+来源标注)   │          │  (仪表盘+RAG管理)  │          │
│  └────────┬─────────┘          └────────┬─────────┘          │
└───────────┼─────────────────────────────┼────────────────────┘
            │ SSE / REST API              │ REST API
            ▼                             ▼
┌─────────────────────────────────────────────────────────────┐
│                      FastAPI 后端 (Python)                     │
│  ┌─────────────────────────────────────────────────────┐     │
│  │              RAG 检索引擎 (优先)                      │     │
│  │  Ollama bge-m3 Embedding → ChromaDB 向量相似度搜索    │     │
│  └─────────────────────────┬───────────────────────────┘     │
│                            │ 降级                             │
│  ┌─────────────────────────▼───────────────────────────┐     │
│  │           关键词匹配检索 (兜底)                       │     │
│  └─────────────────────────┬───────────────────────────┘     │
│                            ▼                                 │
│                   DeepSeek API (大模型)                       │
│  ┌─────────────────────────────────────────────────────┐     │
│  │              SQLite 数据库持久化                      │     │
│  │         (会话、消息、知识库元数据、索引状态)           │     │
│  └─────────────────────────────────────────────────────┘     │
└─────────────────────────────────────────────────────────────┘
```

## 📁 项目结构

```
Fruit-AI-Customer-Service-Platform/
├── backend/                          # Python 后端
│   ├── app.py                        # FastAPI 入口
│   ├── config.py                     # 配置中心
│   ├── database.py                   # SQLite 数据库
│   ├── requirements.txt              # Python 依赖
│   ├── routers/                      # API 路由
│   │   ├── auth.py                   # JWT 认证
│   │   ├── chat.py                   # 聊天 API (流式/非流式)
│   │   └── admin.py                  # 管理后台 API
│   ├── services/                     # 业务服务
│   │   ├── deepseek.py               # DeepSeek API 客户端
│   │   ├── embedding_service.py      # Ollama bge-m3 Embedding
│   │   ├── vector_store.py           # ChromaDB 向量存储
│   │   ├── chunker.py                # Markdown 分块器
│   │   ├── index_manager.py          # 索引编排
│   │   └── pageindex_service.py      # 知识库检索 (RAG + 降级)
│   ├── prompt/                       # Prompt 模板
│   │   └── templates.py
│   └── knowledge_base/               # 水果知识库
│       ├── 苹果类.md
│       ├── 柑橘类.md
│       ├── 热带水果.md
│       ├── 浆果类.md
│       ├── 瓜类水果.md
│       ├── 火龙果.md
│       ├── 水果保鲜指南.md
│       └── 常见问题FAQ.md
│
├── frontend/                         # Vue 3 前端
│   ├── src/
│   │   ├── views/                    # 页面组件
│   │   │   ├── CustomerChat.vue      # 客户聊天
│   │   │   ├── AdminLogin.vue        # 管理员登录
│   │   │   ├── AdminLayout.vue       # 后台布局
│   │   │   ├── AdminDashboard.vue    # 仪表盘
│   │   │   ├── KnowledgeManage.vue   # 知识库管理
│   │   │   ├── ChatHistory.vue       # 对话记录
│   │   │   ├── SystemSettings.vue    # 系统设置
│   │   │   └── RagSettings.vue       # RAG 设置
│   │   ├── api/                      # API 请求
│   │   ├── router/                   # 路由配置
│   │   ├── stores/                   # Pinia 状态管理
│   │   └── utils/                    # 工具函数
│   └── package.json
│
├── docs/                             # 项目文档
│   ├── rag-evaluation-report.md      # RAG 评估报告
│   └── security-audit-report.md      # 安全审计报告
│
└── README.md
```

## 🚀 快速开始

### 前置条件

- Python 3.10+
- Node.js 18+
- Ollama (用于 RAG 向量检索)

### 1. 安装 Ollama 并拉取模型

```bash
# 安装 Ollama (macOS/Linux)
curl -fsSL https://ollama.ai/install.sh | sh

# 拉取 bge-m3 Embedding 模型
ollama pull bge-m3
```

### 2. 启动后端

```bash
cd backend

# 安装依赖
pip install -r requirements.txt

# 配置环境变量
cp .env.example .env
# 编辑 .env 文件，填入必要配置

# 启动服务 (带热更新)
python app.py
```

后端运行在 http://localhost:8000

### 3. 启动前端

```bash
cd frontend

# 安装依赖
npm install

# 启动开发服务器
npm run dev
```

前端运行在 http://localhost:3000

### 4. 访问系统

| 页面 | 地址 | 说明 |
|------|------|------|
| 客户聊天 | http://localhost:3000 | 水果客服界面 |
| 管理后台 | http://localhost:3000/admin/login | 需要登录 |
| RAG 设置 | http://localhost:3000/admin/rag | 索引管理 |
| API 文档 | http://localhost:8000/docs | Swagger UI |
| 健康检查 | http://localhost:8000/api/health | 服务状态 |

## ⚙️ 环境变量配置

在 `backend/.env` 中配置：

```bash
# 必填 - DeepSeek API Key
DEEPSEEK_API_KEY=sk-xxxxxxxxxxxxxxxx

# 可选 - JWT 密钥 (不填则自动生成，重启失效)
SECRET_KEY=your-random-secret-key-at-least-32-chars

# 可选 - 管理员账号
ADMIN_USERNAME=admin
ADMIN_PASSWORD=your-strong-password

# 可选 - Ollama 服务地址 (默认 http://localhost:11434)
OLLAMA_URL=http://localhost:11434

# 可选 - RAG 参数
CHUNK_SIZE=500                    # 分块大小 (字符)
CHUNK_OVERLAP=100                 # 分块重叠 (字符)
RAG_TOP_K=3                       # 检索返回结果数
RAG_SIMILARITY_THRESHOLD=0.3      # 相似度阈值

# 可选 - CORS 白名单 (逗号分隔)
CORS_ORIGINS=http://localhost:3000

# 可选 - 服务绑定
HOST=127.0.0.1
PORT=8000
```

## 🔍 RAG 检索系统

### 工作原理

```
用户提问
    ↓
Ollama bge-m3 向量化
    ↓
ChromaDB 相似度搜索
    ↓
找到 Top-K 相关文档块
    ↓
注入 Prompt + DeepSeek 生成回答
```

### 降级机制

当 RAG 不可用时，系统自动降级：

1. **Ollama 服务不可用** → 关键词匹配
2. **ChromaDB 为空** → 关键词匹配
3. **向量化失败** → 关键词匹配

### 性能指标

| 指标 | 结果 |
|------|------|
| 命中率 | 100% (30/30) |
| MRR (平均倒数排名) | 0.982 |
| 平均检索延迟 | ~1.2s |

详见 [RAG 评估报告](docs/rag-evaluation-report.md)

## 🔒 安全特性

- **JWT 认证** - 管理后台需要登录
- **暴力破解防护** - 5 次失败锁定 5 分钟
- **XSS 防护** - DOMPurify 消毒用户输入
- **路径遍历防护** - 章节名校验
- **CORS 白名单** - 限制跨域来源
- **错误信息脱敏** - 生产环境不泄露内部细节

详见 [安全审计报告](docs/security-audit-report.md)

## 📡 API 接口

### 聊天接口

| 接口 | 方法 | 说明 |
|------|------|------|
| `/api/chat` | POST | 发送消息 (非流式) |
| `/api/chat/stream` | POST | 发送消息 (流式 SSE) |

### 认证接口

| 接口 | 方法 | 说明 |
|------|------|------|
| `/api/auth/login` | POST | 管理员登录 |
| `/api/auth/me` | GET | 获取当前用户 |

### 管理接口 (需要认证)

| 接口 | 方法 | 说明 |
|------|------|------|
| `/api/admin/dashboard` | GET | 仪表盘数据 |
| `/api/admin/knowledge` | GET/POST | 知识库列表/新增 |
| `/api/admin/knowledge/{section}` | GET/PUT/DELETE | 知识库章节 CRUD |
| `/api/admin/rag/status` | GET | RAG 索引状态 |
| `/api/admin/rag/health` | GET | RAG 健康检查 |
| `/api/admin/rag/reindex` | POST | 触发全量重建索引 |
| `/api/admin/rag/search-test` | GET | RAG 检索测试 |
| `/api/admin/rag/settings` | PUT | 更新 RAG 配置 |

### 测试接口

```bash
# 健康检查
curl http://localhost:8000/api/health

# 登录获取 Token
curl -X POST http://localhost:8000/api/auth/login \
  -d "username=admin&password=your-password" \
  -H "Content-Type: application/x-www-form-urlencoded"

# 发送聊天消息
curl -X POST http://localhost:8000/api/chat \
  -H "Content-Type: application/json" \
  -d '{"message":"苹果有什么营养","session_id":"test"}'
```

## 🛠️ 生产部署

### 构建前端

```bash
cd frontend
npm run build
```

### 使用 Nginx 反向代理

```nginx
server {
    listen 80;
    server_name your-domain.com;

    # 前端静态文件
    location / {
        root /path/to/frontend/dist;
        try_files $uri $uri/ /index.html;
    }

    # API 代理
    location /api {
        proxy_pass http://127.0.0.1:8000;
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
    }

    # SSE 流式响应配置
    location /api/chat/stream {
        proxy_pass http://127.0.0.1:8000;
        proxy_buffering off;
        proxy_cache off;
        proxy_set_header Connection '';
        proxy_http_version 1.1;
        chunked_transfer_encoding off;
    }
}
```

### Docker 部署 (参考)

```dockerfile
# 后端
FROM python:3.11-slim
WORKDIR /app
COPY backend/ .
RUN pip install -r requirements.txt
CMD ["python", "app.py"]

# 前端
FROM node:18-alpine AS builder
WORKDIR /app
COPY frontend/ .
RUN npm install && npm run build

FROM nginx:alpine
COPY --from=builder /app/dist /usr/share/nginx/html
```

## 🤝 贡献指南

1. Fork 本仓库
2. 创建特性分支 (`git checkout -b feature/amazing-feature`)
3. 提交更改 (`git commit -m 'feat: add amazing feature'`)
4. 推送到分支 (`git push origin feature/amazing-feature`)
5. 创建 Pull Request

### 提交规范

使用 [Conventional Commits](https://www.conventionalcommits.org/) 规范：

- `feat:` 新功能
- `fix:` Bug 修复
- `docs:` 文档更新
- `style:` 代码格式
- `refactor:` 重构
- `perf:` 性能优化
- `test:` 测试
- `chore:` 构建/工具

## 📝 更新日志

### v2.0.0 (2026-06-18)

- ✨ 新增 RAG 向量检索系统 (Ollama bge-m3 + ChromaDB)
- ✨ 新增 SQLite 数据库持久化
- ✨ 新增 RAG 管理后台 (健康检查、索引管理、检索测试)
- ✨ 新增流式 SSE 响应含来源标注
- 🔒 全面安全加固 (16 项风险修复)
- 📝 新增 RAG 评估报告和安全审计报告

### v1.0.0 (2026-06-15)

- 🎉 初始版本发布
- ✨ 基于 PageIndex 的 RAG 检索
- ✨ Vue 3 + Element Plus 前端
- ✨ FastAPI 后端
- ✨ DeepSeek API 集成

## 📄 许可证

本项目基于 [MIT License](LICENSE) 开源。

## 🙏 致谢

- [FastAPI](https://fastapi.tiangolo.com/) - 高性能 Python Web 框架
- [Vue.js](https://vuejs.org/) - 渐进式 JavaScript 框架
- [Element Plus](https://element-plus.org/) - Vue 3 UI 组件库
- [Ollama](https://ollama.ai/) - 本地大模型运行框架
- [ChromaDB](https://www.trychroma.com/) - AI 原生向量数据库
- [DeepSeek](https://platform.deepseek.com/) - AI 大模型服务

---

**🍎 果果** - 让水果客服更智能！
