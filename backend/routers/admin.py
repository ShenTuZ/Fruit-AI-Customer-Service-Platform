import os
import re
import logging
from fastapi import APIRouter, Depends, HTTPException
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


# 模拟对话日志存储
chat_logs_store: list = []


@router.get("/dashboard")
async def dashboard(current_user: UserInfo = Depends(get_current_user)):
    """仪表盘数据"""
    from routers.chat import sessions
    total_messages = sum(len(msgs) for msgs in sessions.values())
    return {
        "total_fruits": sum(len(v.split("### ")) - 1 for v in KNOWLEDGE_CONTENT.values() if "### " in v),
        "total_categories": len(KNOWLEDGE_CONTENT),
        "total_sessions": len(sessions),
        "total_messages": total_messages,
        "knowledge_sections": list(KNOWLEDGE_CONTENT.keys()),
    }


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
async def update_knowledge(section: str, item: KnowledgeItem, current_user: UserInfo = Depends(get_current_user)):
    """更新知识库章节"""
    section = _validate_section(section)
    KNOWLEDGE_CONTENT[section] = item.content
    file_path = os.path.join(KNOWLEDGE_BASE_DIR, f"{section}.md")
    with open(file_path, "w", encoding="utf-8") as f:
        f.write(item.content)
    logger.info("管理员 %s 更新了知识库章节: %s", current_user.username, section)
    return {"message": f"章节 '{section}' 已更新"}


@router.post("/knowledge")
async def add_knowledge(item: KnowledgeItem, current_user: UserInfo = Depends(get_current_user)):
    """新增知识库章节"""
    _validate_section(item.section)
    if item.section in KNOWLEDGE_CONTENT:
        raise HTTPException(status_code=400, detail="章节已存在")
    KNOWLEDGE_CONTENT[item.section] = item.content
    file_path = os.path.join(KNOWLEDGE_BASE_DIR, f"{item.section}.md")
    with open(file_path, "w", encoding="utf-8") as f:
        f.write(item.content)
    logger.info("管理员 %s 新增了知识库章节: %s", current_user.username, item.section)
    return {"message": f"章节 '{item.section}' 已添加"}


@router.delete("/knowledge/{section}")
async def delete_knowledge(section: str, current_user: UserInfo = Depends(get_current_user)):
    """删除知识库章节"""
    section = _validate_section(section)
    if section not in KNOWLEDGE_CONTENT:
        raise HTTPException(status_code=404, detail="章节不存在")
    del KNOWLEDGE_CONTENT[section]
    file_path = os.path.join(KNOWLEDGE_BASE_DIR, f"{section}.md")
    if os.path.exists(file_path):
        os.remove(file_path)
    logger.info("管理员 %s 删除了知识库章节: %s", current_user.username, section)
    return {"message": f"章节 '{section}' 已删除"}


@router.get("/tree")
async def get_tree(current_user: UserInfo = Depends(get_current_user)):
    """获取 PageIndex 树结构"""
    return get_tree_index()


@router.get("/chat-logs")
async def get_chat_logs(current_user: UserInfo = Depends(get_current_user)):
    """获取对话记录（从真实聊天会话中读取）"""
    from routers.chat import sessions
    logs = []
    for session_id, messages in sessions.items():
        if messages:
            logs.append({
                "session_id": session_id,
                "messages": messages,
                "message_count": len(messages),
            })
    return {"logs": logs}


@router.post("/chat-logs")
async def save_chat_log(log: ChatLog, current_user: UserInfo = Depends(get_current_user)):
    """保存对话日志（兼容接口）"""
    chat_logs_store.append({
        "session_id": log.session_id,
        "messages": log.messages,
        "message_count": len(log.messages),
    })
    return {"message": "已保存"}


@router.get("/config")
async def get_config(current_user: UserInfo = Depends(get_current_user)):
    """获取系统配置"""
    from config import DEEPSEEK_API_KEY
    return {
        "model": DEEPSEEK_MODEL,
        "api_key_set": bool(DEEPSEEK_API_KEY),
        "api_key_preview": DEEPSEEK_API_KEY[:8] + "..." if DEEPSEEK_API_KEY else "未设置",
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
    return {"message": "API Key 已更新", "api_key_preview": item.api_key[:8] + "..."}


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
