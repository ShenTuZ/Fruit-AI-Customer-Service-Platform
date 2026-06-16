# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Project Overview

AI 水果客服智能体（"果果"）— 基于 DeepSeek + PageIndex + Vue 3 的智能客服演示系统。前端 Vue 3，后端 Python FastAPI，通过 DeepSeek API 进行对话生成，使用 PageIndex 思路做知识库检索（演示版用关键词匹配 + 动态文件加载模拟）。

## Commands

### Backend (必须先启动)
```bash
cd backend
pip install -r requirements.txt
cp .env.example .env   # 填入 DEEPSEEK_API_KEY、SECRET_KEY、ADMIN_PASSWORD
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
curl -X POST http://localhost:8000/api/auth/login -d "username=admin&password=你的密码" -H "Content-Type: application/x-www-form-urlencoded"
curl -X POST http://localhost:8000/api/chat -H "Content-Type: application/json" --data-raw '{"message":"苹果","session_id":"test"}'
```

## Architecture

### 请求流程
```
浏览器 → Vite proxy (3000) / 直连 (8000) → FastAPI
  → routers/chat.py 接收用户消息（带输入长度校验）
  → services/pageindex_service.py 检索知识库（关键词匹配 + 动态文件扫描）
  → prompt/templates.py 构造 Prompt（系统角色 + 知识库上下文 + 用户消息）
  → services/deepseek.py 调用 DeepSeek API（普通或流式 SSE，带防御性响应解析）
  → 返回前端，DOMPurify 消毒 + Markdown 渲染 + 流式逐字显示
```

### Backend (`backend/`)
- **app.py** — FastAPI 入口。注册路由、CORS（从 `CORS_ORIGINS` 环境变量读取）、SPA catch-all 路由。健康检查 `/api/health` 含 API Key 状态。
- **config.py** — 配置中心。JWT Secret 未配置时自动生成随机密钥；弱密码启动时打印警告；默认绑定 `127.0.0.1`。
- **routers/auth.py** — JWT 认证，`OAuth2PasswordBearer`。含 IP 级登录失败计数防暴力破解（5 次锁定 5 分钟）。
- **routers/chat.py** — 聊天 API（`POST /api/chat` 非流式，`POST /api/chat/stream` 流式 SSE）。会话存储在内存 dict，MAX_SESSIONS=100，按最后活跃时间清理。消息长度限制 2000 字符。`GET /sessions` 仅返回数量不暴露 ID。
- **routers/admin.py** — 管理后台 API，所有接口需 JWT 认证。知识库 CRUD 含路径遍历防护（正则校验 + normpath）。对话记录从 `chat.sessions` 实时读取。Dashboard 统计真实会话/消息数。
- **services/deepseek.py** — `chat_completion()` / `chat_completion_stream()`。API Key 未配置时提前报错，响应解析含空 choices 防御。
- **services/pageindex_service.py** — 知识库检索。`KNOWLEDGE_CONTENT` 启动时从 `knowledge_base/*.md` 文件加载，与硬编码数据合并。检索逻辑：先走关键词映射，再动态匹配章节名和内容标题。
- **prompt/templates.py** — `SYSTEM_PROMPT` 定义 AI 角色和输出格式（Markdown）。`build_rag_prompt()` / `build_multi_turn_prompt()` 构造消息列表。`SYSTEM_PROMPT` 支持运行时通过管理后台修改。
- **knowledge_base/*.md** — 水果知识库 Markdown 文件，通过管理后台新增的章节会保存为 `.md` 文件并持久化。

### Frontend (`frontend/`)
- **Vite + Vue 3 + Element Plus + Pinia + vue-router + DOMPurify + marked**
- **vite.config.js** — 开发代理 `/api` → `localhost:8000`。
- **src/api/index.js** — axios 实例 + `sendMessageStream()` SSE 流式函数。请求拦截器自动带 JWT token 并检查过期，响应拦截器处理 401 跳转登录（避免登录页死循环）。SSE 流也带 Authorization header。
- **src/stores/user.js** — Pinia store，token 持久化到 localStorage。
- **src/router/index.js** — 路由守卫 `beforeEach` 检查 `meta.requiresAuth`。
- **views/CustomerChat.vue** — 客户聊天页。流式输出 + DOMPurify 消毒 + Markdown 渲染 + 推荐追问 + 时间戳 + 清空对话。管理员登录后显示「返回后台」按钮。
- **views/AdminLogin.vue** — 登录页，不暴露默认凭证。
- **views/AdminDashboard.vue** — 仪表盘，统计真实会话/消息数。
- **views/KnowledgeManage.vue** — 知识库 CRUD 管理。
- **views/ChatHistory.vue** — 对话记录，从真实聊天会话读取。
- **views/SystemSettings.vue** — API Key 管理 + Prompt 编辑。

### 关键设计决策
- **后端 imports 使用相对路径**（`from config import ...`），必须 `cd backend` 后再运行 `python app.py`，从项目根目录运行会报 ModuleNotFoundError。
- **会话存储在内存**，重启丢失。知识库文件持久化到 `knowledge_base/*.md`，重启后自动加载。
- **知识库动态加载**：启动时 `_load_knowledge_from_files()` 扫描 `knowledge_base/*.md`，与硬编码数据合并。管理后台新增的章节保存为文件，重启不丢失。
- **Prompt 支持运行时修改**：`prompt.templates.SYSTEM_PROMPT` 是模块级变量，管理后台 PUT `/api/admin/prompt` 直接修改它。
- **流式输出用 SSE**（Server-Sent Events），前端用 `fetch` + `ReadableStream` 逐 chunk 读取，格式 `data: {"content":"..."}\n\n`。
- **SPA 路由**：后端 catch-all `/{full_path:path}` 返回 `index.html`，由 Vue Router 接管前端路由。
- **安全措施**：DOMPurify 防 XSS、路径遍历防护、登录暴力破解锁定、CORS 白名单、JWT Secret 自动生成、错误信息不泄露内部细节。

## Environment Variables (backend/.env)

```
DEEPSEEK_API_KEY=sk-xxx              # 必填
SECRET_KEY=your-random-secret-key    # JWT 密钥，不填则自动生成（重启失效）
ADMIN_USERNAME=admin                 # 管理员账号，可选
ADMIN_PASSWORD=your-strong-password  # 管理员密码，务必修改
CORS_ORIGINS=http://localhost:3000   # CORS 白名单，逗号分隔
HOST=127.0.0.1                       # 绑定地址，默认 127.0.0.1
PORT=8000                            # 端口，默认 8000
```

## Access URLs

| 页面 | 地址 |
|------|------|
| 用户聊天 | http://localhost:8000/ |
| 管理后台 | http://localhost:8000/admin/login |
| API 文档 | http://localhost:8000/docs |
| 健康检查 | http://localhost:8000/api/health |
