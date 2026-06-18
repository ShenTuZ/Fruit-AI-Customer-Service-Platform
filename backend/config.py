import os
import logging
import secrets
from dotenv import load_dotenv

load_dotenv()

logger = logging.getLogger(__name__)

# DeepSeek API 配置（支持运行时修改）
DEEPSEEK_API_KEY = os.getenv("DEEPSEEK_API_KEY", "")
DEEPSEEK_BASE_URL = "https://api.deepseek.com/v1"
DEEPSEEK_MODEL = "deepseek-chat"

if not DEEPSEEK_API_KEY:
    logger.warning("DEEPSEEK_API_KEY 未设置，聊天功能将不可用")

def update_api_key(new_key: str):
    """运行时更新 API Key"""
    global DEEPSEEK_API_KEY
    DEEPSEEK_API_KEY = new_key

# JWT 配置
SECRET_KEY = os.getenv("SECRET_KEY", "")
if not SECRET_KEY or SECRET_KEY in ("", "change-this-to-a-random-string-at-least-32-chars"):
    SECRET_KEY = secrets.token_urlsafe(48)
    logger.warning("SECRET_KEY 未设置或使用默认值，已生成随机密钥（重启后失效，建议在 .env 中配置固定值）")

ALGORITHM = "HS256"
ACCESS_TOKEN_EXPIRE_MINUTES = 60 * 24  # 24小时

# 管理员默认账号
ADMIN_USERNAME = os.getenv("ADMIN_USERNAME", "admin")
ADMIN_PASSWORD = os.getenv("ADMIN_PASSWORD", "")

if not ADMIN_PASSWORD or ADMIN_PASSWORD in ("", "change-this-password", "admin123"):
    logger.warning("ADMIN_PASSWORD 使用弱密码或默认值，请在 .env 中设置强密码")

# PageIndex 配置
PAGEINDEX_WORKSPACE = os.path.join(os.path.dirname(__file__), "knowledge_base", "pageindex_trees")
KNOWLEDGE_BASE_DIR = os.path.join(os.path.dirname(__file__), "knowledge_base")

# Ollama 配置
OLLAMA_URL = os.getenv("OLLAMA_URL", "http://localhost:11434")

# ChromaDB 配置
CHROMA_DB_DIR = os.path.join(os.path.dirname(__file__), "chroma_db")

# RAG 配置
CHUNK_SIZE = int(os.getenv("CHUNK_SIZE", "500"))
CHUNK_OVERLAP = int(os.getenv("CHUNK_OVERLAP", "100"))
RAG_TOP_K = int(os.getenv("RAG_TOP_K", "3"))
RAG_SIMILARITY_THRESHOLD = float(os.getenv("RAG_SIMILARITY_THRESHOLD", "0.3"))

# 服务配置
HOST = os.getenv("HOST", "127.0.0.1")
PORT = int(os.getenv("PORT", "8000"))
