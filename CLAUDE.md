# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Project Overview

AI 水果客服智能体（"果果"）— 基于 DeepSeek + RAG + Vue 3 的智能客服系统。前端 Vue 3，后端 Python FastAPI，通过 DeepSeek API 进行对话生成，使用 Ollama bge-m3 + ChromaDB 做向量检索（RAG），降级时回退到关键词匹配。

## Commands

### Backend (必须先启动)
```bash
cd backend
pip install -r requirements.txt   # 含 chromadb、httpx、fastapi 等
cp .env.example .env   # 填入 DEEPSEEK_API_KEY、SECRET_KEY、ADMIN_PASSWORD
python app.py          # 启动在 http://localhost:8000，带 --reload 热更新
                       # 启动时自动初始化 SQLite + 检查 Ollama + 构建向量索引
```

**前置依赖**：Ollama 服务需运行且已拉取 bge-m3 模型（`ollama pull bge-m3`）

### Frontend
```bash
cd frontend
npm install
npm run dev            # 启动在 http://localhost:3000，代理 /api → localhost:8000
npm run build          # 构建产物到 dist/
```

### 测试接口
```bash
curl http://localhost:8000/api/health
curl -X POST http://localhost:8000/api/auth/login -d "username=admin&password=你的密码" -H "Content-Type: application/x-www-form-urlencoded"
curl -X POST http://localhost:8000/api/chat -H "Content-Type: application/json" --data-raw '{"message":"苹果","session_id":"test"}'
```

## Architecture

### 请求流程
```
浏览器 → Vite proxy (3000) / 直连 (8000) → FastAPI
  → routers/chat.py 接收用户消息（带输入长度校验）
  → services/pageindex_service.py 检索知识库
      ├── 优先：RAG 向量检索（Ollama bge-m3 Embedding → ChromaDB 相似度搜索）
      └── 降级：关键词匹配（Ollama 不可用或向量库为空时自动切换）
  → prompt/templates.py 构造 Prompt（系统角色 + 知识库上下文 + 来源标注 + 用户消息）
  → services/deepseek.py 调用 DeepSeek API（普通或流式 SSE，带防御性响应解析）
  → 返回前端，DOMPurify 消毒 + Markdown 渲染 + 流式逐字显示 + 引用来源标签
```

