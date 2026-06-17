"""根据对话内容生成追问建议。"""

from __future__ import annotations


def build_suggestions(
    question: str,
    tools_used: list[str],
    related_movies: list[dict],
    context_movie: dict | None,
) -> list[str]:
    suggestions: list[str] = []
    q = question.strip()
    first = related_movies[0] if related_movies else None
    ctx = context_movie or first

    if first:
        title = first.get("title") or ""
        if title:
            if "get_similar_movies" not in tools_used:
                suggestions.append(f"有没有类似《{title}》的电影？")
            suggestions.append(f"介绍一下《{title}》")
            if "get_movie_detail" not in tools_used:
                suggestions.append(f"《{title}》的评分和票房怎么样？")

    if "get_movies_by_genre" in tools_used:
        suggestions.append("换几个高评分的科幻片推荐")
    elif "search_movies" in tools_used:
        suggestions.append("按评分从高到低再推荐几部")

    if "get_database_stats" in tools_used:
        suggestions.append("推荐几部当前最热门的电影")

    if "get_popular_movies" in tools_used:
        suggestions.append("有没有冷门但高评分的小众片？")

    if "get_personal_recommendations" in tools_used:
        suggestions.append("根据我的口味再推荐几部")

    if ctx and len(suggestions) < 3:
        ct = ctx.get("title") or ""
        if ct and f"《{ct}》" not in q:
            suggestions.append(f"再推荐几部类似《{ct}》的")

    if not suggestions:
        suggestions.extend(
            [
                "推荐几部适合周末看的悬疑片",
                "片库里评分最高的电影有哪些？",
                "最近热门的电影有哪些？",
            ]
        )

    seen: set[str] = set()
    unique: list[str] = []
    for item in suggestions:
        if item not in seen:
            seen.add(item)
            unique.append(item)
    return unique[:3]
