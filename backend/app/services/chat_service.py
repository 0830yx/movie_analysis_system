"""CineInsight AI 助手：DeepSeek 大模型 + 本地片库工具调用。"""

from __future__ import annotations

import json
from collections.abc import Iterator
from typing import Any

from ..config import CHAT_MAX_HISTORY, CHAT_MAX_TOOL_ROUNDS
from .chat_history import ChatHistoryService
from .chat_suggestions import build_suggestions
from .chat_tools import TOOL_DEFINITIONS, execute_tool, extract_movies_from_result
from .deepseek_client import DeepSeekClient

SYSTEM_PROMPT = """你是 CineInsight 影视助手，服务于基于 TMDB 的本地电影平台（约 5000 部影片）。

职责：通过工具查询本地片库后，用简洁中文回答电影检索、推荐与数据问题；禁止编造片库中不存在的电影或评分。

规则：
- 涉及片单、评分、数量时必须先调用工具
- 用自然语言组织答案，不要输出 JSON
- 提到电影时用《片名》格式，便于用户识别
- 回答精炼，一般 3–6 句；列表不超过 6 条
- 理解上下文指代：用户说「这部」「刚才那部」「类似的」「还有吗」时，结合系统提供的「最近讨论电影」理解意图
"""

REFERENCE_HINTS = ("这部", "刚才", "那部", "上面", "它", "类似的", "相似", "还有吗", "再来", "再推荐")


def _merge_movie_refs(existing: list[dict], new_items: list[dict]) -> list[dict]:
    seen = {m["id"] for m in existing}
    for item in new_items:
        if item["id"] not in seen:
            seen.add(item["id"])
            existing.append(item)
    return existing