### Backend (`backend/`)
- **app.py** — FastAPI 入口。注册路由、CORS、SPA catch-all 路由。启动时初始化 SQLite、检查 Ollama、自动构建向量索引。
- **config.py** — 配置中心。含 Ollama/ChromaDB/RAG 参数。JWT Secret 未配置时自动生成随机密钥。
- **database.py** — SQLite 数据库（`data/app.db`）。存储会话、消息、知识库文件元数据、索引元数据。替代原内存 dict 持久化。
- **routers/auth.py** — JWT 认证，含 IP 级登录失败计数防暴力破解。
- **routers/chat.py** — 聊天 API（流式/非流式）。接入 RAG 检索 + SQLite 持久化。流式响应含 `metadata` 事件传递来源信息。
- **routers/admin.py** — 管理后台 API。含 RAG 管理端点（reindex/status/search-test/health/settings）。知识库 CRUD 自动触发后台重建索引。
- **services/embedding_service.py** — Ollama bge-m3 异步 Embedding 客户端。批量向量化（≤32条/批）、健康检查（30s 缓存）。
- **services/vector_store.py** — ChromaDB 集成。持久化存储 `chroma_db/`，余弦相似度检索。增删查统计。
- **services/chunker.py** — Markdown 感知分块器。按标题切分 → 段落切分 → 字符滑动窗口。确定性 ID 支持幂等更新。
- **services/index_manager.py** — 索引编排。增量更新（hash 比对）、全量重建、asyncio.Lock 防并发。
- **services/pageindex_service.py** — 知识库检索。`retrieve_knowledge_rag()` 优先 RAG 向量检索，Ollama 不可用时降级到 `retrieve_knowledge()` 关键词匹配。
- **services/deepseek.py** — DeepSeek API 客户端（不变）。
- **prompt/templates.py** — 系统 Prompt，含来源引用指令。
- **knowledge_base/*.md** — 水果知识库 Markdown 文件。

### Frontend (`frontend/`)
- **Vite + Vue 3 + Element Plus + Pinia + vue-router + DOMPurify + marked**
- **vite.config.js** — 开发代理 `/api` → `localhost:8000`。
- **src/api/index.js** — axios 实例 + `sendMessageStream()` SSE 流式函数（支持 `onMetadata` 回调接收 RAG 来源）。含 RAG 管理 API 函数。
- **src/stores/user.js** — Pinia store，token 持久化到 localStorage。
- **src/router/index.js** — 路由守卫。新增 `/admin/rag` → RagSettings.vue。
- **views/CustomerChat.vue** — 客户聊天页。流式输出 + DOMPurify + Markdown + 推荐追问 + **引用来源标签**。
- **views/AdminLogin.vue** — 登录页，不暴露默认凭证。
- **views/AdminDashboard.vue** — 仪表盘，含 RAG 状态卡片（向量索引数、Embedding 模型）。
- **views/KnowledgeManage.vue** — 知识库 CRUD 管理，每节含「重建索引」按钮。
- **views/ChatHistory.vue** — 对话记录，从 SQLite 读取。
- **views/SystemSettings.vue** — API Key 管理 + Prompt 编辑。
- **views/RagSettings.vue** — RAG 设置页。Ollama/ChromaDB 健康检查、参数调优、检索测试、索引管理。

### 关键设计决策
- **后端 imports 使用相对路径**（`from config import ...`），必须 `cd backend` 后再运行 `python app.py`，从项目根目录运行会报 ModuleNotFoundError。
- **RAG 检索 + 降级兜底**：优先用 Ollama bge-m3 + ChromaDB 做向量检索；Ollama 不可用或向量库为空时自动降级到关键词匹配，保证系统始终可用。
- **会话持久化**：SQLite 存储会话和消息（`data/app.db`），内存 dict 作为缓存层加速访问。
- **向量索引增量更新**：知识库 CRUD 后自动触发后台重建索引（基于文件 hash 比对，内容未变则跳过）。
- **文档分块策略**：先按 Markdown 标题切分保留语义边界，超长段落再按段落/句子/字符滑动窗口切分。确定性 ID 支持幂等更新。
- **Prompt 支持运行时修改**：`prompt.templates.SYSTEM_PROMPT` 是模块级变量，管理后台 PUT `/api/admin/prompt` 直接修改它。
- **流式输出用 SSE**，含 `metadata` 事件传递 RAG 来源信息，前端展示引用标签。
- **SPA 路由**：后端 catch-all `/{full_path:path}` 返回 `index.html`，由 Vue Router 接管前端路由。
- **安全措施**：DOMPurify 防 XSS、路径遍历防护、登录暴力破解锁定、CORS 白名单、JWT Secret 自动生成、错误信息不泄露内部细节。

## Environment Variables (backend/.env)

```
DEEPSEEK_API_KEY=sk-xxx              # 必填
SECRET_KEY=your-random-secret-key    # JWT 密钥，不填则自动生成（重启失效）
ADMIN_USERNAME=admin                 # 管理员账号，可选
ADMIN_PASSWORD=your-strong-password  # 管理员密码，务必修改
OLLAMA_URL=http://localhost:11434    # Ollama 服务地址，默认 localhost:11434
CHUNK_SIZE=500                       # RAG 分块大小（字符），默认 500
CHUNK_OVERLAP=100                    # 分块重叠（字符），默认 100
RAG_TOP_K=3                          # 检索返回结果数，默认 3
RAG_SIMILARITY_THRESHOLD=0.3         # 相似度阈值，默认 0.3
CORS_ORIGINS=http://localhost:3000   # CORS 白名单，逗号分隔
HOST=127.0.0.1                       # 绑定地址，默认 127.0.0.1
PORT=8000                            # 端口，默认 8000
```

## Access URLs

| 页面 | 地址 |
|------|------|
| 用户聊天 | http://localhost:8000/ |
| 管理后台 | http://localhost:8000/admin/login |
| RAG 设置 | http://localhost:8000/admin/rag |
| API 文档 | http://localhost:8000/docs |
| 健康检查 | http://localhost:8000/api/health |
