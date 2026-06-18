"""
索引管理器
编排文档索引的增量更新和全量重建
"""
import os
import hashlib
import asyncio
import time
import logging
from config import KNOWLEDGE_BASE_DIR, CHUNK_SIZE, CHUNK_OVERLAP

logger = logging.getLogger(__name__)

# 并发锁，防止多个索引操作同时进行
_indexing_lock = asyncio.Lock()
_is_indexing = False


async def reindex_file(filename: str) -> dict:
    """
    增量索引单个文件（内容有变化才重建）

    Args:
        filename: 文件名（如 "苹果类.md"）

    Returns:
        {"status": "indexed" | "unchanged" | "error", "chunks": int, "message": str}
    """
    import database
    from services import chunker, vector_store

    filepath = os.path.join(KNOWLEDGE_BASE_DIR, filename)
    if not os.path.isfile(filepath):
        return {"status": "error", "chunks": 0, "message": f"文件不存在: {filename}"}

    # 读取文件内容
    try:
        with open(filepath, "r", encoding="utf-8") as f:
            content = f.read()
    except Exception as e:
        return {"status": "error", "chunks": 0, "message": f"读取文件失败: {e}"}

    # 检查内容是否变化
    content_hash = hashlib.md5(content.encode("utf-8")).hexdigest()
    existing_hash = database.get_knowledge_file_hash(filename)

    if existing_hash == content_hash:
        logger.info("文件 '%s' 内容未变化, 跳过索引", filename)
        return {"status": "unchanged", "chunks": 0, "message": "内容未变化"}

    # 删除旧索引并重建
    async with _indexing_lock:
        global _is_indexing
        _is_indexing = True
        try:
            await vector_store.delete_by_source(filename)
            chunks = chunker.chunk_markdown(content, filename, CHUNK_SIZE, CHUNK_OVERLAP)
            if chunks:
                await vector_store.add_documents(chunks)
            database.upsert_knowledge_file(filename, content_hash)
            logger.info("文件 '%s' 索引完成, %d 个块", filename, len(chunks))
            return {"status": "indexed", "chunks": len(chunks), "message": f"已索引 {len(chunks)} 个块"}
        except Exception as e:
            logger.error("索引文件 '%s' 失败: %s", filename, e)
            return {"status": "error", "chunks": 0, "message": str(e)}
        finally:
            _is_indexing = False


async def reindex_all() -> dict:
    """
    全量重建所有知识库文件的索引

    Returns:
        {"total_files": int, "total_chunks": int, "elapsed_seconds": float}
    """
    import database
    from services import chunker, vector_store

    global _is_indexing

    if _is_indexing:
        return {"total_files": 0, "total_chunks": 0, "elapsed_seconds": 0, "message": "索引正在进行中"}

    async with _indexing_lock:
        _is_indexing = True
        start_time = time.time()
        try:
            # 扫描所有 Markdown 文件
            if not os.path.isdir(KNOWLEDGE_BASE_DIR):
                logger.warning("知识库目录不存在: %s", KNOWLEDGE_BASE_DIR)
                return {"total_files": 0, "total_chunks": 0, "elapsed_seconds": 0}

            md_files = [f for f in os.listdir(KNOWLEDGE_BASE_DIR) if f.endswith(".md")]
            if not md_files:
                logger.info("知识库目录为空")
                return {"total_files": 0, "total_chunks": 0, "elapsed_seconds": 0}

            total_chunks = 0
            indexed_files = 0

            for filename in sorted(md_files):
                filepath = os.path.join(KNOWLEDGE_BASE_DIR, filename)
                try:
                    with open(filepath, "r", encoding="utf-8") as f:
                        content = f.read()
                except Exception as e:
                    logger.error("读取文件 '%s' 失败: %s", filename, e)
                    continue

                content_hash = hashlib.md5(content.encode("utf-8")).hexdigest()

                # 删除旧索引
                await vector_store.delete_by_source(filename)

                # 分块并索引
                chunks = chunker.chunk_markdown(content, filename, CHUNK_SIZE, CHUNK_OVERLAP)
                if chunks:
                    await vector_store.add_documents(chunks)
                    total_chunks += len(chunks)

                # 更新文件记录
                database.upsert_knowledge_file(filename, content_hash)
                indexed_files += 1
                logger.info("已索引 '%s': %d 个块", filename, len(chunks))

            elapsed = time.time() - start_time

            # 更新索引元数据
            database.set_index_metadata("total_chunks", str(total_chunks))
            database.set_index_metadata("last_build_time", str(int(time.time())))
            database.set_index_metadata("model_name", "bge-m3")
            database.set_index_metadata("files_indexed", str(indexed_files))

            logger.info("全量索引完成: %d 个文件, %d 个块, 耗时 %.1f 秒", indexed_files, total_chunks, elapsed)

            return {
                "total_files": indexed_files,
                "total_chunks": total_chunks,
                "elapsed_seconds": round(elapsed, 1),
            }
        finally:
            _is_indexing = False


async def get_index_status() -> dict:
    """获取索引状态信息"""
    import database
    from services.vector_store import get_collection_stats

    stats = await get_collection_stats()
    meta = database.get_all_index_metadata()

    return {
        "total_chunks": stats["total_chunks"],
        "source_files": stats["source_files"],
        "file_count": stats["file_count"],
        "last_build_time": meta.get("last_build_time", ""),
        "model_name": meta.get("model_name", ""),
        "is_indexing": _is_indexing,
    }
