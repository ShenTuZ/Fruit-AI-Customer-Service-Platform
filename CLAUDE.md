# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Project Overview

AI 水果客服智能体（"果果"）— 基于 DeepSeek + PageIndex + Vue 3 的智能客服演示系统。前端 Vue 3，后端 Python FastAPI，通过 DeepSeek API 进行对话生成，使用 PageIndex 思路做知识库检索（演示版用关键词匹配模拟）。

## Commands

### Backend (必须先启动)
```bash
cd backend
pip install -r requirements.txt
cp .env.example .env   # 填入 DEEPSEEK_API_KEY
python app.py          # 启动在 http://localhost:8000，带 --reload 热更新
```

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
curl -X POST http://localhost:8000/api/chat -H "Content-Type: application/json" --data-raw '{"message":"hello","session_id":"test"}'
```

## Architecture

### 请求流程
```
浏览器 → Vite proxy (3000) → FastAPI (8000)
  → routers/chat.py 接收用户消息
  → services/pageindex_service.py 检索知识库（关键词匹配模拟 PageIndex 树推理）
  → prompt/templates.py 构造 Prompt（系统角色 + 知识库上下文 + 用户消息）
  → services/deepseek.py 调用 DeepSeek API（普通或流式 SSE）
  → 返回前端，Markdown 渲染 + 流式逐字显示
```

### Backend (`backend/`)
- **app.py** — FastAPI 入口，注册路由和 CORS。健康检查 `/api/health` 必须在静态文件挂载之前定义。
- **config.py** — 配置中心（环境变量 + 运行时可修改的 API Key）。`update_api_key()` 支持热更新。
- **routers/auth.py** — JWT 认证，`OAuth2PasswordBearer`，默认账号 `admin/admin123`。
- **routers/chat.py** — 聊天 API（`POST /api/chat` 非流式，`POST /api/chat/stream` 流式 SSE）。会话存储在内存 dict 中，有 MAX_SESSIONS=100 上限。
- **routers/admin.py** — 管理后台 API，所有接口需 JWT 认证（`Depends(get_current_user)`）。包含知识库 CRUD、配置管理、Prompt 编辑。
- **services/deepseek.py** — `chat_completion()` 非流式，`chat_completion_stream()` 流式生成器。流式超时 `read=300s`。
- **services/pageindex_service.py** — 知识库检索。演示版用关键词映射模拟 PageIndex 的树结构推理检索。`KNOWLEDGE_CONTENT` dict 存储所有知识库内容。真实部署时替换为 PageIndex SDK 调用。
- **prompt/templates.py** — `SYSTEM_PROMPT` 定义 AI 角色和输出格式（Markdown）。`build_rag_prompt()` / `build_multi_turn_prompt()` 构造消息列表。`SYSTEM_PROMPT` 支持运行时通过管理后台修改（`pt.SYSTEM_PROMPT = ...`）。
- **knowledge_base/*.md** — 水果知识库 Markdown 文件（7 个分类），供未来真实 PageIndex 索引使用。

### Frontend (`frontend/`)
- **Vite + Vue 3 + Element Plus + Pinia + vue-router**
- **vite.config.js** — 开发代理 `/api` → `localhost:8000`。
- **src/api/index.js** — axios 实例 + `sendMessageStream()` SSE 流式函数。请求拦截器自动带 JWT token，响应拦截器处理 401 跳转登录。
- **src/stores/user.js** — Pinia store，token 持久化到 localStorage。
- **src/router/index.js** — 路由守卫 `beforeEach` 检查 `meta.requiresAuth`。
- **views/CustomerChat.vue** — 客户聊天页。流式输出 + Markdown 渲染（`marked` 库）+ 推荐追问 + 时间戳 + 清空对话。
- **views/Admin*.vue / SystemSettings.vue / KnowledgeManage.vue / ChatHistory.vue** — 管理后台页面。

### 关键设计决策
- **后端 imports 使用相对路径**（`from config import ...`），必须 `cd backend` 后再运行 `python app.py`，从项目根目录运行会报 ModuleNotFoundError。
- **会话存储在内存**，重启丢失。演示用途足够，生产需换 Redis/DB。
- **Prompt 支持运行时修改**：`prompt.templates.SYSTEM_PROMPT` 是模块级变量，管理后台 PUT `/api/admin/prompt` 直接修改它。
- **流式输出用 SSE**（Server-Sent Events），前端用 `fetch` + `ReadableStream` 逐 chunk 读取，格式 `data: {"content":"..."}\n\n`。

## Environment Variables (backend/.env)

```
DEEPSEEK_API_KEY=sk-xxx    # 必填
SECRET_KEY=xxx             # JWT 密钥，可选
ADMIN_USERNAME=admin       # 管理员账号，可选
ADMIN_PASSWORD=admin123    # 管理员密码，可选
```

## Default Credentials

管理员后台: `admin` / `admin123`
