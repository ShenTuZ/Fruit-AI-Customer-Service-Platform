# 🍎 果果 - AI 水果客服智能体

基于 **DeepSeek + PageIndex + Vue 3** 的智能水果客服演示系统。

## 技术架构

```
┌─────────────────────────────────────────────────┐
│            Vue 3 + Element Plus 前端              │
│  ┌──────────────┐      ┌──────────────┐          │
│  │  客户聊天界面  │      │  管理员后台    │          │
│  └──────┬───────┘      └──────┬───────┘          │
└─────────┼─────────────────────┼──────────────────┘
          │ REST API            │ REST API
          ▼                     ▼
┌─────────────────────────────────────────────────┐
│              FastAPI 后端 (Python)                │
│  ┌─────────────────────────────────────────┐     │
│  │  PageIndex 检索引擎 (树结构推理检索)      │     │
│  └──────────────────┬──────────────────────┘     │
│                     ▼                            │
│              DeepSeek API (大模型)                │
└─────────────────────────────────────────────────┘
```

## 核心特性

- 🤖 **AI 智能问答** - 基于 DeepSeek 大模型的自然语言对话
- 📚 **知识库管理** - 水果产品信息的增删改查
- 🌳 **PageIndex 检索** - 无向量、基于推理的 RAG 检索技术
- 👥 **双端界面** - 客户聊天界面 + 管理员后台
- 💬 **多轮对话** - 支持上下文记忆的连续对话

## 快速开始

### 1. 启动后端

```bash
cd backend

# 安装依赖
pip install -r requirements.txt

# 配置 API Key
cp .env.example .env
# 编辑 .env 文件，填入 DEEPSEEK_API_KEY

# 启动服务
python app.py
```

后端运行在 http://localhost:8000

### 2. 启动前端

```bash
cd frontend

# 安装依赖
npm install

# 启动开发服务器
npm run dev
```

前端运行在 http://localhost:3000

### 3. 访问

- **客户聊天**: http://localhost:3000
- **管理员后台**: http://localhost:3000/admin
- **管理员账号**: 请在 `.env` 中配置 `ADMIN_PASSWORD`

## 目录结构

```
AI01/
├── backend/                    # Python 后端
│   ├── app.py                  # FastAPI 主程序
│   ├── config.py               # 配置文件
│   ├── requirements.txt        # Python 依赖
│   ├── routers/                # API 路由
│   │   ├── auth.py             # 认证路由
│   │   ├── chat.py             # 聊天路由
│   │   └── admin.py            # 管理后台路由
│   ├── services/               # 业务服务
│   │   ├── deepseek.py         # DeepSeek API 调用
│   │   └── pageindex_service.py # PageIndex 检索服务
│   ├── prompt/                 # Prompt 模板
│   │   └── templates.py
│   └── knowledge_base/         # 知识库文档
│       ├── 苹果类.md
│       ├── 柑橘类.md
│       └── ...
│
├── frontend/                   # Vue 3 前端
│   ├── src/
│   │   ├── views/              # 页面组件
│   │   │   ├── CustomerChat.vue    # 客户聊天
│   │   │   ├── AdminLogin.vue      # 管理员登录
│   │   │   ├── AdminDashboard.vue  # 仪表盘
│   │   │   ├── KnowledgeManage.vue # 知识库管理
│   │   │   └── ChatHistory.vue     # 对话记录
│   │   ├── api/                # API 请求
│   │   ├── router/             # 路由配置
│   │   └── stores/             # 状态管理
│   └── package.json
│
└── README.md
```

## PageIndex 检索原理

PageIndex 是一种**无向量、基于推理的 RAG** 技术：

1. **构建树索引** - 将知识库文档组织为树结构（类似目录）
2. **推理检索** - LLM 推理遍历树结构，找到最相关节点
3. **上下文注入** - 将检索到的内容注入 Prompt，生成回答

与传统 RAG 的区别：
| 特性 | 传统 RAG | PageIndex |
|------|---------|-----------|
| 索引方式 | 向量数据库 | 树结构索引 |
| 检索方式 | 相似度搜索 | LLM 推理 |
| 分块 | 需要切块 | 按自然章节 |
| 可解释性 | 低 | 高（可追溯） |

## API 接口

| 接口 | 方法 | 说明 |
|------|------|------|
| `/api/chat` | POST | 发送消息（非流式） |
| `/api/chat/stream` | POST | 发送消息（流式） |
| `/api/auth/login` | POST | 管理员登录 |
| `/api/admin/dashboard` | GET | 仪表盘数据 |
| `/api/admin/knowledge` | GET/POST | 知识库管理 |
| `/api/admin/tree` | GET | 获取 PageIndex 树结构 |
