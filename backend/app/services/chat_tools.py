"""CineInsight AI 助手可调用的本地片库工具。"""

from __future__ import annotations

import json
from typing import Any

from ..config import ANALYSIS_DIR
from ..database import db_session, row_to_movie
from .recommendation import RecommendationService

LIST_COLS = (
    "id, title, poster_path, vote_average, vote_count, "
    "release_date, original_language, popularity, genres, director, overview"
)

TOOL_DEFINITIONS: list[dict[str, Any]] = [
    {
        "type": "function",
        "function": {
            "name": "search_movies",
            "description": "按标题关键词搜索电影，可附加体裁、最低评分筛选。",
            "parameters": {
                "type": "object",
                "properties": {
                    "query": {"type": "string", "description": "标题关键词，可为空表示仅按筛选条件查"},
                    "genre": {"type": "string", "description": "体裁名称，如 科幻、动作、剧情"},
                    "min_rating": {"type": "number", "description": "最低评分，0-10"},
                    "limit": {"type": "integer", "description": "返回条数，默认 8，最大 20"},
                },
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "get_movie_detail",
            "description": "获取单部电影的详细信息，可通过 id 或标题查询。",
            "parameters": {
                "type": "object",
                "properties": {
                    "movie_id": {"type": "integer", "description": "电影 ID"},
                    "title": {"type": "string", "description": "电影标题（模糊匹配）"},
                },
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "get_similar_movies",
            "description": "查找与某部电影内容相似的其他电影。",
            "parameters": {
                "type": "object",
                "properties": {
                    "movie_id": {"type": "integer", "description": "电影 ID"},
                    "title": {"type": "string", "description": "电影标题"},
                    "limit": {"type": "integer", "description": "返回条数，默认 6"},
                },
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "get_popular_movies",
            "description": "获取当前片库中最热门的电影。",
            "parameters": {
                "type": "object",
                "properties": {
                    "limit": {"type": "integer", "description": "返回条数，默认 8"},
                },
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "get_movies_by_genre",
            "description": "按体裁获取高评分或热门电影，如科幻、爱情、动画。",
            "parameters": {
                "type": "object",
                "properties": {
                    "genre": {"type": "string", "description": "体裁名称"},
                    "limit": {"type": "integer", "description": "返回条数，默认 8"},
                },
                "required": ["genre"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "get_database_stats",
            "description": "获取片库整体统计数据，如电影总数、平均评分、体裁数量等。",
            "parameters": {"type": "object", "properties": {}},
        },
    },
    {
        "type": "function",
        "function": {
            "name": "get_personal_recommendations",
            "description": "获取当前登录用户的个性化推荐（需用户已登录且有评分/收藏/体裁偏好）。",
            "parameters": {
                "type": "object",
                "properties": {
                    "limit": {"type": "integer", "description": "返回条数，默认 8"},
                },
            },
        },
    },
]


def _slim(m: dict) -> dict:
    year = (m.get("release_date") or "")[:4] or None
    genres = m.get("genres")
    if isinstance(genres, str):
        try:
            genres = json.loads(genres)
        except json.JSONDecodeError:
            genres = []
    genre_names = [g.get("name") for g in (genres or []) if isinstance(g, dict) and g.get("name")]
    return {
        "id": m.get("id"),
        "title": m.get("title"),
        "year": year,
        "vote_average": m.get("vote_average"),
        "vote_count": m.get("vote_count"),
        "genres": genre_names[:5],
        "director": m.get("director"),
        "overview": (m.get("overview") or "")[:200],
    }


def _resolve_movie_id(movie_id: int | None, title: str | None) -> int | None:
    if movie_id:
        return movie_id
    if not title:
        return None
    with db_session() as conn:
        row = conn.execute(
            "SELECT id FROM movies WHERE title LIKE ? ORDER BY popularity DESC LIMIT 1",
            (f"%{title.strip()}%",),
        ).fetchone()
    return int(row["id"]) if row else None


def _search_movies(args: dict) -> dict:
    query = (args.get("query") or "").strip()
    genre = (args.get("genre") or "").strip()
    min_rating = float(args.get("min_rating") or 0)
    limit = min(int(args.get("limit") or 8), 20)

    conditions = ["1=1"]
    params: list = []
    if query:
        conditions.append("title LIKE ?")
        params.append(f"%{query}%")
    if genre:
        conditions.append("genres LIKE ?")
        params.append(f'%"name": "{genre}"%')
    if min_rating > 0:
        conditions.append("vote_average >= ?")
        params.append(min_rating)

    sql = f"""
        SELECT {LIST_COLS} FROM movies
        WHERE {' AND '.join(conditions)}
        ORDER BY vote_average DESC, popularity DESC
        LIMIT ?
    """
    params.append(limit)
    with db_session() as conn:
        rows = conn.execute(sql, params).fetchall()
    movies = [_slim(row_to_movie(r)) for r in rows]
    return {"count": len(movies), "movies": movies}


def _get_movie_detail(args: dict) -> dict:
    movie_id = _resolve_movie_id(args.get("movie_id"), args.get("title"))
    if not movie_id:
        return {"error": "未找到匹配的电影，请提供更准确的标题或 ID。"}
    with db_session() as conn:
        row = conn.execute("SELECT * FROM movies WHERE id = ?", (movie_id,)).fetchone()
    if not row:
        return {"error": f"电影 ID {movie_id} 不存在。"}
    m = row_to_movie(row)
    detail = _slim(m)
    detail["overview"] = (m.get("overview") or "")[:400]
    detail["runtime"] = m.get("runtime")
    detail["budget"] = m.get("budget")
    detail["revenue"] = m.get("revenue")
    detail["original_language"] = m.get("original_language")
    return detail


def _get_similar_movies(args: dict) -> dict:
    limit = min(int(args.get("limit") or 6), 12)
    movie_id = _resolve_movie_id(args.get("movie_id"), args.get("title"))
    if not movie_id:
        return {"error": "未找到基准电影，请提供标题或 ID。"}
    with db_session() as conn:
        base = conn.execute("SELECT title FROM movies WHERE id = ?", (movie_id,)).fetchone()
    if not base:
        return {"error": "基准电影不存在。"}
    similar = RecommendationService.similar_movies(movie_id, limit)
    return {
        "base_title": base["title"],
        "movies": [_slim(m) for m in similar],
    }


def _get_popular_movies(args: dict) -> dict:
    limit = min(int(args.get("limit") or 8), 20)
    movies = RecommendationService.popular(limit)
    return {"movies": [_slim(m) for m in movies]}


def _get_movies_by_genre(args: dict) -> dict:
    genre = (args.get("genre") or "").strip()
    if not genre:
        return {"error": "请提供体裁名称。"}
    limit = min(int(args.get("limit") or 8), 20)
    movies = RecommendationService.by_genre(genre, limit)
    return {"genre": genre, "movies": [_slim(m) for m in movies]}


def _get_database_stats(_args: dict) -> dict:
    summary_path = ANALYSIS_DIR / "summary.json"
    if summary_path.exists():
        try:
            data = json.loads(summary_path.read_text(encoding="utf-8"))
            return data
        except json.JSONDecodeError:
            pass
    with db_session() as conn:
        count = conn.execute("SELECT COUNT(*) as c FROM movies").fetchone()["c"]
        avg = conn.execute("SELECT AVG(vote_average) as a FROM movies").fetchone()["a"]
        runtime = conn.execute("SELECT AVG(runtime) as r FROM movies WHERE runtime > 0").fetchone()["r"]
    return {
        "total_movies": count,
        "avg_rating": round(float(avg or 0), 2),
        "avg_runtime": round(float(runtime or 0), 1),
    }


def _get_personal_recommendations(args: dict, user_id: int | None) -> dict:
    if not user_id:
        return {"error": "用户未登录，无法获取个性化推荐。可改为推荐热门或按体裁推荐。"}
    limit = min(int(args.get("limit") or 8), 20)
    movies = RecommendationService.personalized(user_id, limit)
    return {"movies": [_slim(m) for m in movies]}


def execute_tool(name: str, arguments: str | dict, user_id: int | None = None) -> str:
    if isinstance(arguments, str):
        try:
            args = json.loads(arguments) if arguments else {}
        except json.JSONDecodeError:
            args = {}
    else:
        args = arguments or {}

    handlers = {
        "search_movies": lambda: _search_movies(args),
        "get_movie_detail": lambda: _get_movie_detail(args),
        "get_similar_movies": lambda: _get_similar_movies(args),
        "get_popular_movies": lambda: _get_popular_movies(args),
        "get_movies_by_genre": lambda: _get_movies_by_genre(args),
        "get_database_stats": lambda: _get_database_stats(args),
        "get_personal_recommendations": lambda: _get_personal_recommendations(args, user_id),
    }
    handler = handlers.get(name)
    if not handler:
        return json.dumps({"error": f"未知工具: {name}"}, ensure_ascii=False)
    try:
        result = handler()
    except Exception as exc:
        result = {"error": f"工具执行失败: {exc}"}
    return json.dumps(result, ensure_ascii=False)


def extract_movies_from_result(tool_name: str, result_json: str) -> list[dict]:
    """从工具返回 JSON 中提取可跳转的电影条目。"""
    try:
        data = json.loads(result_json)
    except json.JSONDecodeError:
        return []
    if not isinstance(data, dict):
        return []

    raw: list[dict] = []
    if tool_name == "get_movie_detail" and data.get("id") and data.get("title"):
        raw.append(data)
    elif isinstance(data.get("movies"), list):
        raw.extend(data["movies"])

    refs: list[dict] = []
    seen: set[int] = set()
    for item in raw:
        movie_id = item.get("id")
        title = item.get("title")
        if not movie_id or not title or movie_id in seen:
            continue
        seen.add(int(movie_id))
        year = item.get("year")
        if not year and item.get("release_date"):
            year = str(item["release_date"])[:4] or None
        refs.append(
            {
                "id": int(movie_id),
                "title": title,
                "year": year,
                "vote_average": item.get("vote_average"),
            }
        )
    return refs