class ChatService:
    @classmethod
    def config(cls) -> dict:
        cfg = DeepSeekClient.public_config()
        cfg["tools"] = [t["function"]["name"] for t in TOOL_DEFINITIONS]
        cfg["stream"] = True
        return cfg

    @classmethod
    def answer(
        cls,
        question: str,
        history: list[dict[str, str]] | None = None,
        user_id: int | None = None,
    ) -> dict[str, Any]:
        question = question.strip()
        if not question:
            return cls._result("请输入您的问题。", source="fallback")

        if DeepSeekClient.is_configured():
            try:
                return cls._answer_with_llm(question, history or [], user_id)
            except Exception as exc:
                fallback = cls._fallback_answer(question, user_id)
                return cls._result(
                    f"{fallback['answer']}\n\n（DeepSeek 服务暂时不可用：{exc}，已切换为本地规则回复）",
                    source="fallback",
                    movies=fallback.get("movies"),
                    suggestions=fallback.get("suggestions"),
                    error=str(exc),
                )

        fallback = cls._fallback_answer(question, user_id)
        return cls._result(
            fallback["answer"],
            source="fallback",
            movies=fallback.get("movies"),
            suggestions=fallback.get("suggestions"),
        )

    @classmethod
    def stream_answer(
        cls,
        question: str,
        history: list[dict[str, str]] | None = None,
        user_id: int | None = None,
    ) -> Iterator[dict[str, Any]]:
        question = question.strip()
        if not question:
            yield {"type": "done", "answer": "请输入您的问题。", "source": "fallback"}
            return

        if not DeepSeekClient.is_configured():
            fallback = cls._fallback_answer(question, user_id)
            payload = cls._finalize(
                question,
                fallback["answer"],
                "fallback",
                None,
                [],
                fallback.get("movies") or [],
                user_id,
            )
            yield {"type": "token", "content": payload["answer"]}
            yield {"type": "done", **payload}
            return

        try:
            yield from cls._stream_with_llm(question, history or [], user_id)
        except Exception as exc:
            fallback = cls._fallback_answer(question, user_id)
            text = f"{fallback['answer']}\n\n（DeepSeek 服务暂时不可用：{exc}，已切换为本地规则回复）"
            payload = cls._finalize(
                question,
                text,
                "fallback",
                None,
                [],
                fallback.get("movies") or [],
                user_id,
                error=str(exc),
            )
            yield {"type": "token", "content": text}
            yield {"type": "done", **payload}

    @classmethod
    def _stream_with_llm(
        cls,
        question: str,
        history: list[dict[str, str]],
        user_id: int | None,
    ) -> Iterator[dict[str, Any]]:
        client = DeepSeekClient()
        context = ChatHistoryService.get_context(user_id) if user_id else None
        resolved = cls._resolve_question(question, context)
        messages = cls._build_messages(resolved, history, context)

        yield {"type": "status", "message": "正在检索片库…"}
        tools_used: list[str] = []
        related_movies: list[dict] = []
        had_tools = False

        for _ in range(CHAT_MAX_TOOL_ROUNDS):
            completion = client.chat_completion(messages, tools=TOOL_DEFINITIONS)
            message = completion.choices[0].message
            tool_calls = client.parse_tool_calls(message)

            if not tool_calls:
                answer = (message.content or "").strip()
                if answer:
                    yield {"type": "status", "message": "正在生成回复…"}
                    yield {"type": "token", "content": answer}
                    payload = cls._finalize(
                        question, answer, "deepseek", client.model, tools_used, related_movies, user_id
                    )
                    yield {"type": "done", **payload}
                    return
                break

            had_tools = True
            messages.append(client.message_to_dict(message))
            for call in tool_calls:
                tools_used.append(call["name"])
                tool_result = execute_tool(call["name"], call["arguments"], user_id)
                _merge_movie_refs(related_movies, extract_movies_from_result(call["name"], tool_result))
                messages.append(
                    {
                        "role": "tool",
                        "tool_call_id": call["id"],
                        "content": tool_result,
                    }
                )
            yield {"type": "status", "message": "已找到相关片单，正在组织回复…"}

        yield {"type": "status", "message": "正在生成回复…"}
        answer_parts: list[str] = []
        for chunk in client.chat_completion_stream(messages):
            delta = chunk.choices[0].delta.content if chunk.choices else None
            if delta:
                answer_parts.append(delta)
                yield {"type": "token", "content": delta}

        answer = "".join(answer_parts).strip()
        if not answer:
            answer = (
                "查询步骤较多，请尝试更具体的问题，例如「推荐几部科幻片」。"
                if had_tools
                else "抱歉，我暂时无法回答这个问题，请换个方式提问试试。"
            )
            yield {"type": "token", "content": answer}

        payload = cls._finalize(
            question, answer, "deepseek", client.model, tools_used, related_movies, user_id
        )
        yield {"type": "done", **payload}

    @classmethod
    def _answer_with_llm(
        cls,
        question: str,
        history: list[dict[str, str]],
        user_id: int | None,
    ) -> dict[str, Any]:
        client = DeepSeekClient()
        context = ChatHistoryService.get_context(user_id) if user_id else None
        resolved = cls._resolve_question(question, context)
        messages = cls._build_messages(resolved, history, context)

        tools_used: list[str] = []
        related_movies: list[dict] = []
        for _ in range(CHAT_MAX_TOOL_ROUNDS):
            completion = client.chat_completion(messages, tools=TOOL_DEFINITIONS)
            message = completion.choices[0].message
            tool_calls = client.parse_tool_calls(message)

            if not tool_calls:
                answer = (message.content or "").strip()
                if not answer:
                    answer = "抱歉，我暂时无法回答这个问题，请换个方式提问试试。"
                return cls._finalize(
                    question, answer, "deepseek", client.model, tools_used, related_movies, user_id
                )

            messages.append(client.message_to_dict(message))
            for call in tool_calls:
                tools_used.append(call["name"])
                tool_result = execute_tool(call["name"], call["arguments"], user_id)
                _merge_movie_refs(related_movies, extract_movies_from_result(call["name"], tool_result))
                messages.append(
                    {
                        "role": "tool",
                        "tool_call_id": call["id"],
                        "content": tool_result,
                    }
                )

        return cls._finalize(
            question,
            "查询步骤较多，请尝试更具体的问题，例如「推荐几部科幻片」或「数据库有多少电影」。",
            "deepseek",
            client.model,
            tools_used,
            related_movies,
            user_id,
        )

    @classmethod
    def _build_messages(
        cls,
        question: str,
        history: list[dict[str, str]],
        context: dict | None,
    ) -> list[dict[str, Any]]:
        system = SYSTEM_PROMPT
        if context and context.get("title"):
            system += (
                f"\n\n最近讨论的电影：《{context['title']}》(ID: {context['id']})。"
                "用户提及「这部」「刚才那部」「类似的」等时，优先围绕该电影理解。"
            )
        messages: list[dict[str, Any]] = [{"role": "system", "content": system}]
        for item in history[-CHAT_MAX_HISTORY:]:
            role = item.get("role")
            content = (item.get("content") or item.get("text") or "").strip()
            if role in ("user", "assistant") and content:
                messages.append({"role": role, "content": content})
        messages.append({"role": "user", "content": question})
        return messages

    @staticmethod
    def _resolve_question(question: str, context: dict | None) -> str:
        if not context or not context.get("title"):
            return question
        if not any(h in question for h in REFERENCE_HINTS):
            return question
        title = context["title"]
        if title in question or f"《{title}》" in question:
            return question
        if any(k in question for k in ("类似", "相似", "像")):
            return f"{question}（指电影《{title}》）"
        if any(k in question for k in ("这部", "刚才", "那部", "上面", "它")):
            return f"关于《{title}》：{question}"
        return question

    @classmethod
    def _finalize(
        cls,
        question: str,
        answer: str,
        source: str,
        model: str | None,
        tools_used: list[str],
        related_movies: list[dict],
        user_id: int | None,
        error: str | None = None,
    ) -> dict[str, Any]:
        context = ChatHistoryService.get_context(user_id) if user_id else None
        focus = ChatHistoryService.pick_context_movie(tools_used, related_movies)
        if user_id and focus:
            ChatHistoryService.update_context(user_id, focus["id"], focus["title"])
            context = focus

        suggestions = build_suggestions(question, tools_used, related_movies, context)
        payload = cls._result(
            answer,
            source=source,
            model=model,
            tools_used=tools_used,
            movies=related_movies,
            suggestions=suggestions,
            error=error,
        )
        if user_id:
            ChatHistoryService.save_turn(user_id, question, payload)
        return payload

    @classmethod
    def _fallback_answer(cls, question: str, user_id: int | None = None) -> dict[str, Any]:
        from ..database import db_session
        from .recommendation import RecommendationService

        context = ChatHistoryService.get_context(user_id) if user_id else None
        question = cls._resolve_question(question, context)

        def refs_from_rows(rows, id_key="id", title_key="title", date_key="release_date"):
            out = []
            for r in rows:
                rid = r[id_key] if id_key in r.keys() else r.get("id")
                title = r[title_key] if title_key in r.keys() else r.get("title")
                if not rid or not title:
                    continue
                date = r[date_key] if date_key in r.keys() else r.get("release_date")
                out.append(
                    {
                        "id": int(rid),
                        "title": title,
                        "year": (date or "")[:4] or None,
                        "vote_average": r["vote_average"] if "vote_average" in r.keys() else r.get("vote_average"),
                    }
                )
            return out

        q = question.lower()
        with db_session() as conn:
            if context and any(k in question for k in ("类似", "相似", "像")):
                similar = RecommendationService.similar_movies(context["id"], 5)
                if similar:
                    movies = refs_from_rows(similar, date_key="release_date")
                    names = "、".join(f"《{m['title']}》" for m in similar)
                    answer = f"与《{context['title']}》相似的电影：{names}"
                    suggestions = build_suggestions(question, ["get_similar_movies"], movies, context)
                    return {"answer": answer, "movies": movies, "suggestions": suggestions}

            if any(k in q for k in ("科幻", "sci-fi", "science fiction")):
                rows = conn.execute(
                    """
                    SELECT id, title, vote_average, release_date FROM movies
                    WHERE genres LIKE '%Science Fiction%' OR genres LIKE '%科幻%'
                    ORDER BY vote_average DESC LIMIT 5
                    """
                ).fetchall()
                if rows:
                    movies = refs_from_rows(rows)
                    lines = [
                        f"《{r['title']}》评分 {r['vote_average']} ({r['release_date'][:4] if r['release_date'] else '未知'})"
                        for r in rows
                    ]
                    return {
                        "answer": "评分最高的科幻片：\n" + "\n".join(lines),
                        "movies": movies,
                        "suggestions": build_suggestions(question, ["get_movies_by_genre"], movies, context),
                    }

            if any(k in q for k in ("推荐", "类似", "像")):
                for row in conn.execute("SELECT id, title FROM movies").fetchall():
                    if row["title"] and row["title"] in question:
                        similar = RecommendationService.similar_movies(row["id"], 5)
                        if similar:
                            movies = refs_from_rows(similar, date_key="release_date")
                            names = "、".join(f"《{m['title']}》" for m in similar)
                            return {
                                "answer": f"与《{row['title']}》相似的电影：{names}",
                                "movies": movies,
                                "suggestions": build_suggestions(question, ["get_similar_movies"], movies, context),
                            }
                        break
                rows = conn.execute(
                    "SELECT id, title, vote_average, release_date FROM movies ORDER BY vote_average DESC, vote_count DESC LIMIT 5"
                ).fetchall()
                movies = refs_from_rows(rows)
                lines = [f"《{r['title']}》({r['vote_average']})" for r in rows]
                return {
                    "answer": "为您推荐高评分电影：\n" + "\n".join(lines),
                    "movies": movies,
                    "suggestions": build_suggestions(question, ["get_popular_movies"], movies, context),
                }

            if any(k in q for k in ("多少", "总共", "数量", "几部")):
                count = conn.execute("SELECT COUNT(*) as c FROM movies").fetchone()["c"]
                avg = conn.execute("SELECT AVG(vote_average) as a FROM movies").fetchone()["a"]
                return {
                    "answer": f"数据库共有 {count} 部电影，平均评分 {avg:.2f}。",
                    "suggestions": build_suggestions(question, ["get_database_stats"], [], context),
                }

            if any(k in q for k in ("最高", "最好", "top")):
                rows = conn.execute(
                    """
                    SELECT id, title, vote_average, vote_count, release_date FROM movies
                    WHERE vote_count >= 100 ORDER BY vote_average DESC LIMIT 5
                    """
                ).fetchall()
                movies = refs_from_rows(rows)
                lines = [f"《{r['title']}》评分 {r['vote_average']} ({r['vote_count']} 票)" for r in rows]
                return {
                    "answer": "高评分电影 Top 5：\n" + "\n".join(lines),
                    "movies": movies,
                    "suggestions": build_suggestions(question, ["search_movies"], movies, context),
                }

            for row in conn.execute(
                "SELECT id, title, overview, vote_average, release_date, budget, revenue FROM movies"
            ).fetchall():
                if row["title"] and row["title"] in question:
                    parts = [f"《{row['title']}》"]
                    if row["release_date"]:
                        parts.append(f"上映：{row['release_date']}")
                    parts.append(f"评分：{row['vote_average']}")
                    if row["budget"]:
                        parts.append(f"预算：${row['budget']:,}")
                    if row["revenue"]:
                        parts.append(f"票房：${row['revenue']:,}")
                    if row["overview"]:
                        parts.append(f"简介：{row['overview'][:150]}...")
                    movies = refs_from_rows([row])
                    return {
                        "answer": "\n".join(parts),
                        "movies": movies,
                        "suggestions": build_suggestions(question, ["get_movie_detail"], movies, context),
                    }

        return {
            "answer": (
                "我是 CineInsight 电影助手。\n"
                "当前未接入 DeepSeek 大模型，我使用本地规则回复。请在 .env 中配置 DEEPSEEK_API_KEY 以启用智能对话。\n\n"
                "你可以问我：\n"
                "1. 查询电影信息（如「阿凡达的票房是多少」）\n"
                "2. 推荐电影（如「推荐几部科幻片」）\n"
                "3. 查找相似电影（如「类似盗梦空间的电影」）\n"
                "4. 数据统计（如「数据库有多少电影」）"
            ),
            "suggestions": build_suggestions(question, [], [], context),
        }

    @staticmethod
    def _result(
        answer: str,
        source: str = "deepseek",
        model: str | None = None,
        tools_used: list[str] | None = None,
        movies: list[dict] | None = None,
        suggestions: list[str] | None = None,
        error: str | None = None,
    ) -> dict[str, Any]:
        payload: dict[str, Any] = {
            "answer": answer,
            "source": source,
        }
        if model:
            payload["model"] = model
        if tools_used:
            payload["tools_used"] = tools_used
        if movies:
            payload["movies"] = movies
        if suggestions:
            payload["suggestions"] = suggestions
        if error:
            payload["error"] = error
        return payload
