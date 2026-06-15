"""
水果客服智能体 - 后端服务
基于 FastAPI + DeepSeek + PageIndex
"""
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
import os

from routers import chat, auth, admin

app = FastAPI(
    title="水果客服智能体 API",
    description="基于 DeepSeek + PageIndex 的 AI 水果客服系统",
    version="1.0.0",
)

# CORS 配置（开发环境允许所有来源，生产环境请指定具体域名）
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=False,
    allow_methods=["*"],
    allow_headers=["*"],
)

# 健康检查（必须在静态文件挂载之前）
@app.get("/api/health")
async def health_check():
    return {"status": "ok", "service": "水果客服智能体"}


# 注册路由
app.include_router(auth.router)
app.include_router(chat.router)
app.include_router(admin.router)

# 静态文件服务（前端构建产物，必须放最后）
frontend_dist = os.path.join(os.path.dirname(__file__), "..", "frontend", "dist")
if os.path.exists(frontend_dist):
    app.mount("/", StaticFiles(directory=frontend_dist, html=True), name="static")


if __name__ == "__main__":
    import uvicorn
    uvicorn.run("app:app", host="0.0.0.0", port=8000, reload=True)
