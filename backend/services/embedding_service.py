"""
Ollama Embedding 服务
通过 Ollama REST API 调用 bge-m3 模型进行文本向量化
"""
import os
import logging
import time
import httpx

logger = logging.getLogger(__name__)

OLLAMA_BASE_URL = os.getenv("OLLAMA_URL", "http://localhost:11434")
EMBEDDING_MODEL = "bge-m3"
BATCH_SIZE = 32  # 每批最多处理的文本数
REQUEST_TIMEOUT = 60.0  # 秒

# 健康检查缓存
_health_cache = {"ok": False, "checked_at": 0.0}
_HEALTH_CACHE_TTL = 30.0  # 秒


async def check_ollama_health() -> bool:
    """检查 Ollama 服务是否可用（结果缓存 30 秒）"""
    now = time.time()
    if now - _health_cache["checked_at"] < _HEALTH_CACHE_TTL:
        return _health_cache["ok"]

    try:
        async with httpx.AsyncClient(timeout=10.0) as client:
            resp = await client.get(f"{OLLAMA_BASE_URL}/api/tags")
            resp.raise_for_status()
            # 检查 bge-m3 模型是否可用
            models = resp.json().get("models", [])
            model_names = [m.get("name", "") for m in models]
            has_model = any(EMBEDDING_MODEL in name for name in model_names)
            _health_cache["ok"] = has_model
            _health_cache["checked_at"] = now
            if not has_model:
                logger.warning("Ollama 可用但未找到模型 %s", EMBEDDING_MODEL)
            return has_model
    except Exception as e:
        logger.warning("Ollama 健康检查失败: %s", e)
        _health_cache["ok"] = False
        _health_cache["checked_at"] = now
        return False


async def get_embedding(text: str) -> list[float]:
    """
    对单条文本进行向量化

    Args:
        text: 要向量化的文本

    Returns:
        1024 维浮点向量（bge-m3）

    Raises:
        ConnectionError: Ollama 服务不可用
        RuntimeError: 向量化失败
    """
    results = await get_embeddings_batch([text])
    return results[0]


async def get_embeddings_batch(texts: list[str]) -> list[list[float]]:
    """
    批量文本向量化

    Args:
        texts: 文本列表

    Returns:
        向量列表，与输入顺序一致

    Raises:
        ConnectionError: Ollama 服务不可用
        RuntimeError: 向量化失败
    """
    if not texts:
        return []

    all_embeddings = []

    # 分批处理
    for i in range(0, len(texts), BATCH_SIZE):
        batch = texts[i:i + BATCH_SIZE]
        batch_embeddings = await _call_embed_api(batch)
        all_embeddings.extend(batch_embeddings)

    return all_embeddings


async def _call_embed_api(texts: list[str]) -> list[list[float]]:
    """调用 Ollama /api/embed 接口"""
    payload = {
        "model": EMBEDDING_MODEL,
        "input": texts if len(texts) > 1 else texts[0],
    }

    try:
        async with httpx.AsyncClient(timeout=REQUEST_TIMEOUT) as client:
            resp = await client.post(f"{OLLAMA_BASE_URL}/api/embed", json=payload)
            resp.raise_for_status()
            data = resp.json()

            # Ollama 响应格式：
            # 单条: {"embedding": [0.1, 0.2, ...]}
            # 批量: {"embeddings": [[0.1, ...], [0.2, ...]]}
            if "embeddings" in data:
                embeddings = data["embeddings"]
            elif "embedding" in data:
                embeddings = [data["embedding"]]
            else:
                raise RuntimeError(f"Ollama 返回格式异常: {list(data.keys())}")

            # 验证维度
            for j, emb in enumerate(embeddings):
                if not emb or not isinstance(emb, list):
                    raise RuntimeError(f"第 {j} 条文本的向量化结果为空或格式错误")
                if len(emb) != 1024:
                    logger.warning("向量维度异常: 期望 1024, 实际 %d", len(emb))

            return embeddings

    except httpx.ConnectError:
        raise ConnectionError("无法连接 Ollama 服务，请确认 Ollama 已启动")
    except httpx.TimeoutException:
        raise RuntimeError("Ollama 向量化超时，请稍后重试")
    except httpx.HTTPStatusError as e:
        logger.error("Ollama API 错误: %s - %s", e.response.status_code, e.response.text)
        raise RuntimeError("Ollama 服务异常，请稍后重试")
