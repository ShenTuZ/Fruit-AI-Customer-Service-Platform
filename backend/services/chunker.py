"""
Markdown 感知文档分块器
按标题切分 → 段落切分 → 字符滑动窗口切分
"""
import re
import hashlib
import logging

logger = logging.getLogger(__name__)

# 标题正则：匹配 ## 和 ### 级别
HEADER_PATTERN = re.compile(r'^(#{2,3})\s+(.+)$', re.MULTILINE)


def chunk_markdown(
    content: str,
    source_file: str,
    chunk_size: int = 500,
    overlap: int = 100,
) -> list[dict]:
    """
    将 Markdown 文档切分为语义块

    Args:
        content: Markdown 文本内容
        source_file: 来源文件名（如 "苹果类.md"）
        chunk_size: 目标块大小（字符数）
        overlap: 块重叠字符数

    Returns:
        [{"id": str, "text": str, "metadata": {...}}]
    """
    if not content or not content.strip():
        return []

    # 第一步：按标题切分
    sections = _split_by_headers(content)

    # 第二步：对超长段落进一步切分
    chunks = []
    for section_title, section_text in sections:
        section_text = section_text.strip()
        if not section_text:
            continue

        if len(section_text) <= chunk_size:
            # 段落长度在限制内，直接作为一个 chunk
            chunks.append({
                "section_title": section_title,
                "text": section_text,
            })
        else:
            # 超长段落需要进一步切分
            sub_chunks = _split_long_section(section_text, chunk_size, overlap)
            for sub_text in sub_chunks:
                chunks.append({
                    "section_title": section_title,
                    "text": sub_text,
                })

    # 第三步：生成确定性 ID 和完整 metadata
    result = []
    section_counters = {}
    for i, chunk in enumerate(chunks):
        title = chunk["section_title"]
        if title not in section_counters:
            section_counters[title] = 0
        idx = section_counters[title]
        section_counters[title] += 1

        chunk_id = _make_id(source_file, title, idx)
        result.append({
            "id": chunk_id,
            "text": chunk["text"],
            "metadata": {
                "source_file": source_file,
                "section_title": title,
                "chunk_index": idx,
            }
        })

    logger.info("文件 '%s' 切分为 %d 个块", source_file, len(result))
    return result


def _split_by_headers(content: str) -> list[tuple[str, str]]:
    """
    按 ## 和 ### 标题切分文档

    Returns:
        [(section_title, section_text), ...]
    """
    sections = []
    matches = list(HEADER_PATTERN.finditer(content))

    if not matches:
        # 没有标题，整个文档作为一个段落
        return [("（无标题）", content)]

    # 处理标题前的内容（如果有）
    if matches[0].start() > 0:
        preamble = content[:matches[0].start()].strip()
        if preamble:
            sections.append(("（前言）", preamble))

    # 处理每个标题段落
    for i, match in enumerate(matches):
        title = match.group(2).strip()
        start = match.start()
        end = matches[i + 1].start() if i + 1 < len(matches) else len(content)
        section_text = content[start:end]
        sections.append((title, section_text))

    return sections


def _split_long_section(text: str, chunk_size: int, overlap: int) -> list[str]:
    """
    对超长段落进行切分：段落边界 → 句子边界 → 字符滑动窗口
    """
    # 优先按段落切分
    paragraphs = text.split('\n\n')
    if len(paragraphs) > 1:
        result = []
        current = ""
        for para in paragraphs:
            para = para.strip()
            if not para:
                continue
            if len(current) + len(para) + 2 <= chunk_size:
                current = f"{current}\n\n{para}" if current else para
            else:
                if current:
                    result.append(current)
                # 单个段落超长，进一步切分
                if len(para) > chunk_size:
                    result.extend(_split_by_chars(para, chunk_size, overlap))
                else:
                    current = para
                    continue
                current = ""
        if current:
            result.append(current)
        return result

    # 没有段落分隔，按句子切分
    sentences = re.split(r'(?<=[。！？.!?])\s*', text)
    if len(sentences) > 1:
        result = []
        current = ""
        for sent in sentences:
            sent = sent.strip()
            if not sent:
                continue
            if len(current) + len(sent) + 1 <= chunk_size:
                current = f"{current}{sent}" if current else sent
            else:
                if current:
                    result.append(current)
                if len(sent) > chunk_size:
                    result.extend(_split_by_chars(sent, chunk_size, overlap))
                else:
                    current = sent
                    continue
                current = ""
        if current:
            result.append(current)
        return result

    # 最后手段：字符滑动窗口
    return _split_by_chars(text, chunk_size, overlap)


def _split_by_chars(text: str, chunk_size: int, overlap: int) -> list[str]:
    """字符级滑动窗口切分"""
    chunks = []
    start = 0
    while start < len(text):
        end = start + chunk_size
        chunk = text[start:end]
        if chunk.strip():
            chunks.append(chunk.strip())
        start = end - overlap
        if start + chunk_size >= len(text):
            # 最后一块
            remaining = text[start:].strip()
            if remaining and remaining != chunk.strip():
                chunks.append(remaining)
            break
    return chunks


def _make_id(source_file: str, section_title: str, chunk_index: int) -> str:
    """生成确定性 chunk ID（基于内容位置，支持幂等更新）"""
    raw = f"{source_file}:{section_title}:{chunk_index}"
    return hashlib.md5(raw.encode("utf-8")).hexdigest()
