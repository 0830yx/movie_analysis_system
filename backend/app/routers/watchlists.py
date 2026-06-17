from fastapi import APIRouter, Depends, HTTPException, Query
from pydantic import BaseModel, Field

from ..auth import get_current_user, require_user
from ..database import db_session, row_to_movie
from ..routers.movies import enrich_poster
from ..services.social_helpers import user_brief

router = APIRouter(prefix="/watchlists", tags=["watchlists"])


class WatchlistCreate(BaseModel):
    title: str = Field(min_length=1, max_length=80)
    description: str = Field(default="", max_length=300)
    is_public: bool = True


class WatchlistUpdate(BaseModel):
    title: str | None = Field(default=None, min_length=1, max_length=80)
    description: str | None = Field(default=None, max_length=300)
    is_public: bool | None = None


class WatchlistItemNote(BaseModel):
    note: str = Field(default="", max_length=200)


def _row_to_watchlist(row, item_count: int = 0, saved: bool = False) -> dict:
    return {
        "id": row["id"],
        "user_id": row["user_id"],
        "title": row["title"],
        "description": row["description"] or "",
        "is_public": bool(row["is_public"]),
        "item_count": item_count,
        "saved": saved,
        "created_at": row["created_at"],
        "updated_at": row["updated_at"],
        "owner": user_brief(row) if "username" in row.keys() else None,
    }


def _get_watchlist(conn, watchlist_id: int):
    row = conn.execute(
        """
        SELECT w.*, u.username, u.nickname
        FROM watchlists w JOIN users u ON u.id = w.user_id
        WHERE w.id = ?
        """,
        (watchlist_id,),
    ).fetchone()
    return row


def _can_view(row, user: dict | None) -> bool:
    if bool(row["is_public"]):
        return True
    if user and user["id"] == row["user_id"]:
        return True
    return False


@router.get("")
def list_watchlists(user=Depends(require_user), mine: bool = Query(True)):
    with db_session() as conn:
        if mine:
            rows = conn.execute(
                """
                SELECT w.*, u.username, u.nickname,
                       (SELECT COUNT(*) FROM watchlist_items WHERE watchlist_id = w.id) as item_count
                FROM watchlists w JOIN users u ON u.id = w.user_id
                WHERE w.user_id = ?
                ORDER BY w.updated_at DESC
                """,
                (user["id"],),
            ).fetchall()
        else:
            rows = conn.execute(
                """
                SELECT w.*, u.username, u.nickname,
                       (SELECT COUNT(*) FROM watchlist_items WHERE watchlist_id = w.id) as item_count,
                       EXISTS(
                           SELECT 1 FROM watchlist_saves
                           WHERE user_id = ? AND watchlist_id = w.id
                       ) as saved
                FROM watchlists w JOIN users u ON u.id = w.user_id
                WHERE w.is_public = 1 AND w.user_id != ?
                ORDER BY w.updated_at DESC
                LIMIT 30
                """,
                (user["id"], user["id"]),
            ).fetchall()
    items = []
    for r in rows:
        saved = bool(r["saved"]) if "saved" in r.keys() else False
        wl = _row_to_watchlist(r, r["item_count"], saved)
        wl["owner"] = user_brief(r)
        items.append(wl)
    return {"items": items}


