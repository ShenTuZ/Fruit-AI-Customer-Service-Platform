# 📝 更新日志

本项目遵循 [语义化版本](https://semver.org/lang/zh-CN/) 和 [Conventional Commits](https://www.conventionalcommits.org/) 规范。

---

## [2.0.0] - 2026-06-18

### ✨ 新功能

- **RAG 向量检索系统**
  - 集成 Ollama bge-m3 Embedding 模型
  - 集成 ChromaDB 向量数据库
  - 支持语义相似度搜索
  - 智能降级到关键词匹配

- **SQLite 数据库持久化**
  - 会话和消息持久化存储
  - 知识库文件元数据管理
  - 索引状态记录

- **RAG 管理后台**
  - 健康检查 (Ollama + ChromaDB)
  - 索引状态监控
  - 全量/增量重建索引
  - 检索测试工具
  - 参数调优 (Top-K、分块大小、相似度阈值)

- **流式 SSE 响应**
  - 实时逐字显示 (打字机效果)
  - metadata 事件传递 RAG 来源信息
  - 前端展示引用来源标签

- **文档分块器**
  - Markdown 感知分块
  - 按标题切分保留语义边界
  - 超长段落滑动窗口切分
  - 确定性 ID 支持幂等更新

### 🔒 安全修复

- **API 响应脱敏**
  - 移除 API Key 预览 (改为 `sk-****`)
  - 移除 Health Check 的 `api_key_configured` 字段
  - 异常响应改为通用错误信息

- **日志安全**
  - 移除数据库/ChromaDB 路径泄露
  - 移除登录失败日志中的用户名
  - 移除上游 API 响应详情

- **配置安全**
  - `.env.example` 移除默认弱密码
  - README 移除默认管理员密码
  - 前端 `console.error` 生产环境自动静默

### 📝 文档

- 新增 RAG 系统评估报告 (`docs/rag-evaluation-report.md`)
- 新增安全审计报告 (`docs/security-audit-report.md`)
- 完善 README 文档

### 🐛 修复

- 修复 `=0.5.0` 错误文件生成

---

## [1.0.0] - 2026-06-15

### ✨ 新功能

- **AI 智能问答**
  - DeepSeek API 集成
  - 多轮对话支持
  - 上下文记忆

- **知识库管理**
  - Markdown 格式知识库
  - CRUD 操作
  - 自动触发索引重建

- **PageIndex 检索**
  - 树结构索引
  - LLM 推理检索
  - 上下文注入

- **前端界面**
  - Vue 3 + Element Plus
  - 客户聊天界面
  - 管理员后台
  - 仪表盘统计

- **后端服务**
  - FastAPI 框架
  - RESTful API
  - JWT 认证
  - CORS 配置

- **安全特性**
  - DOMPurify XSS 防护
  - 路径遍历防护
  - 登录暴力破解锁定

---

## [0.1.0] - 2026-06-14

### 🎉 项目初始化

- 创建项目结构
- 基础框架搭建

---

## 版本说明

- **主版本号 (MAJOR)**: 不兼容的 API 变更
- **次版本号 (MINOR)**: 向后兼容的功能新增
- **修订号 (PATCH)**: 向后兼容的问题修复
