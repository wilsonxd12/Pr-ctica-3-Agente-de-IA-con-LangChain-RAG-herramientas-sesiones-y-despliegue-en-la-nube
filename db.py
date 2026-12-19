"""Acceso a Postgres: pool, checkpointer y tabla de conversaciones por usuario."""
import uuid
from psycopg_pool import ConnectionPool
from psycopg.rows import dict_row
from langgraph.checkpoint.postgres import PostgresSaver

import config

_pool = None
_checkpointer = None


def get_pool() -> ConnectionPool:
    global _pool
    if _pool is None:
        _pool = ConnectionPool(
            conninfo=config.get("DATABASE_URL"),
            max_size=5,
            kwargs={"autocommit": True, "prepare_threshold": 0, "row_factory": dict_row},
        )
    return _pool


def get_checkpointer() -> PostgresSaver:
    global _checkpointer
    if _checkpointer is None:
        _checkpointer = PostgresSaver(get_pool())
        _checkpointer.setup()  # crea las tablas de checkpoints si no existen
        with get_pool().connection() as conn:
            conn.execute(
                """
                CREATE TABLE IF NOT EXISTS conversations (
                    thread_id TEXT PRIMARY KEY,
                    user_id   TEXT NOT NULL,
                    title     TEXT NOT NULL DEFAULT 'Nueva conversación',
                    created_at TIMESTAMPTZ NOT NULL DEFAULT now()
                )
                """
            )
            conn.execute("CREATE INDEX IF NOT EXISTS conv_user_idx ON conversations(user_id)")
    return _checkpointer


def create_conversation(user_id: str, title: str = "Nueva conversación") -> str:
    thread_id = str(uuid.uuid4())
    with get_pool().connection() as conn:
        conn.execute(
            "INSERT INTO conversations (thread_id, user_id, title) VALUES (%s, %s, %s)",
            (thread_id, user_id, title),
        )
    return thread_id


def list_conversations(user_id: str):
    with get_pool().connection() as conn:
        return conn.execute(
            "SELECT thread_id, title FROM conversations WHERE user_id = %s ORDER BY created_at DESC",
            (user_id,),
        ).fetchall()


def owns_conversation(user_id: str, thread_id: str) -> bool:
    with get_pool().connection() as conn:
        row = conn.execute(
            "SELECT 1 FROM conversations WHERE thread_id = %s AND user_id = %s",
            (thread_id, user_id),
        ).fetchone()
    return row is not None


def set_title(thread_id: str, title: str):
    with get_pool().connection() as conn:
        conn.execute("UPDATE conversations SET title = %s WHERE thread_id = %s", (title[:60], thread_id))
