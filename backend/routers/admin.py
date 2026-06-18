import os
import re
import logging
from fastapi import APIRouter, Depends, HTTPException, BackgroundTasks, Query
from pydantic import BaseModel, field_validator
from routers.auth import get_current_user, UserInfo
from services.pageindex_service import get_tree_index, KNOWLEDGE_CONTENT
from config import KNOWLEDGE_BASE_DIR, DEEPSEEK_MODEL

router = APIRouter(prefix="/api/admin", tags=["管理后台"])
logger = logging.getLogger(__name__)

# 章节名校验：只允许中文、字母、数字、下划线
_SECTION_RE = re.compile(r"^[一-龥a-zA-Z0-9_]+$")


def _validate_section(section: str) -> str:
    """校验并清理章节名，防止路径遍历"""
    if not section or not _SECTION_RE.match(section):
        raise HTTPException(status_code=400, detail="章节名只能包含中文、字母、数字和下划线")
    # 确保解析后的路径仍在知识库目录内
    resolved = os.path.normpath(os.path.join(KNOWLEDGE_BASE_DIR, f"{section}.md"))
    if not resolved.startswith(os.path.normpath(KNOWLEDGE_BASE_DIR)):
        raise HTTPException(status_code=400, detail="非法的章节名")
    return section


class KnowledgeItem(BaseModel):
    section: str
    content: str

    @field_validator("section")
    @classmethod
    def validate_section(cls, v: str) -> str:
        if not v or not _SECTION_RE.match(v):
            raise ValueError("章节名只能包含中文、字母、数字和下划线")
        return v


class ChatLog(BaseModel):
    session_id: str
    messages: list


class RagSettings(BaseModel):
    top_k: int | None = None
    chunk_size: int | None = None
    similarity_threshold: float | None = None


# ── 仪表盘 ──────────────────────────────────────────────

@router.get("/dashboard")
async def dashboard(current_user: UserInfo = Depends(get_current_user)):
    """仪表盘数据"""
    import database
    from services.index_manager import get_index_status

    rag_status = await get_index_status()
    session_count = database.get_session_count()
    message_count = database.get_message_count()

    return {
        "total_fruits": sum(len(v.split("### ")) - 1 for v in KNOWLEDGE_CONTENT.values() if "### " in v),
        "total_categories": len(KNOWLEDGE_CONTENT),
        "total_sessions": session_count,
        "total_messages": message_count,
        "knowledge_sections": list(KNOWLEDGE_CONTENT.keys()),
        "rag": {
            "total_chunks": rag_status["total_chunks"],
            "file_count": rag_status["file_count"],
            "model_name": rag_status["model_name"],
            "is_indexing": rag_status["is_indexing"],
        },
    }


# ── 知识库 CRUD ─────────────────────────────────────────

@router.get("/knowledge")
async def list_knowledge(current_user: UserInfo = Depends(get_current_user)):
    """获取知识库列表"""
    sections = []
    for section, content in KNOWLEDGE_CONTENT.items():
        fruit_count = content.count("### ") if "### " in content else 0
        sections.append({
            "section": section,
            "fruit_count": fruit_count,
            "content_length": len(content),
            "preview": content[:200] + "..." if len(content) > 200 else content,
        })
    return {"sections": sections}


@router.get("/knowledge/{section}")
async def get_knowledge_detail(section: str, current_user: UserInfo = Depends(get_current_user)):
    """获取知识库章节详情"""
    section = _validate_section(section)
    if section not in KNOWLEDGE_CONTENT:
        raise HTTPException(status_code=404, detail="章节不存在")
    return {
        "section": section,
        "content": KNOWLEDGE_CONTENT[section],
    }


@router.put("/knowledge/{section}")
async def update_knowledge(
    section: str,
    item: KnowledgeItem,
    background_tasks: BackgroundTasks,
    current_user: UserInfo = Depends(get_current_user),
):
    """更新知识库章节"""
    section = _validate_section(section)
    KNOWLEDGE_CONTENT[section] = item.content
    file_path = os.path.join(KNOWLEDGE_BASE_DIR, f"{section}.md")
    with open(file_path, "w", encoding="utf-8") as f:
        f.write(item.content)
    logger.info("管理员 %s 更新了知识库章节: %s", current_user.username, section)

    # 后台触发重建索引
    background_tasks.add_task(_reindex_section, f"{section}.md")

    return {"message": f"章节 '{section}' 已更新"}