@router.get("/user/{user_id}")
def user_public_watchlists(user_id: int, viewer=Depends(get_current_user)):
    with db_session() as conn:
        if not conn.execute("SELECT id FROM users WHERE id = ?", (user_id,)).fetchone():
            raise HTTPException(404, "用户不存在")
        is_self = viewer and viewer["id"] == user_id
        if is_self:
            rows = conn.execute(
                """
                SELECT w.*, u.username, u.nickname,
                       (SELECT COUNT(*) FROM watchlist_items WHERE watchlist_id = w.id) as item_count
                FROM watchlists w JOIN users u ON u.id = w.user_id
                WHERE w.user_id = ?
                ORDER BY w.updated_at DESC
                """,
                (user_id,),
            ).fetchall()
        else:
            rows = conn.execute(
                """
                SELECT w.*, u.username, u.nickname,
                       (SELECT COUNT(*) FROM watchlist_items WHERE watchlist_id = w.id) as item_count,
                       CASE WHEN ? IS NOT NULL THEN EXISTS(
                           SELECT 1 FROM watchlist_saves
                           WHERE user_id = ? AND watchlist_id = w.id
                       ) ELSE 0 END as saved
                FROM watchlists w JOIN users u ON u.id = w.user_id
                WHERE w.user_id = ? AND w.is_public = 1
                ORDER BY w.updated_at DESC
                """,
                (viewer["id"] if viewer else None, viewer["id"] if viewer else -1, user_id),
            ).fetchall()
    items = []
    for r in rows:
        saved = bool(r["saved"]) if "saved" in r.keys() else False
        wl = _row_to_watchlist(r, r["item_count"], saved)
        wl["owner"] = user_brief(r)
        items.append(wl)
    return {"items": items}


@router.post("")
def create_watchlist(body: WatchlistCreate, user=Depends(require_user)):
    with db_session() as conn:
        cur = conn.execute(
            """
            INSERT INTO watchlists (user_id, title, description, is_public)
            VALUES (?, ?, ?, ?)
            """,
            (user["id"], body.title.strip(), body.description.strip(), 1 if body.is_public else 0),
        )
        wl_id = cur.lastrowid
        row = _get_watchlist(conn, wl_id)
    wl = _row_to_watchlist(row, 0)
    wl["owner"] = user_brief(row)
    return {"message": "片单已创建", "watchlist": wl}


@router.get("/{watchlist_id}")
def get_watchlist(watchlist_id: int, user=Depends(get_current_user)):
    with db_session() as conn:
        row = _get_watchlist(conn, watchlist_id)
        if not row:
            raise HTTPException(404, "片单不存在")
        if not _can_view(row, user):
            raise HTTPException(403, "片单为私密")
        item_count = conn.execute(
            "SELECT COUNT(*) as c FROM watchlist_items WHERE watchlist_id = ?",
            (watchlist_id,),
        ).fetchone()["c"]
        saved = False
        if user:
            saved = bool(
                conn.execute(
                    "SELECT 1 FROM watchlist_saves WHERE user_id = ? AND watchlist_id = ?",
                    (user["id"], watchlist_id),
                ).fetchone()
            )
        items_rows = conn.execute(
            """
            SELECT m.*, wi.note, wi.added_at
            FROM watchlist_items wi
            JOIN movies m ON m.id = wi.movie_id
            WHERE wi.watchlist_id = ?
            ORDER BY wi.added_at DESC
            """,
            (watchlist_id,),
        ).fetchall()
    wl = _row_to_watchlist(row, item_count, saved)
    wl["owner"] = user_brief(row)
    movies = []
    for r in items_rows:
        m = enrich_poster(row_to_movie(r))
        m["note"] = r["note"] or ""
        m["added_at"] = r["added_at"]
        movies.append(m)
    return {"watchlist": wl, "movies": movies}


@router.put("/{watchlist_id}")
def update_watchlist(watchlist_id: int, body: WatchlistUpdate, user=Depends(require_user)):
    with db_session() as conn:
        row = conn.execute(
            "SELECT user_id FROM watchlists WHERE id = ?", (watchlist_id,)
        ).fetchone()
        if not row:
            raise HTTPException(404, "片单不存在")
        if row["user_id"] != user["id"]:
            raise HTTPException(403, "无权修改")
        updates = []
        params = []
        if body.title is not None:
            updates.append("title = ?")
            params.append(body.title.strip())
        if body.description is not None:
            updates.append("description = ?")
            params.append(body.description.strip())
        if body.is_public is not None:
            updates.append("is_public = ?")
            params.append(1 if body.is_public else 0)
        if updates:
            updates.append("updated_at = datetime('now')")
            params.append(watchlist_id)
            conn.execute(
                f"UPDATE watchlists SET {', '.join(updates)} WHERE id = ?",
                params,
            )
    return {"message": "片单已更新"}


