import json
from collections import Counter
from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field

from ..auth import require_user
from ..config import TMDB_IMAGE_BASE
from ..database import db_session, row_to_movie
from ..routers.movies import enrich_poster
from ..services.cache import invalidate_user_recommendations

router = APIRouter(prefix="/users", tags=["users"])


class RatingRequest(BaseModel):
    movie_id: int
    score: float = Field(ge=0.5, le=10)


class ProfileUpdate(BaseModel):
    nickname: str = ""
    favorite_genres: list[str] = []


@router.post("/favorites/{movie_id}")
def add_favorite(movie_id: int, user=Depends(require_user)):
    with db_session() as conn:
        if not conn.execute("SELECT id FROM movies WHERE id = ?", (movie_id,)).fetchone():
            raise HTTPException(404, "电影不存在")
        conn.execute(
            "INSERT OR IGNORE INTO favorites (user_id, movie_id) VALUES (?, ?)",
            (user["id"], movie_id),
        )
    invalidate_user_recommendations(user["id"])
    return {"message": "已收藏"}


@router.delete("/favorites/{movie_id}")
def remove_favorite(movie_id: int, user=Depends(require_user)):
    with db_session() as conn:
        conn.execute("DELETE FROM favorites WHERE user_id = ? AND movie_id = ?", (user["id"], movie_id))
    invalidate_user_recommendations(user["id"])
    return {"message": "已取消收藏"}


@router.get("/favorites")
def list_favorites(user=Depends(require_user)):
    with db_session() as conn:
        rows = conn.execute(
            """
            SELECT m.* FROM favorites f JOIN movies m ON m.id = f.movie_id
            WHERE f.user_id = ? ORDER BY f.created_at DESC
            """,
            (user["id"],),
        ).fetchall()
    return {"items": [enrich_poster(row_to_movie(r)) for r in rows]}


@router.post("/ratings")
def rate_movie(body: RatingRequest, user=Depends(require_user)):
    with db_session() as conn:
        if not conn.execute("SELECT id FROM movies WHERE id = ?", (body.movie_id,)).fetchone():
            raise HTTPException(404, "电影不存在")
        conn.execute(
            """
            INSERT INTO ratings (user_id, movie_id, score) VALUES (?, ?, ?)
            ON CONFLICT(user_id, movie_id) DO UPDATE SET score = excluded.score
            """,
            (user["id"], body.movie_id, body.score),
        )
    invalidate_user_recommendations(user["id"])
    return {"message": "评分成功"}


@router.get("/ratings")
def list_ratings(user=Depends(require_user)):
    with db_session() as conn:
        rows = conn.execute(
            """
            SELECT m.*, r.score, r.created_at as rated_at FROM ratings r
            JOIN movies m ON m.id = r.movie_id
            WHERE r.user_id = ? ORDER BY r.created_at DESC
            """,
            (user["id"],),
        ).fetchall()
    items = []
    for r in rows:
        movie = enrich_poster(row_to_movie(r))
        movie["user_score"] = r["score"]
        items.append(movie)
    return {"items": items}


def _parse_movie_genres(raw) -> list[str]:
    if not raw:
        return []
    if isinstance(raw, str):
        try:
            raw = json.loads(raw)
        except json.JSONDecodeError:
            return []
    if not isinstance(raw, list):
        return []
    return [g.get("name", "") for g in raw if isinstance(g, dict) and g.get("name")]


@router.get("/profile/stats")
def profile_stats(user=Depends(require_user)):
    with db_session() as conn:
        fav_count = conn.execute(
            "SELECT COUNT(*) as c FROM favorites WHERE user_id = ?", (user["id"],)
        ).fetchone()["c"]
        hist_count = conn.execute(
            "SELECT COUNT(DISTINCT movie_id) as c FROM browse_history WHERE user_id = ?",
            (user["id"],),
        ).fetchone()["c"]
        review_count = conn.execute(
            "SELECT COUNT(*) as c FROM reviews WHERE user_id = ?", (user["id"],)
        ).fetchone()["c"]
        rows = conn.execute(
            """
            SELECT m.genres, m.release_date, r.score
            FROM ratings r JOIN movies m ON m.id = r.movie_id
            WHERE r.user_id = ?
            """,
            (user["id"],),
        ).fetchall()

    scores = [float(r["score"]) for r in rows]
    rating_count = len(scores)
    avg_score = round(sum(scores) / rating_count, 2) if rating_count else 0.0
    high_count = sum(1 for s in scores if s >= 7)
    low_count = sum(1 for s in scores if s < 5)

    score_bins = Counter()
    for s in scores:
        bucket = int(s)
        score_bins[f"{bucket}-{bucket + 1}"] += 1

    genre_counter: Counter = Counter()
    year_counter: Counter = Counter()
    for r in rows:
        for g in _parse_movie_genres(r["genres"]):
            genre_counter[g] += 1
        rd = r["release_date"] or ""
        if len(rd) >= 4:
            try:
                decade = (int(rd[:4]) // 10) * 10
                year_counter[f"{decade}s"] += 1
            except ValueError:
                pass

    return {
        "favorites_count": fav_count,
        "ratings_count": rating_count,
        "reviews_count": review_count,
        "history_count": hist_count,
        "avg_score": avg_score,
        "high_rated_count": high_count,
        "low_rated_count": low_count,
        "score_distribution": [
            {"range": k, "count": v}
            for k, v in sorted(score_bins.items(), key=lambda x: int(x[0].split("-")[0]))
        ],
        "genre_breakdown": [
            {"genre": g, "count": c} for g, c in genre_counter.most_common(8)
        ],
        "decade_breakdown": [
            {"decade": d, "count": c}
            for d, c in sorted(year_counter.items(), key=lambda x: x[0])
        ],
    }


@router.get("/history")
def browse_history(user=Depends(require_user)):
    with db_session() as conn:
        rows = conn.execute(
            """
            SELECT m.*, latest.viewed_at
            FROM (
                SELECT movie_id, MAX(viewed_at) AS viewed_at
                FROM browse_history
                WHERE user_id = ?
                GROUP BY movie_id
            ) latest
            JOIN movies m ON m.id = latest.movie_id
            ORDER BY latest.viewed_at DESC
            LIMIT 50
            """,
            (user["id"],),
        ).fetchall()
    return {"items": [enrich_poster(row_to_movie(r)) for r in rows]}


@router.put("/profile")
def update_profile(body: ProfileUpdate, user=Depends(require_user)):
    with db_session() as conn:
        conn.execute(
            "UPDATE users SET nickname = ?, favorite_genres = ? WHERE id = ?",
            (body.nickname or user["nickname"], json.dumps(body.favorite_genres[:5]), user["id"]),
        )
    invalidate_user_recommendations(user["id"])
    return {"message": "资料已更新"}


@router.get("/favorites/check/{movie_id}")
def check_favorite(movie_id: int, user=Depends(require_user)):
    with db_session() as conn:
        row = conn.execute(
            "SELECT id FROM favorites WHERE user_id = ? AND movie_id = ?",
            (user["id"], movie_id),
        ).fetchone()
    return {"favorited": bool(row)}
