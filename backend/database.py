"""
SQLite 数据库初始化与操作助手
存储会话、消息、知识库文件元数据、索引元数据
"""
import sqlite3
import os
import time
import logging

logger = logging.getLogger(__name__)

DB_DIR = os.path.join(os.path.dirname(__file__), "data")
DB_PATH = os.path.join(DB_DIR, "app.db")


def get_connection() -> sqlite3.Connection:
    """获取数据库连接（开启 WAL 模式提升并发性能）"""
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA journal_mode=WAL")
    conn.execute("PRAGMA foreign_keys=ON")
    return conn


def init_db():
    """初始化数据库表结构（幂等，可重复调用）"""
    os.makedirs(DB_DIR, exist_ok=True)
    conn = get_connection()
    try:
        conn.executescript("""
            CREATE TABLE IF NOT EXISTS sessions (
                id TEXT PRIMARY KEY,
                created_at REAL NOT NULL,
                last_active REAL NOT NULL
            );

            CREATE TABLE IF NOT EXISTS messages (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                session_id TEXT NOT NULL,
                role TEXT NOT NULL,
                content TEXT NOT NULL,
                timestamp REAL NOT NULL,
                FOREIGN KEY (session_id) REFERENCES sessions(id) ON DELETE CASCADE
            );

            CREATE INDEX IF NOT EXISTS idx_messages_session ON messages(session_id);

            CREATE TABLE IF NOT EXISTS knowledge_files (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                filename TEXT UNIQUE NOT NULL,
                content_hash TEXT,
                last_indexed_at REAL
            );

            CREATE TABLE IF NOT EXISTS index_metadata (
                key TEXT PRIMARY KEY,
                value TEXT
            );
        """)
        conn.commit()
        logger.info("数据库初始化完成")
    finally:
        conn.close()


# ── 会话操作 ──────────────────────────────────────────────

def create_session(session_id: str):
    """创建新会话"""
    now = time.time()
    conn = get_connection()
    try:
        conn.execute(
            "INSERT OR IGNORE INTO sessions (id, created_at, last_active) VALUES (?, ?, ?)",
            (session_id, now, now)
        )
        conn.commit()
    finally:
        conn.close()


def touch_session(session_id: str):
    """更新会话最后活跃时间"""
    conn = get_connection()
    try:
        conn.execute(
            "UPDATE sessions SET last_active = ? WHERE id = ?",
            (time.time(), session_id)
        )
        conn.commit()
    finally:
        conn.close()


def add_message(session_id: str, role: str, content: str):
    """添加消息并确保会话存在"""
    now = time.time()
    conn = get_connection()
    try:
        # 确保会话存在
        conn.execute(
            "INSERT OR IGNORE INTO sessions (id, created_at, last_active) VALUES (?, ?, ?)",
            (session_id, now, now)
        )
        conn.execute(
            "INSERT INTO messages (session_id, role, content, timestamp) VALUES (?, ?, ?, ?)",
            (session_id, role, content, now)
        )
        conn.execute(
            "UPDATE sessions SET last_active = ? WHERE id = ?",
            (now, session_id)
        )
        conn.commit()
    finally:
        conn.close()


def get_session_messages(session_id: str, limit: int = 40) -> list[dict]:
    """获取会话的最近 N 条消息"""
    conn = get_connection()
    try:
        rows = conn.execute(
            "SELECT role, content, timestamp FROM messages WHERE session_id = ? ORDER BY id DESC LIMIT ?",
            (session_id, limit)
        ).fetchall()
        return [{"role": r["role"], "content": r["content"], "timestamp": r["timestamp"]} for r in reversed(rows)]
    finally:
        conn.close()


def delete_session(session_id: str):
    """删除会话及其所有消息"""
    conn = get_connection()
    try:
        conn.execute("DELETE FROM messages WHERE session_id = ?", (session_id,))
        conn.execute("DELETE FROM sessions WHERE id = ?", (session_id,))
        conn.commit()
    finally:
        conn.close()


def get_session_count() -> int:
    """获取总会话数"""
    conn = get_connection()
    try:
        row = conn.execute("SELECT COUNT(*) as cnt FROM sessions").fetchone()
        return row["cnt"]
    finally:
        conn.close()


def get_message_count() -> int:
    """获取总消息数"""
    conn = get_connection()
    try:
        row = conn.execute("SELECT COUNT(*) as cnt FROM messages").fetchone()
        return row["cnt"]
    finally:
        conn.close()


def get_all_sessions_with_messages() -> list[dict]:
    """获取所有会话及其消息（管理后台用）"""
    conn = get_connection()
    try:
        sessions = conn.execute(
            "SELECT id, created_at, last_active FROM sessions ORDER BY last_active DESC"
        ).fetchall()
        result = []
        for s in sessions:
            messages = conn.execute(
                "SELECT role, content, timestamp FROM messages WHERE session_id = ? ORDER BY id",
                (s["id"],)
            ).fetchall()
            result.append({
                "session_id": s["id"],
                "created_at": s["created_at"],
                "last_active": s["last_active"],
                "messages": [{"role": m["role"], "content": m["content"], "timestamp": m["timestamp"]} for m in messages]
            })
        return result
    finally:
        conn.close()


# ── 索引元数据操作 ────────────────────────────────────────

def set_index_metadata(key: str, value: str):
    """设置索引元数据"""
    conn = get_connection()
    try:
        conn.execute(
            "INSERT OR REPLACE INTO index_metadata (key, value) VALUES (?, ?)",
            (key, value)
        )
        conn.commit()
    finally:
        conn.close()


def get_index_metadata(key: str, default: str = "") -> str:
    """获取索引元数据"""
    conn = get_connection()
    try:
        row = conn.execute(
            "SELECT value FROM index_metadata WHERE key = ?", (key,)
        ).fetchone()
        return row["value"] if row else default
    finally:
        conn.close()


def get_all_index_metadata() -> dict:
    """获取所有索引元数据"""
    conn = get_connection()
    try:
        rows = conn.execute("SELECT key, value FROM index_metadata").fetchall()
        return {r["key"]: r["value"] for r in rows}
    finally:
        conn.close()


# ── 知识库文件元数据 ──────────────────────────────────────

def upsert_knowledge_file(filename: str, content_hash: str):
    """更新或插入知识库文件记录"""
    conn = get_connection()
    try:
        conn.execute(
            """INSERT INTO knowledge_files (filename, content_hash, last_indexed_at)
               VALUES (?, ?, ?)
               ON CONFLICT(filename) DO UPDATE SET content_hash=?, last_indexed_at=?""",
            (filename, content_hash, time.time(), content_hash, time.time())
        )
        conn.commit()
    finally:
        conn.close()


def get_knowledge_file_hash(filename: str) -> str | None:
    """获取知识库文件的已索引 hash"""
    conn = get_connection()
    try:
        row = conn.execute(
            "SELECT content_hash FROM knowledge_files WHERE filename = ?", (filename,)
        ).fetchone()
        return row["content_hash"] if row else None
    finally:
        conn.close()


def get_all_knowledge_files() -> list[dict]:
    """获取所有知识库文件记录"""
    conn = get_connection()
    try:
        rows = conn.execute("SELECT filename, content_hash, last_indexed_at FROM knowledge_files").fetchall()
        return [{"filename": r["filename"], "content_hash": r["content_hash"], "last_indexed_at": r["last_indexed_at"]} for r in rows]
    finally:
        conn.close()