@router.post("/knowledge")
async def add_knowledge(
    item: KnowledgeItem,
    background_tasks: BackgroundTasks,
    current_user: UserInfo = Depends(get_current_user),
):
    """新增知识库章节"""
    _validate_section(item.section)
    if item.section in KNOWLEDGE_CONTENT:
        raise HTTPException(status_code=400, detail="章节已存在")
    KNOWLEDGE_CONTENT[item.section] = item.content
    file_path = os.path.join(KNOWLEDGE_BASE_DIR, f"{item.section}.md")
    with open(file_path, "w", encoding="utf-8") as f:
        f.write(item.content)
    logger.info("管理员 %s 新增了知识库章节: %s", current_user.username, item.section)

    # 后台触发索引
    background_tasks.add_task(_reindex_section, f"{item.section}.md")

    return {"message": f"章节 '{item.section}' 已添加"}


@router.delete("/knowledge/{section}")
async def delete_knowledge(
    section: str,
    current_user: UserInfo = Depends(get_current_user),
):
    """删除知识库章节"""
    section = _validate_section(section)
    if section not in KNOWLEDGE_CONTENT:
        raise HTTPException(status_code=404, detail="章节不存在")
    del KNOWLEDGE_CONTENT[section]
    file_path = os.path.join(KNOWLEDGE_BASE_DIR, f"{section}.md")
    if os.path.exists(file_path):
        os.remove(file_path)
    logger.info("管理员 %s 删除了知识库章节: %s", current_user.username, section)

    # 删除向量索引中的对应文档
    try:
        from services.vector_store import delete_by_source
        await delete_by_source(f"{section}.md")
    except Exception as e:
        logger.warning("删除向量索引失败: %s", e)

    return {"message": f"章节 '{section}' 已删除"}


# ── RAG 管理 ────────────────────────────────────────────

@router.get("/rag/status")
async def rag_status(current_user: UserInfo = Depends(get_current_user)):
    """获取 RAG 索引状态"""
    from services.index_manager import get_index_status
    status = await get_index_status()
    return status


@router.get("/rag/health")
async def rag_health(current_user: UserInfo = Depends(get_current_user)):
    """检查 RAG 服务健康状态"""
    from services.embedding_service import check_ollama_health

    ollama_ok = await check_ollama_health()

    # 检查 ChromaDB
    chroma_ok = False
    try:
        from services.vector_store import get_collection_stats
        stats = await get_collection_stats()
        chroma_ok = True
    except Exception as e:
        logger.warning("ChromaDB 检查失败: %s", e)

    return {
        "ollama": {"status": "ok" if ollama_ok else "unavailable", "model": "bge-m3"},
        "chromadb": {"status": "ok" if chroma_ok else "unavailable"},
        "overall": "ok" if (ollama_ok and chroma_ok) else "degraded",
    }


@router.post("/rag/reindex")
async def rag_reindex_all(
    background_tasks: BackgroundTasks,
    current_user: UserInfo = Depends(get_current_user),
):
    """触发全量重建索引"""
    from services.index_manager import reindex_all, _is_indexing
    if _is_indexing:
        return {"message": "索引正在进行中，请稍后", "status": "running"}

    background_tasks.add_task(_reindex_all_task)
    return {"message": "全量重建索引已启动", "status": "started"}


@router.post("/rag/reindex/{section}")
async def rag_reindex_section(
    section: str,
    current_user: UserInfo = Depends(get_current_user),
):
    """重建单个章节的索引"""
    section = _validate_section(section)
    filename = f"{section}.md"
    result = await _reindex_section(filename)
    return result


@router.get("/rag/search-test")
async def rag_search_test(
    query: str = Query(..., min_length=1, description="测试查询"),
    top_k: int = Query(3, ge=1, le=10, description="返回结果数"),
    current_user: UserInfo = Depends(get_current_user),
):
    """RAG 检索测试（管理调试用）"""
    from services.vector_store import search

    try:
        results = await search(query, top_k)
        return {
            "query": query,
            "top_k": top_k,
            "results": results,
            "total": len(results),
        }
    except Exception as e:
        logger.error("RAG 搜索测试失败: %s", e)
        return {
            "query": query,
            "top_k": top_k,
            "results": [],
            "error": "检索服务暂时不可用",
        }


