from datetime import datetime, timedelta, timezone

from fastapi import APIRouter, Depends, HTTPException, Query
from pydantic import BaseModel, Field

from ..auth import get_current_user, require_user
from ..database import db_session, row_to_movie
from ..routers.movies import enrich_poster
from ..services.cache import invalidate_user_recommendations
from ..services.social_helpers import user_brief

router = APIRouter(tags=["reviews"])

MAX_CONTENT_LEN = 500
MIN_CONTENT_LEN = 2
MAX_REPLY_LEN = 200
MIN_REPLY_LEN = 1
SPOILER_WORDS = ("剧透", "spoiler", "结局", "反转", "死了", "凶手")

ReviewSort = str


class ReviewCreate(BaseModel):
    score: float = Field(ge=0.5, le=10)
    content: str = Field(min_length=MIN_CONTENT_LEN, max_length=MAX_CONTENT_LEN)
    has_spoiler: bool = False


class ReplyCreate(BaseModel):
    content: str = Field(min_length=MIN_REPLY_LEN, max_length=MAX_REPLY_LEN)


def _normalize_content(content: str) -> str:
    text = content.strip()
    if len(text) < MIN_CONTENT_LEN:
        raise HTTPException(400, f"评论至少 {MIN_CONTENT_LEN} 个字符")
    if len(text) > MAX_CONTENT_LEN:
        raise HTTPException(400, f"评论不能超过 {MAX_CONTENT_LEN} 个字符")
    return text


def _row_to_review(row, liked: bool = False) -> dict:
    nickname = row["nickname"] or row["username"]
    initial = nickname[0].upper() if nickname else "?"
    return {
        "id": row["id"],
        "user_id": row["user_id"],
        "movie_id": row["movie_id"],
        "content": row["content"],
        "has_spoiler": bool(row["has_spoiler"]),
        "like_count": row["like_count"] or 0,
        "score": float(row["score"]) if row["score"] is not None else None,
        "created_at": row["created_at"],
        "updated_at": row["updated_at"],
        "author": {
            "id": row["user_id"],
            "nickname": nickname,
            "username": row["username"],
            "initial": initial,
        },
        "liked": liked,
        "reply_count": row["reply_count"] if "reply_count" in row.keys() else 0,
    }


def _review_select_sql() -> str:
    return """
        SELECT rv.*, u.username, u.nickname, rt.score,
               (SELECT COUNT(*) FROM review_replies WHERE review_id = rv.id) as reply_count
        FROM reviews rv
        JOIN users u ON u.id = rv.user_id
        LEFT JOIN ratings rt ON rt.user_id = rv.user_id AND rt.movie_id = rv.movie_id
    """


@router.get("/movies/{movie_id}/review-stats")
def movie_review_stats(movie_id: int):
    with db_session() as conn:
        if not conn.execute("SELECT id FROM movies WHERE id = ?", (movie_id,)).fetchone():
            raise HTTPException(404, "电影不存在")
        row = conn.execute(
            """
            SELECT COUNT(*) as review_count,
                   ROUND(AVG(rt.score), 1) as avg_score
            FROM reviews rv
            JOIN ratings rt ON rt.user_id = rv.user_id AND rt.movie_id = rv.movie_id
            WHERE rv.movie_id = ?
            """,
            (movie_id,),
        ).fetchone()
    return {
        "review_count": row["review_count"] or 0,
        "avg_score": row["avg_score"],
    }


