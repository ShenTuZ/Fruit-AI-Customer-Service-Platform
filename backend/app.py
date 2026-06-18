"""
水果客服智能体 - 后端服务
基于 FastAPI + DeepSeek + PageIndex
"""
import logging
from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse
import os

from routers import chat, auth, admin
import database

# 配置日志
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
)
logger = logging.getLogger(__name__)

app = FastAPI(
    title="水果客服智能体 API",
    description="基于 DeepSeek + RAG 的 AI 水果客服系统",
    version="2.0.0",
)


@app.on_event("startup")
async def startup_event():
    """应用启动时初始化数据库和向量索引"""
    database.init_db()
    logger.info("SQLite 数据库初始化完成")

    # 检查 Ollama 状态
    from services.embedding_service import check_ollama_health
    ollama_ok = await check_ollama_health()
    if ollama_ok:
        logger.info("Ollama 服务可用 (bge-m3)")
        # 启动时检查向量索引，如果为空则自动构建
        from services.vector_store import get_collection_stats
        stats = await get_collection_stats()
        if stats["total_chunks"] == 0:
            logger.info("向量索引为空, 将在后台自动构建...")
            import asyncio
            asyncio.create_task(_auto_build_index())
        else:
            logger.info("向量索引就绪: %d 个文档块, %d 个知识文件", stats["total_chunks"], stats["file_count"])
    else:
        logger.warning("Ollama 服务不可用, RAG 检索将降级为关键词匹配模式")


async def _auto_build_index():
    """后台自动构建向量索引"""
    try:
        from services.index_manager import reindex_all
        await reindex_all()
        logger.info("自动构建向量索引完成")
    except Exception as e:
        logger.error("自动构建向量索引失败: %s", e)

# CORS 配置（开发环境允许 localhost，生产环境请指定具体域名）
ALLOWED_ORIGINS = os.getenv("CORS_ORIGINS", "http://localhost:3000,http://localhost:5173").split(",")

app.add_middleware(
    CORSMiddleware,
    allow_origins=ALLOWED_ORIGINS,
    allow_credentials=False,
    allow_methods=["GET", "POST", "PUT", "DELETE"],
    allow_headers=["Content-Type", "Authorization"],
)

# 健康检查（必须在静态文件挂载之前）
@app.get("/api/health")
async def health_check():
    return {
        "status": "ok",
        "service": "水果客服智能体",
    }


# 注册路由
app.include_router(auth.router)
app.include_router(chat.router)
app.include_router(admin.router)

# 静态文件服务（前端构建产物，必须放最后）
FRONTEND_DIST = os.path.join(os.path.dirname(__file__), "..", "frontend", "dist")
INDEX_HTML = os.path.join(FRONTEND_DIST, "index.html")

if os.path.exists(FRONTEND_DIST):
    # 静态资源（JS/CSS/图片等）
    app.mount("/assets", StaticFiles(directory=os.path.join(FRONTEND_DIST, "assets")), name="assets")

    # SPA catch-all：所有非 API 路由返回 index.html
    @app.get("/{full_path:path}")
    async def serve_spa(full_path: str):
        # 尝试返回 dist 中的同名文件（如 favicon.ico）
        file_path = os.path.join(FRONTEND_DIST, full_path)
        if full_path and os.path.isfile(file_path):
            return FileResponse(file_path)
        # 否则返回 index.html，由 Vue Router 接管路由
        return FileResponse(INDEX_HTML)


if __name__ == "__main__":
    import uvicorn
    from config import HOST, PORT
    uvicorn.run("app:app", host=HOST, port=PORT, reload=True)
