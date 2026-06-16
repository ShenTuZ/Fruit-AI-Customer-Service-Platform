import json
import logging
import time
from fastapi import APIRouter, HTTPException
from fastapi.responses import StreamingResponse
from pydantic import BaseModel, field_validator
from services.deepseek import chat_completion, chat_completion_stream
from services.pageindex_service import retrieve_knowledge
from prompt.templates import build_rag_prompt, build_multi_turn_prompt

router = APIRouter(prefix="/api/chat", tags=["聊天"])
logger = logging.getLogger(__name__)

# 会话内存存储（演示用，最多保留100个会话）
MAX_SESSIONS = 100
MAX_MESSAGE_LENGTH = 2000
sessions: dict = {}
# 会话最后活跃时间（用于清理排序）
_session_last_active: dict[str, float] = {}


def _cleanup_sessions():
    """清理过多的会话，按最后活跃时间删除最旧的"""
    if len(sessions) > MAX_SESSIONS:
        # 按最后活跃时间排序，删除最旧的
        sorted_keys = sorted(_session_last_active.keys(), key=lambda k: _session_last_active[k])
        for key in sorted_keys[:len(sessions) - MAX_SESSIONS]:
            sessions.pop(key, None)
            _session_last_active.pop(key, None)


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


@router.post("", response_model=ChatResponse)
async def chat(request: ChatRequest):
    """普通聊天接口（非流式）"""
    try:
        # 1. 检索知识库
        knowledge_context = retrieve_knowledge(request.message)

        # 2. 获取会话历史
        history = sessions.get(request.session_id, [])

        # 3. 构造 Prompt
        if history:
            messages = build_multi_turn_prompt(knowledge_context, history, request.message)
        else:
            messages = build_rag_prompt(knowledge_context, request.message)

        # 4. 调用 DeepSeek
        reply = await chat_completion(messages)

        # 5. 更新会话历史
        if request.session_id not in sessions:
            sessions[request.session_id] = []
        sessions[request.session_id].append({"role": "user", "content": request.message})
        sessions[request.session_id].append({"role": "assistant", "content": reply})

        # 限制历史长度
        if len(sessions[request.session_id]) > 40:
            sessions[request.session_id] = sessions[request.session_id][-40:]

        # 更新活跃时间并清理
        _session_last_active[request.session_id] = time.time()
        _cleanup_sessions()

        return ChatResponse(
            reply=reply,
            knowledge_used=bool(knowledge_context),
            session_id=request.session_id,
        )
    except Exception as e:
        logger.exception("聊天出错: session=%s", request.session_id)
        raise HTTPException(status_code=500, detail="聊天服务暂时不可用，请稍后再试")


@router.post("/stream")
async def chat_stream(request: ChatRequest):
    """流式聊天接口"""
    try:
        # 1. 检索知识库
        knowledge_context = retrieve_knowledge(request.message)

        # 2. 获取会话历史
        history = sessions.get(request.session_id, [])

        # 3. 构造 Prompt
        if history:
            messages = build_multi_turn_prompt(knowledge_context, history, request.message)
        else:
            messages = build_rag_prompt(knowledge_context, request.message)

        # 4. 流式生成
        async def generate():
            full_reply = []
            async for chunk in chat_completion_stream(messages):
                full_reply.append(chunk)
                yield f"data: {json.dumps({'content': chunk}, ensure_ascii=False)}\n\n"

            # 更新会话历史
            if request.session_id not in sessions:
                sessions[request.session_id] = []
            sessions[request.session_id].append({"role": "user", "content": request.message})
            sessions[request.session_id].append({"role": "assistant", "content": "".join(full_reply)})

            _session_last_active[request.session_id] = time.time()
            _cleanup_sessions()
            yield "data: [DONE]\n\n"

        return StreamingResponse(generate(), media_type="text/event-stream")

    except Exception as e:
        logger.exception("流式聊天出错: session=%s", request.session_id)
        raise HTTPException(status_code=500, detail="聊天服务暂时不可用，请稍后再试")


@router.delete("/session/{session_id}")
async def clear_session(session_id: str):
    """清除会话历史"""
    sessions.pop(session_id, None)
    _session_last_active.pop(session_id, None)
    return {"message": "会话已清除"}


@router.get("/sessions")
async def list_sessions():
    """列出所有会话（仅返回数量，不暴露具体 ID）"""
    return {"total": len(sessions)}
