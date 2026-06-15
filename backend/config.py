import os
from dotenv import load_dotenv

load_dotenv()

# DeepSeek API 配置（支持运行时修改）
DEEPSEEK_API_KEY = os.getenv("DEEPSEEK_API_KEY", "")
DEEPSEEK_BASE_URL = "https://api.deepseek.com/v1"
DEEPSEEK_MODEL = "deepseek-chat"

def update_api_key(new_key: str):
    """运行时更新 API Key"""
    global DEEPSEEK_API_KEY
    DEEPSEEK_API_KEY = new_key

# JWT 配置
SECRET_KEY = os.getenv("SECRET_KEY", "fruit-ai-secret-key-change-in-production")
ALGORITHM = "HS256"
ACCESS_TOKEN_EXPIRE_MINUTES = 60 * 24  # 24小时

# 管理员默认账号
ADMIN_USERNAME = os.getenv("ADMIN_USERNAME", "admin")
ADMIN_PASSWORD = os.getenv("ADMIN_PASSWORD", "admin123")

# PageIndex 配置
PAGEINDEX_WORKSPACE = os.path.join(os.path.dirname(__file__), "knowledge_base", "pageindex_trees")
KNOWLEDGE_BASE_DIR = os.path.join(os.path.dirname(__file__), "knowledge_base")

# 服务配置
HOST = "0.0.0.0"
PORT = 8000
