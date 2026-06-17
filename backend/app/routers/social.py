from fastapi import APIRouter, Depends, HTTPException, Query

from ..auth import get_current_user, require_user
from ..database import db_session
from ..routers.movies import enrich_poster
from ..services.social_helpers import slim_movie_from_row, user_brief

router = APIRouter(tags=["social"])


def _follow_counts(conn, user_id: int) -> dict:
    followers = conn.execute(
        "SELECT COUNT(*) as c FROM follows WHERE following_id = ?", (user_id,)
    ).fetchone()["c"]
    following = conn.execute(
        "SELECT COUNT(*) as c FROM follows WHERE follower_id = ?", (user_id,)
    ).fetchone()["c"]
    return {"followers_count": followers, "following_count": following}


def _is_following(conn, follower_id: int, following_id: int) -> bool:
    row = conn.execute(
        "SELECT 1 FROM follows WHERE follower_id = ? AND following_id = ?",
        (follower_id, following_id),
    ).fetchone()
    return bool(row)


@router.get("/users/{user_id}/profile")
def public_profile(user_id: int, viewer=Depends(get_current_user)):
    with db_session() as conn:
        row = conn.execute(
            "SELECT id, username, nickname, created_at FROM users WHERE id = ?",
            (user_id,),
        ).fetchone()
        if not row:
            raise HTTPException(404, "用户不存在")
        counts = _follow_counts(conn, user_id)
        review_count = conn.execute(
            "SELECT COUNT(*) as c FROM reviews WHERE user_id = ?", (user_id,)
        ).fetchone()["c"]
        watchlist_count = conn.execute(
            "SELECT COUNT(*) as c FROM watchlists WHERE user_id = ? AND is_public = 1",
            (user_id,),
        ).fetchone()["c"]
        following = False
        if viewer and viewer["id"] != user_id:
            following = _is_following(conn, viewer["id"], user_id)

    nickname = row["nickname"] or row["username"]
    return {
        "user": {
            "id": row["id"],
            "username": row["username"],
            "nickname": nickname,
            "initial": nickname[0].upper() if nickname else "?",
            "created_at": row["created_at"],
            "is_self": viewer["id"] == user_id if viewer else False,
        },
        "stats": {
            **counts,
            "reviews_count": review_count,
            "public_watchlists_count": watchlist_count,
        },
        "following": following,
    }


@router.post("/users/{user_id}/follow")
def follow_user(user_id: int, user=Depends(require_user)):
    if user_id == user["id"]:
        raise HTTPException(400, "不能关注自己")
    with db_session() as conn:
        if not conn.execute("SELECT id FROM users WHERE id = ?", (user_id,)).fetchone():
            raise HTTPException(404, "用户不存在")
        conn.execute(
            "INSERT OR IGNORE INTO follows (follower_id, following_id) VALUES (?, ?)",
            (user["id"], user_id),
        )
    return {"message": "已关注", "following": True}


@router.delete("/users/{user_id}/follow")
def unfollow_user(user_id: int, user=Depends(require_user)):
    with db_session() as conn:
        conn.execute(
            "DELETE FROM follows WHERE follower_id = ? AND following_id = ?",
            (user["id"], user_id),
        )
    return {"message": "已取消关注", "following": False}


@router.get("/feed")
def activity_feed(
    user=Depends(require_user),
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=50),
):
    offset = (page - 1) * page_size
    with db_session() as conn:
        following_rows = conn.execute(
            "SELECT following_id FROM follows WHERE follower_id = ?",
            (user["id"],),
        ).fetchall()
        following_ids = [r["following_id"] for r in following_rows]
        if not following_ids:
            return {"total": 0, "page": page, "page_size": page_size, "items": []}

        placeholders = ",".join("?" * len(following_ids))
        events = conn.execute(
            f"""
            SELECT event_type, event_at, user_id, ref_id, movie_id, title, score, content, item_count
            FROM (
                SELECT 'review' as event_type, rv.updated_at as event_at, rv.user_id,
                       rv.id as ref_id, rv.movie_id, m.title, rt.score, rv.content,
                       (SELECT COUNT(*) FROM review_replies WHERE review_id = rv.id) as item_count
                FROM reviews rv
                JOIN movies m ON m.id = rv.movie_id
                LEFT JOIN ratings rt ON rt.user_id = rv.user_id AND rt.movie_id = rv.movie_id
                WHERE rv.user_id IN ({placeholders})

                UNION ALL

                SELECT 'favorite', f.created_at, f.user_id, f.movie_id, f.movie_id, m.title,
                       NULL, NULL, NULL
                FROM favorites f
                JOIN movies m ON m.id = f.movie_id
                WHERE f.user_id IN ({placeholders})

                UNION ALL

                SELECT 'watchlist', w.updated_at, w.user_id, w.id, NULL, w.title,
                       NULL, w.description,
                       (SELECT COUNT(*) FROM watchlist_items WHERE watchlist_id = w.id)
                FROM watchlists w
                WHERE w.user_id IN ({placeholders}) AND w.is_public = 1
            )
            ORDER BY event_at DESC
            LIMIT ? OFFSET ?
            """,
            [*following_ids, *following_ids, *following_ids, page_size, offset],
        ).fetchall()

        count_row = conn.execute(
            f"""
            SELECT COUNT(*) as c FROM (
                SELECT rv.id FROM reviews rv WHERE rv.user_id IN ({placeholders})
                UNION ALL
                SELECT f.movie_id FROM favorites f WHERE f.user_id IN ({placeholders})
                UNION ALL
                SELECT w.id FROM watchlists w WHERE w.user_id IN ({placeholders}) AND w.is_public = 1
            )
            """,
            [*following_ids, *following_ids, *following_ids],
        ).fetchone()
        total = count_row["c"] or 0

        user_ids = {e["user_id"] for e in events}
        users_map: dict[int, dict] = {}
        if user_ids:
            u_ph = ",".join("?" * len(user_ids))
            for u in conn.execute(
                f"SELECT id, username, nickname FROM users WHERE id IN ({u_ph})",
                list(user_ids),
            ).fetchall():
                users_map[u["id"]] = user_brief(u)

        movie_ids = {e["movie_id"] for e in events if e["movie_id"]}
        movies_map: dict[int, dict] = {}
        if movie_ids:
            m_ph = ",".join("?" * len(movie_ids))
            for m in conn.execute(
                f"""
                SELECT id, title, poster_path, release_date, vote_average, original_language
                FROM movies WHERE id IN ({m_ph})
                """,
                list(movie_ids),
            ).fetchall():
                movies_map[m["id"]] = enrich_poster(dict(m))

    items = []
    for e in events:
        item = {
            "type": e["event_type"],
            "created_at": e["event_at"],
            "user": users_map.get(e["user_id"]),
        }
        if e["event_type"] == "review":
            item["review"] = {
                "id": e["ref_id"],
                "content": e["content"],
                "score": float(e["score"]) if e["score"] is not None else None,
                "reply_count": e["item_count"] or 0,
            }
            item["movie"] = movies_map.get(e["movie_id"])
        elif e["event_type"] == "favorite":
            item["movie"] = movies_map.get(e["movie_id"])
        elif e["event_type"] == "watchlist":
            item["watchlist"] = {
                "id": e["ref_id"],
                "title": e["title"],
                "description": e["content"] or "",
                "item_count": e["item_count"] or 0,
            }
        items.append(item)

    return {"total": total, "page": page, "page_size": page_size, "items": items}
