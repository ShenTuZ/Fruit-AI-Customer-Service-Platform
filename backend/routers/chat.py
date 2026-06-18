import json
import logging
import time
from fastapi import APIRouter, HTTPException
from fastapi.responses import StreamingResponse
from pydantic import BaseModel, field_validator
from services.deepseek import chat_completion, chat_completion_stream
from services.pageindex_service import retrieve_knowledge_rag
from prompt.templates import build_rag_prompt, build_multi_turn_prompt
import database

router = APIRouter(prefix="/api/chat", tags=["聊天"])
logger = logging.getLogger(__name__)

# 会话内存缓存（加速访问，SQLite 为持久层）
MAX_SESSIONS = 100
MAX_MESSAGE_LENGTH = 2000
_sessions_cache: dict = {}
_session_last_active: dict[str, float] = {}


def _cleanup_sessions():
    """清理过多的会话，按最后活跃时间删除最旧的"""
    if len(_sessions_cache) > MAX_SESSIONS:
        sorted_keys = sorted(_session_last_active.keys(), key=lambda k: _session_last_active[k])
        for key in sorted_keys[:len(_sessions_cache) - MAX_SESSIONS]:
            _sessions_cache.pop(key, None)
            _session_last_active.pop(key, None)
            database.delete_session(key)


def _get_session_history(session_id: str) -> list[dict]:
    """获取会话历史（优先内存缓存，否则从 SQLite 加载）"""
    if session_id in _sessions_cache:
        return _sessions_cache[session_id]
    # 从 SQLite 加载
    history = database.get_session_messages(session_id, limit=40)
    if history:
        _sessions_cache[session_id] = history
    return history


def _append_message(session_id: str, role: str, content: str):
    """追加消息到内存缓存和 SQLite"""
    if session_id not in _sessions_cache:
        _sessions_cache[session_id] = []
    _sessions_cache[session_id].append({"role": role, "content": content})
    # 限制内存缓存长度
    if len(_sessions_cache[session_id]) > 40:
        _sessions_cache[session_id] = _sessions_cache[session_id][-40:]
    # 持久化到 SQLite
    database.add_message(session_id, role, content)
    _session_last_active[session_id] = time.time()
    _cleanup_sessions()


class ChatRequest(BaseModel):
    message: str
    session_id: str = "default"

    @field_validator("message")
    @classmethod
    def validate_message(cls, v: str) -> str:
        if not v.strip():
            raise ValueError("消息不能为空")
        if len(v) > MAX_MESSAGE_LENGTH:
            raise ValueError(f"消息长度不能超过 {MAX_MESSAGE_LENGTH} 字符")
        return v.strip()


class ChatResponse(BaseModel):
    reply: str
    knowledge_used: bool
    session_id: str
    sources: list[dict] = []


@router.post("", response_model=ChatResponse)
async def chat(request: ChatRequest):
    """普通聊天接口（非流式）"""
    try:
        # 1. RAG 检索知识库
        knowledge_context, sources = await retrieve_knowledge_rag(request.message)

        # 2. 获取会话历史
        history = _get_session_history(request.session_id)

        # 3. 构造 Prompt
        if history:
            messages = build_multi_turn_prompt(knowledge_context, history, request.message)
        else:
            messages = build_rag_prompt(knowledge_context, request.message)

        # 4. 调用 DeepSeek
        reply = await chat_completion(messages)

        # 5. 更新会话历史
        _append_message(request.session_id, "user", request.message)
        _append_message(request.session_id, "assistant", reply)

        return ChatResponse(
            reply=reply,
            knowledge_used=bool(knowledge_context),
            session_id=request.session_id,
            sources=sources,
        )
    except Exception as e:
        logger.exception("聊天出错: session=%s", request.session_id)
        raise HTTPException(status_code=500, detail="聊天服务暂时不可用，请稍后再试")


@router.post("/stream")
async def chat_stream(request: ChatRequest):
    """流式聊天接口"""
    try:
        # 1. RAG 检索知识库
        knowledge_context, sources = await retrieve_knowledge_rag(request.message)

        # 2. 获取会话历史
        history = _get_session_history(request.session_id)

        # 3. 构造 Prompt
        if history:
            messages = build_multi_turn_prompt(knowledge_context, history, request.message)
        else:
            messages = build_rag_prompt(knowledge_context, request.message)

        # 4. 流式生成
        async def generate():
            full_reply = []

            # 先发送检索来源（如有）
            if sources:
                yield f"data: {json.dumps({'type': 'metadata', 'sources': sources}, ensure_ascii=False)}\n\n"

            async for chunk in chat_completion_stream(messages):
                full_reply.append(chunk)
                yield f"data: {json.dumps({'content': chunk}, ensure_ascii=False)}\n\n"

            # 更新会话历史
            _append_message(request.session_id, "user", request.message)
            _append_message(request.session_id, "assistant", "".join(full_reply))

            yield "data: [DONE]\n\n"

        return StreamingResponse(generate(), media_type="text/event-stream")

    except Exception as e:
        logger.exception("流式聊天出错: session=%s", request.session_id)
        raise HTTPException(status_code=500, detail="聊天服务暂时不可用，请稍后再试")


@router.delete("/session/{session_id}")
async def clear_session(session_id: str):
    """清除会话历史"""
    _sessions_cache.pop(session_id, None)
    _session_last_active.pop(session_id, None)
    database.delete_session(session_id)
    return {"message": "会话已清除"}


@router.get("/sessions")
async def list_sessions():
    """列出所有会话（仅返回数量，不暴露具体 ID）"""
    count = database.get_session_count()
    return {"total": count}
