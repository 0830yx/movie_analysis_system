import json
from fastapi import APIRouter, Depends, HTTPException, Query

from ..auth import get_current_user, require_user
from ..config import TMDB_IMAGE_BASE
from ..database import db_session, row_to_movie

router = APIRouter(prefix="/movies", tags=["movies"])


def enrich_poster(movie: dict) -> dict:
    if movie.get("poster_path"):
        movie["poster_url"] = f"{TMDB_IMAGE_BASE}{movie['poster_path']}"
    else:
        movie["poster_url"] = ""
    return movie


def record_browse_history(conn, user_id: int, movie_id: int) -> None:
    """记录浏览历史；兼容无唯一索引的旧数据库。"""
    conn.execute(
        "DELETE FROM browse_history WHERE user_id = ? AND movie_id = ?",
        (user_id, movie_id),
    )
    conn.execute(
        "INSERT INTO browse_history (user_id, movie_id) VALUES (?, ?)",
        (user_id, movie_id),
    )


@router.get("")
def list_movies(
    q: str = "",
    genre: str = "",
    min_rating: float = 0,
    year: str = "",
    sort: str = "popularity",
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
):
    conditions = ["1=1"]
    params: list = []
    if q:
        conditions.append("(title LIKE ? OR overview LIKE ? OR original_title LIKE ?)")
        params.extend([f"%{q}%", f"%{q}%", f"%{q}%"])
    if genre:
        conditions.append("genres LIKE ?")
        params.append(f'%"name": "{genre}"%')
    if min_rating > 0:
        conditions.append("vote_average >= ?")
        params.append(min_rating)
    if year:
        conditions.append("release_date LIKE ?")
        params.append(f"{year}%")

    sort_map = {
        "popularity": "popularity DESC",
        "rating": "vote_average DESC, vote_count DESC",
        "revenue": "revenue DESC",
        "date": "release_date DESC",
    }
    order = sort_map.get(sort, "popularity DESC")
    where = " AND ".join(conditions)

    with db_session() as conn:
        total = conn.execute(f"SELECT COUNT(*) as c FROM movies WHERE {where}", params).fetchone()["c"]
        offset = (page - 1) * page_size
        list_cols = (
            "id, title, poster_path, vote_average, vote_count, "
            "release_date, original_language, popularity"
        )
        rows = conn.execute(
            f"SELECT {list_cols} FROM movies WHERE {where} ORDER BY {order} LIMIT ? OFFSET ?",
            [*params, page_size, offset],
        ).fetchall()
        items = [enrich_poster(row_to_movie(r)) for r in rows]
    return {"total": total, "page": page, "page_size": page_size, "items": items}


@router.get("/genres")
def list_genres():
    with db_session() as conn:
        rows = conn.execute("SELECT genres FROM movies WHERE genres IS NOT NULL").fetchall()
    counter: dict[str, int] = {}
    for row in rows:
        try:
            for g in json.loads(row["genres"]):
                name = g.get("name")
                if name:
                    counter[name] = counter.get(name, 0) + 1
        except json.JSONDecodeError:
            continue
    return [{"name": k, "count": v} for k, v in sorted(counter.items(), key=lambda x: -x[1])]


@router.get("/{movie_id}")
def get_movie(movie_id: int, user=Depends(get_current_user)):
    with db_session() as conn:
        row = conn.execute("SELECT * FROM movies WHERE id = ?", (movie_id,)).fetchone()
        if not row:
            raise HTTPException(404, "电影不存在")
        if user:
            record_browse_history(conn, user["id"], movie_id)
        movie = enrich_poster(row_to_movie(row))
    return movie