@router.get("/movies/{movie_id}/reviews")
def list_movie_reviews(
    movie_id: int,
    sort: ReviewSort = Query("latest", pattern="^(latest|hot)$"),
    page: int = Query(1, ge=1),
    page_size: int = Query(10, ge=1, le=50),
    user=Depends(get_current_user),
):
    order = "rv.created_at DESC" if sort == "latest" else "rv.like_count DESC, rv.created_at DESC"
    offset = (page - 1) * page_size
    with db_session() as conn:
        if not conn.execute("SELECT id FROM movies WHERE id = ?", (movie_id,)).fetchone():
            raise HTTPException(404, "电影不存在")
        total = conn.execute(
            "SELECT COUNT(*) as c FROM reviews WHERE movie_id = ?", (movie_id,)
        ).fetchone()["c"]
        rows = conn.execute(
            f"""
            {_review_select_sql()}
            WHERE rv.movie_id = ?
            ORDER BY {order}
            LIMIT ? OFFSET ?
            """,
            (movie_id, page_size, offset),
        ).fetchall()
        liked_ids: set[int] = set()
        if user:
            liked_rows = conn.execute(
                """
                SELECT review_id FROM review_likes
                WHERE user_id = ? AND review_id IN (
                    SELECT id FROM reviews WHERE movie_id = ?
                )
                """,
                (user["id"], movie_id),
            ).fetchall()
            liked_ids = {r["review_id"] for r in liked_rows}
    items = [_row_to_review(r, r["id"] in liked_ids) for r in rows]
    return {"total": total, "page": page, "page_size": page_size, "items": items}


@router.get("/movies/{movie_id}/reviews/me")
def my_movie_review(movie_id: int, user=Depends(require_user)):
    with db_session() as conn:
        row = conn.execute(
            f"""
            {_review_select_sql()}
            WHERE rv.movie_id = ? AND rv.user_id = ?
            """,
            (movie_id, user["id"]),
        ).fetchone()
        if not row:
            rating = conn.execute(
                "SELECT score FROM ratings WHERE user_id = ? AND movie_id = ?",
                (user["id"], movie_id),
            ).fetchone()
            return {"review": None, "score": float(rating["score"]) if rating else None}
        liked = conn.execute(
            "SELECT 1 FROM review_likes WHERE user_id = ? AND review_id = ?",
            (user["id"], row["id"]),
        ).fetchone()
    return {"review": _row_to_review(row, bool(liked)), "score": float(row["score"]) if row["score"] else None}


@router.post("/movies/{movie_id}/reviews")
def upsert_review(movie_id: int, body: ReviewCreate, user=Depends(require_user)):
    content = _normalize_content(body.content)
    has_spoiler = 1 if body.has_spoiler else 0
    if not has_spoiler and any(w in content.lower() for w in SPOILER_WORDS):
        has_spoiler = 1

    with db_session() as conn:
        if not conn.execute("SELECT id FROM movies WHERE id = ?", (movie_id,)).fetchone():
            raise HTTPException(404, "电影不存在")

        recent = conn.execute(
            """
            SELECT created_at FROM reviews
            WHERE user_id = ? AND movie_id != ?
            ORDER BY created_at DESC LIMIT 1
            """,
            (user["id"], movie_id),
        ).fetchone()
        if recent and recent["created_at"]:
            try:
                ts = datetime.fromisoformat(recent["created_at"].replace("Z", "+00:00"))
                if ts.tzinfo is None:
                    ts = ts.replace(tzinfo=timezone.utc)
                if datetime.now(timezone.utc) - ts < timedelta(seconds=60):
                    raise HTTPException(429, "操作过于频繁，请稍后再试")
            except ValueError:
                pass

        conn.execute(
            """
            INSERT INTO ratings (user_id, movie_id, score) VALUES (?, ?, ?)
            ON CONFLICT(user_id, movie_id) DO UPDATE SET score = excluded.score
            """,
            (user["id"], movie_id, body.score),
        )
        existing = conn.execute(
            "SELECT id FROM reviews WHERE user_id = ? AND movie_id = ?",
            (user["id"], movie_id),
        ).fetchone()
        if existing:
            conn.execute(
                """
                UPDATE reviews
                SET content = ?, has_spoiler = ?, updated_at = datetime('now')
                WHERE id = ?
                """,
                (content, has_spoiler, existing["id"]),
            )
            review_id = existing["id"]
        else:
            cur = conn.execute(
                """
                INSERT INTO reviews (user_id, movie_id, content, has_spoiler)
                VALUES (?, ?, ?, ?)
                """,
                (user["id"], movie_id, content, has_spoiler),
            )
            review_id = cur.lastrowid

        row = conn.execute(
            f"{_review_select_sql()} WHERE rv.id = ?",
            (review_id,),
        ).fetchone()

    invalidate_user_recommendations(user["id"])
    return {"message": "影评已发布", "review": _row_to_review(row, False)}


