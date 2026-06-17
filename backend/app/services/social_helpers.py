"""社交模块共享工具。"""

from __future__ import annotations


def user_brief(row) -> dict:
    nickname = row["nickname"] or row["username"]
    initial = nickname[0].upper() if nickname else "?"
    return {
        "id": row["user_id"] if "user_id" in row.keys() else row["id"],
        "username": row["username"],
        "nickname": nickname,
        "initial": initial,
    }


def slim_movie_from_row(row, prefix: str = "") -> dict:
    from ..routers.movies import enrich_poster

    p = f"{prefix}_" if prefix else ""
    keys = ("id", "title", "poster_path", "release_date", "vote_average", "original_language")
    data = {}
    for k in keys:
        col = f"{p}{k}" if prefix else k
        if col in row.keys():
            data[k] = row[col]
        elif k in row.keys():
            data[k] = row[k]
    if "m_id" in row.keys():
        data["id"] = row["m_id"]
    return enrich_poster(data)
