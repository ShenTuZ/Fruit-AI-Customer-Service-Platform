"""
ChromaDB 向量存储服务
管理文档向量的增删查改
"""
import os
import asyncio
import logging
import chromadb
from services.embedding_service import get_embedding, get_embeddings_batch

logger = logging.getLogger(__name__)

CHROMA_DB_DIR = os.path.join(os.path.dirname(os.path.dirname(__file__)), "chroma_db")
COLLECTION_NAME = "fruit_knowledge"

# 单例
_client = None
_collection = None


def get_chroma_client() -> chromadb.ClientAPI:
    """获取 ChromaDB 持久化客户端（单例）"""
    global _client
    if _client is None:
        os.makedirs(CHROMA_DB_DIR, exist_ok=True)
        _client = chromadb.PersistentClient(path=CHROMA_DB_DIR)
        logger.info("ChromaDB 初始化完成")
    return _client


def get_collection() -> chromadb.Collection:
    """获取知识库集合（单例）"""
    global _collection
    if _collection is None:
        client = get_chroma_client()
        _collection = client.get_or_create_collection(
            name=COLLECTION_NAME,
            metadata={"hnsw:space": "cosine"}  # 使用余弦相似度
        )
        logger.info("ChromaDB 集合 '%s' 就绪, 当前文档数: %d", COLLECTION_NAME, _collection.count())
    return _collection


async def add_documents(chunks: list[dict]):
    """
    批量添加文档块到向量库

    Args:
        chunks: [{"id": str, "text": str, "metadata": {"source_file": str, "section_title": str, "chunk_index": int}}]
    """
    if not chunks:
        return

    collection = get_collection()
    texts = [c["text"] for c in chunks]
    ids = [c["id"] for c in chunks]
    metadatas = [c["metadata"] for c in chunks]

    # 批量向量化
    logger.info("正在向量化 %d 个文档块...", len(texts))
    embeddings = await get_embeddings_batch(texts)
    logger.info("向量化完成, 维度: %d", len(embeddings[0]) if embeddings else 0)

    # 写入 ChromaDB（同步调用包装为异步）
    await asyncio.to_thread(
        _add_to_collection, collection, ids, embeddings, texts, metadatas
    )
    logger.info("已写入 %d 个文档块到 ChromaDB", len(chunks))


def _add_to_collection(collection, ids, embeddings, documents, metadatas):
    """同步写入 ChromaDB（在线程中执行）"""
    collection.upsert(
        ids=ids,
        embeddings=embeddings,
        documents=documents,
        metadatas=metadatas,
    )


async def search(query: str, top_k: int = 3) -> list[dict]:
    """
    向量检索

    Args:
        query: 查询文本
        top_k: 返回最相似的 K 个结果

    Returns:
        [{"id": str, "text": str, "score": float, "metadata": dict}]
    """
    collection = get_collection()

    # 检查集合是否为空
    count = await asyncio.to_thread(collection.count)
    if count == 0:
        logger.info("ChromaDB 集合为空, 跳过向量检索")
        return []

    # 向量化查询
    query_embedding = await get_embedding(query)

    # 检索
    results = await asyncio.to_thread(
        _query_collection, collection, query_embedding, top_k
    )

    # 整理结果
    items = []
    if results and results["ids"] and results["ids"][0]:
        for i in range(len(results["ids"][0])):
            items.append({
                "id": results["ids"][0][i],
                "text": results["documents"][0][i],
                "score": 1 - results["distances"][0][i],  # cosine distance -> similarity
                "metadata": results["metadatas"][0][i] if results["metadatas"] else {},
            })

    return items


def _query_collection(collection, query_embedding, top_k):
    """同步检索 ChromaDB（在线程中执行）"""
    return collection.query(
        query_embeddings=[query_embedding],
        n_results=top_k,
        include=["documents", "metadatas", "distances"]
    )


async def delete_by_source(filename: str):
    """删除指定来源文件的所有文档块"""
    collection = get_collection()

    # 查询该来源的所有文档
    results = await asyncio.to_thread(
        collection.get,
        where={"source_file": filename}
    )

    if results and results["ids"]:
        await asyncio.to_thread(collection.delete, ids=results["ids"])
        logger.info("已删除来源 '%s' 的 %d 个文档块", filename, len(results["ids"]))
    else:
        logger.info("来源 '%s' 无文档块可删除", filename)


async def get_collection_stats() -> dict:
    """获取向量库统计信息"""
    collection = get_collection()
    count = await asyncio.to_thread(collection.count)

    # 获取所有来源文件
    all_docs = await asyncio.to_thread(
        collection.get, include=["metadatas"]
    )
    source_files = set()
    if all_docs and all_docs["metadatas"]:
        for m in all_docs["metadatas"]:
            if m and "source_file" in m:
                source_files.add(m["source_file"])

    return {
        "total_chunks": count,
        "source_files": sorted(source_files),
        "file_count": len(source_files),
    }


async def rebuild_index():
    """全量重建索引"""
    from services.index_manager import reindex_all
    await reindex_all()