@router.delete("/reviews/{review_id}")
def delete_review(review_id: int, user=Depends(require_user)):
    with db_session() as conn:
        row = conn.execute(
            "SELECT user_id, movie_id FROM reviews WHERE id = ?", (review_id,)
        ).fetchone()
        if not row:
            raise HTTPException(404, "评论不存在")
        if row["user_id"] != user["id"] and not user.get("is_admin"):
            raise HTTPException(403, "无权删除此评论")
        conn.execute("DELETE FROM review_likes WHERE review_id = ?", (review_id,))
        conn.execute("DELETE FROM review_replies WHERE review_id = ?", (review_id,))
        conn.execute("DELETE FROM reviews WHERE id = ?", (review_id,))
    return {"message": "已删除"}


@router.post("/reviews/{review_id}/like")
def toggle_like(review_id: int, user=Depends(require_user)):
    with db_session() as conn:
        review = conn.execute("SELECT id, like_count FROM reviews WHERE id = ?", (review_id,)).fetchone()
        if not review:
            raise HTTPException(404, "评论不存在")
        existing = conn.execute(
            "SELECT 1 FROM review_likes WHERE user_id = ? AND review_id = ?",
            (user["id"], review_id),
        ).fetchone()
        if existing:
            conn.execute(
                "DELETE FROM review_likes WHERE user_id = ? AND review_id = ?",
                (user["id"], review_id),
            )
            conn.execute(
                "UPDATE reviews SET like_count = MAX(0, like_count - 1) WHERE id = ?",
                (review_id,),
            )
            liked = False
        else:
            conn.execute(
                "INSERT INTO review_likes (user_id, review_id) VALUES (?, ?)",
                (user["id"], review_id),
            )
            conn.execute(
                "UPDATE reviews SET like_count = like_count + 1 WHERE id = ?",
                (review_id,),
            )
            liked = True
        count = conn.execute(
            "SELECT like_count FROM reviews WHERE id = ?", (review_id,)
        ).fetchone()["like_count"]
    return {"liked": liked, "like_count": count}


def _row_to_reply(row) -> dict:
    return {
        "id": row["id"],
        "review_id": row["review_id"],
        "content": row["content"],
        "created_at": row["created_at"],
        "author": user_brief(row),
    }


@router.get("/reviews/{review_id}/replies")
def list_replies(review_id: int):
    with db_session() as conn:
        if not conn.execute("SELECT id FROM reviews WHERE id = ?", (review_id,)).fetchone():
            raise HTTPException(404, "评论不存在")
        rows = conn.execute(
            """
            SELECT rr.*, u.username, u.nickname, u.id as user_id
            FROM review_replies rr
            JOIN users u ON u.id = rr.user_id
            WHERE rr.review_id = ?
            ORDER BY rr.created_at ASC
            """,
            (review_id,),
        ).fetchall()
    return {"items": [_row_to_reply(r) for r in rows]}


@router.post("/reviews/{review_id}/replies")
def create_reply(review_id: int, body: ReplyCreate, user=Depends(require_user)):
    content = body.content.strip()
    if len(content) < MIN_REPLY_LEN:
        raise HTTPException(400, "回复不能为空")
    with db_session() as conn:
        if not conn.execute("SELECT id FROM reviews WHERE id = ?", (review_id,)).fetchone():
            raise HTTPException(404, "评论不存在")
        cur = conn.execute(
            "INSERT INTO review_replies (review_id, user_id, content) VALUES (?, ?, ?)",
            (review_id, user["id"], content),
        )
        reply_id = cur.lastrowid
        row = conn.execute(
            """
            SELECT rr.*, u.username, u.nickname, u.id as user_id
            FROM review_replies rr JOIN users u ON u.id = rr.user_id
            WHERE rr.id = ?
            """,
            (reply_id,),
        ).fetchone()
    return {"message": "回复成功", "reply": _row_to_reply(row)}