@router.delete("/{watchlist_id}")
def delete_watchlist(watchlist_id: int, user=Depends(require_user)):
    with db_session() as conn:
        row = conn.execute(
            "SELECT user_id FROM watchlists WHERE id = ?", (watchlist_id,)
        ).fetchone()
        if not row:
            raise HTTPException(404, "片单不存在")
        if row["user_id"] != user["id"] and not user.get("is_admin"):
            raise HTTPException(403, "无权删除")
        conn.execute("DELETE FROM watchlist_saves WHERE watchlist_id = ?", (watchlist_id,))
        conn.execute("DELETE FROM watchlist_items WHERE watchlist_id = ?", (watchlist_id,))
        conn.execute("DELETE FROM watchlists WHERE id = ?", (watchlist_id,))
    return {"message": "片单已删除"}


@router.post("/{watchlist_id}/movies/{movie_id}")
def add_to_watchlist(
    watchlist_id: int,
    movie_id: int,
    body: WatchlistItemNote | None = None,
    user=Depends(require_user),
):
    note = (body.note if body else "") or ""
    with db_session() as conn:
        row = conn.execute(
            "SELECT user_id FROM watchlists WHERE id = ?", (watchlist_id,)
        ).fetchone()
        if not row:
            raise HTTPException(404, "片单不存在")
        if row["user_id"] != user["id"]:
            raise HTTPException(403, "无权修改")
        if not conn.execute("SELECT id FROM movies WHERE id = ?", (movie_id,)).fetchone():
            raise HTTPException(404, "电影不存在")
        conn.execute(
            """
            INSERT INTO watchlist_items (watchlist_id, movie_id, note)
            VALUES (?, ?, ?)
            ON CONFLICT(watchlist_id, movie_id) DO UPDATE SET note = excluded.note
            """,
            (watchlist_id, movie_id, note.strip()),
        )
        conn.execute(
            "UPDATE watchlists SET updated_at = datetime('now') WHERE id = ?",
            (watchlist_id,),
        )
    return {"message": "已加入片单"}


@router.delete("/{watchlist_id}/movies/{movie_id}")
def remove_from_watchlist(watchlist_id: int, movie_id: int, user=Depends(require_user)):
    with db_session() as conn:
        row = conn.execute(
            "SELECT user_id FROM watchlists WHERE id = ?", (watchlist_id,)
        ).fetchone()
        if not row:
            raise HTTPException(404, "片单不存在")
        if row["user_id"] != user["id"]:
            raise HTTPException(403, "无权修改")
        conn.execute(
            "DELETE FROM watchlist_items WHERE watchlist_id = ? AND movie_id = ?",
            (watchlist_id, movie_id),
        )
        conn.execute(
            "UPDATE watchlists SET updated_at = datetime('now') WHERE id = ?",
            (watchlist_id,),
        )
    return {"message": "已从片单移除"}


@router.post("/{watchlist_id}/save")
def save_watchlist(watchlist_id: int, user=Depends(require_user)):
    with db_session() as conn:
        row = _get_watchlist(conn, watchlist_id)
        if not row:
            raise HTTPException(404, "片单不存在")
        if not bool(row["is_public"]):
            raise HTTPException(403, "无法收藏私密片单")
        if row["user_id"] == user["id"]:
            raise HTTPException(400, "不能收藏自己的片单")
        conn.execute(
            "INSERT OR IGNORE INTO watchlist_saves (user_id, watchlist_id) VALUES (?, ?)",
            (user["id"], watchlist_id),
        )
    return {"message": "已收藏片单", "saved": True}


@router.delete("/{watchlist_id}/save")
def unsave_watchlist(watchlist_id: int, user=Depends(require_user)):
    with db_session() as conn:
        conn.execute(
            "DELETE FROM watchlist_saves WHERE user_id = ? AND watchlist_id = ?",
            (user["id"], watchlist_id),
        )
    return {"message": "已取消收藏", "saved": False}