@router.put("/rag/settings")
async def update_rag_settings(
    settings: RagSettings,
    current_user: UserInfo = Depends(get_current_user),
):
    """更新 RAG 运行时配置"""
    import config
    import database

    updated = {}
    if settings.top_k is not None:
        config.RAG_TOP_K = settings.top_k
        database.set_index_metadata("rag_top_k", str(settings.top_k))
        updated["top_k"] = settings.top_k
    if settings.chunk_size is not None:
        config.CHUNK_SIZE = settings.chunk_size
        database.set_index_metadata("chunk_size", str(settings.chunk_size))
        updated["chunk_size"] = settings.chunk_size
    if settings.similarity_threshold is not None:
        config.RAG_SIMILARITY_THRESHOLD = settings.similarity_threshold
        database.set_index_metadata("rag_similarity_threshold", str(settings.similarity_threshold))
        updated["similarity_threshold"] = settings.similarity_threshold

    logger.info("管理员 %s 更新了 RAG 配置: %s", current_user.username, updated)
    return {"message": "RAG 配置已更新", "updated": updated}


# ── PageIndex 树结构 ────────────────────────────────────

@router.get("/tree")
async def get_tree(current_user: UserInfo = Depends(get_current_user)):
    """获取 PageIndex 树结构"""
    return get_tree_index()


# ── 对话记录 ────────────────────────────────────────────

@router.get("/chat-logs")
async def get_chat_logs(current_user: UserInfo = Depends(get_current_user)):
    """获取对话记录（从 SQLite 读取）"""
    import database
    logs = database.get_all_sessions_with_messages()
    return {"logs": logs}


# ── 系统配置 ────────────────────────────────────────────

@router.get("/config")
async def get_config(current_user: UserInfo = Depends(get_current_user)):
    """获取系统配置"""
    from config import DEEPSEEK_API_KEY
    return {
        "model": DEEPSEEK_MODEL,
        "api_key_set": bool(DEEPSEEK_API_KEY),
        "api_key_preview": "sk-****" if DEEPSEEK_API_KEY else "未设置",
    }


class ApiKeyUpdate(BaseModel):
    api_key: str


@router.put("/config/api-key")
async def update_api_key(item: ApiKeyUpdate, current_user: UserInfo = Depends(get_current_user)):
    """更新 DeepSeek API Key"""
    from config import update_api_key
    if not item.api_key.strip():
        raise HTTPException(status_code=400, detail="API Key 不能为空")
    update_api_key(item.api_key.strip())
    logger.info("管理员 %s 更新了 API Key", current_user.username)
    return {"message": "API Key 已更新", "api_key_preview": "sk-****"}


class PromptUpdate(BaseModel):
    prompt: str


@router.get("/prompt")
async def get_prompt(current_user: UserInfo = Depends(get_current_user)):
    """获取当前系统 Prompt"""
    from prompt.templates import SYSTEM_PROMPT
    return {"prompt": SYSTEM_PROMPT}


@router.put("/prompt")
async def update_prompt(item: PromptUpdate, current_user: UserInfo = Depends(get_current_user)):
    """更新系统 Prompt"""
    if not item.prompt.strip():
        raise HTTPException(status_code=400, detail="Prompt 不能为空")
    import prompt.templates as pt
    pt.SYSTEM_PROMPT = item.prompt.strip()
    logger.info("管理员 %s 更新了系统 Prompt", current_user.username)
    return {"message": "系统 Prompt 已更新"}


# ── 内部辅助函数 ────────────────────────────────────────

async def _reindex_section(filename: str) -> dict:
    """重建单个章节的索引"""
    from services.index_manager import reindex_file
    try:
        result = await reindex_file(filename)
        logger.info("章节 '%s' 索引结果: %s", filename, result)
        return result
    except Exception as e:
        logger.error("章节 '%s' 索引失败: %s", filename, e)
        return {"status": "error", "message": "索引重建失败，请稍后重试"}


async def _reindex_all_task():
    """后台全量重建索引任务"""
    from services.index_manager import reindex_all
    try:
        result = await reindex_all()
        logger.info("全量索引完成: %s", result)
    except Exception as e:
        logger.error("全量索引失败: %s", e)