@router.delete("/replies/{reply_id}")
def delete_reply(reply_id: int, user=Depends(require_user)):
    with db_session() as conn:
        row = conn.execute(
            "SELECT user_id FROM review_replies WHERE id = ?", (reply_id,)
        ).fetchone()
        if not row:
            raise HTTPException(404, "回复不存在")
        if row["user_id"] != user["id"] and not user.get("is_admin"):
            raise HTTPException(403, "无权删除")
        conn.execute("DELETE FROM review_replies WHERE id = ?", (reply_id,))
    return {"message": "已删除"}


@router.get("/users/{user_id}/published-reviews")
def user_published_reviews(
    user_id: int,
    page: int = Query(1, ge=1),
    page_size: int = Query(10, ge=1, le=30),
):
    offset = (page - 1) * page_size
    with db_session() as conn:
        if not conn.execute("SELECT id FROM users WHERE id = ?", (user_id,)).fetchone():
            raise HTTPException(404, "用户不存在")
        total = conn.execute(
            "SELECT COUNT(*) as c FROM reviews WHERE user_id = ?", (user_id,)
        ).fetchone()["c"]
        rows = conn.execute(
            f"""
            SELECT rv.*, u.username, u.nickname, rt.score,
                   m.id as m_id, m.title, m.poster_path, m.release_date,
                   (SELECT COUNT(*) FROM review_replies WHERE review_id = rv.id) as reply_count
            FROM reviews rv
            JOIN users u ON u.id = rv.user_id
            LEFT JOIN ratings rt ON rt.user_id = rv.user_id AND rt.movie_id = rv.movie_id
            JOIN movies m ON m.id = rv.movie_id
            WHERE rv.user_id = ?
            ORDER BY rv.updated_at DESC
            LIMIT ? OFFSET ?
            """,
            (user_id, page_size, offset),
        ).fetchall()
    items = []
    for r in rows:
        movie = enrich_poster(
            {
                "id": r["m_id"],
                "title": r["title"],
                "poster_path": r["poster_path"],
                "release_date": r["release_date"],
            }
        )
        items.append({"review": _row_to_review(r, False), "movie": movie})
    return {"total": total, "page": page, "page_size": page_size, "items": items}


@router.get("/users/reviews")
def list_my_reviews(
    user=Depends(require_user),
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=50),
):
    offset = (page - 1) * page_size
    with db_session() as conn:
        total = conn.execute(
            "SELECT COUNT(*) as c FROM reviews WHERE user_id = ?", (user["id"],)
        ).fetchone()["c"]
        rows = conn.execute(
            f"""
            SELECT rv.*, u.username, u.nickname, rt.score,
                   m.id as m_id, m.title, m.poster_path, m.release_date,
                   m.vote_average, m.original_language
            FROM reviews rv
            JOIN users u ON u.id = rv.user_id
            LEFT JOIN ratings rt ON rt.user_id = rv.user_id AND rt.movie_id = rv.movie_id
            JOIN movies m ON m.id = rv.movie_id
            WHERE rv.user_id = ?
            ORDER BY rv.updated_at DESC
            LIMIT ? OFFSET ?
            """,
            (user["id"], page_size, offset),
        ).fetchall()
    items = []
    for r in rows:
        movie = enrich_poster(
            {
                "id": r["m_id"],
                "title": r["title"],
                "poster_path": r["poster_path"],
                "release_date": r["release_date"],
                "vote_average": r["vote_average"],
                "original_language": r["original_language"],
            }
        )
        items.append({
            "review": _row_to_review(r, False),
            "movie": movie,
        })
    return {"total": total, "page": page, "page_size": page_size, "items": items}
