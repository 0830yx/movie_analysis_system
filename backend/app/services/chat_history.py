"""登录用户 AI 对话云端存储与上下文记忆。"""

from __future__ import annotations

import json
from typing import Any

from ..database import db_session

MAX_STORED_MESSAGES = 16


def _parse_json(raw: str | None, default: Any) -> Any:
    if not raw:
        return default
    try:
        return json.loads(raw)
    except json.JSONDecodeError:
        return default


def _row_to_message(row) -> dict[str, Any]:
    return {
        "role": row["role"],
        "text": row["content"],
        "source": row["source"],
        "model": row["model"],
        "toolsUsed": _parse_json(row["tools_used"], []),
        "movies": _parse_json(row["movies"], []),
        "suggestions": _parse_json(row["suggestions"], []),
        "createdAt": row["created_at"],
    }


class ChatHistoryService:
    @staticmethod
    def list_messages(user_id: int) -> list[dict[str, Any]]:
        with db_session() as conn:
            rows = conn.execute(
                """
                SELECT role, content, source, model, tools_used, movies, suggestions, created_at
                FROM chat_messages
                WHERE user_id = ?
                ORDER BY id DESC
                LIMIT ?
                """,
                (user_id, MAX_STORED_MESSAGES),
            ).fetchall()
        return [_row_to_message(r) for r in reversed(rows)]

    @staticmethod
    def save_turn(user_id: int, user_text: str, assistant: dict[str, Any]) -> None:
        with db_session() as conn:
            conn.execute(
                """
                INSERT INTO chat_messages (user_id, role, content, source)
                VALUES (?, 'user', ?, 'user')
                """,
                (user_id, user_text),
            )
            conn.execute(
                """
                INSERT INTO chat_messages (
                    user_id, role, content, source, model, tools_used, movies, suggestions
                ) VALUES (?, 'assistant', ?, ?, ?, ?, ?, ?)
                """,
                (
                    user_id,
                    assistant.get("answer") or assistant.get("text") or "",
                    assistant.get("source"),
                    assistant.get("model"),
                    json.dumps(assistant.get("tools_used") or assistant.get("toolsUsed") or [], ensure_ascii=False),
                    json.dumps(assistant.get("movies") or [], ensure_ascii=False),
                    json.dumps(assistant.get("suggestions") or [], ensure_ascii=False),
                ),
            )
            total = conn.execute(
                "SELECT COUNT(*) as c FROM chat_messages WHERE user_id = ?",
                (user_id,),
            ).fetchone()["c"]
            if total > MAX_STORED_MESSAGES:
                trim = total - MAX_STORED_MESSAGES
                conn.execute(
                    """
                    DELETE FROM chat_messages WHERE id IN (
                        SELECT id FROM chat_messages
                        WHERE user_id = ?
                        ORDER BY id ASC
                        LIMIT ?
                    )
                    """,
                    (user_id, trim),
                )

    @staticmethod
    def clear(user_id: int) -> None:
        with db_session() as conn:
            conn.execute("DELETE FROM chat_messages WHERE user_id = ?", (user_id,))
            conn.execute("DELETE FROM chat_context WHERE user_id = ?", (user_id,))

    @staticmethod
    def get_context(user_id: int) -> dict[str, Any] | None:
        with db_session() as conn:
            row = conn.execute(
                "SELECT last_movie_id, last_movie_title FROM chat_context WHERE user_id = ?",
                (user_id,),
            ).fetchone()
        if not row or not row["last_movie_id"]:
            return None
        return {"id": row["last_movie_id"], "title": row["last_movie_title"]}

    @staticmethod
    def update_context(user_id: int, movie_id: int | None, title: str | None) -> None:
        if not movie_id or not title:
            return
        with db_session() as conn:
            conn.execute(
                """
                INSERT INTO chat_context (user_id, last_movie_id, last_movie_title, updated_at)
                VALUES (?, ?, ?, datetime('now'))
                ON CONFLICT(user_id) DO UPDATE SET
                    last_movie_id = excluded.last_movie_id,
                    last_movie_title = excluded.last_movie_title,
                    updated_at = datetime('now')
                """,
                (user_id, movie_id, title),
            )

    @staticmethod
    def pick_context_movie(tools_used: list[str], related_movies: list[dict]) -> dict | None:
        if not related_movies:
            return None
        if "get_movie_detail" in tools_used:
            return related_movies[0]
        if "get_similar_movies" in tools_used:
            return related_movies[0]
        return related_movies[0]
