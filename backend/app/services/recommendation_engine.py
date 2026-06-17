"""
混合推荐引擎：内容过滤 + 物品协同过滤 + 流行度/新鲜度 + MMR 多样性。
Top-N 热门电影内容相似度预热；冷门电影按需计算。
"""

from __future__ import annotations

import json
import math
from collections import defaultdict
from datetime import datetime, timezone

import numpy as np
from scipy.sparse import csr_matrix
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity

from ..database import db_session, row_to_movie

LIST_MOVIE_COLS = (
    "id, title, poster_path, vote_average, vote_count, "
    "release_date, original_language, popularity, genres, director, overview, keywords"
)

TOP_WARM = 200
CONTENT_TOP_K = 40
CF_TOP_K = 30
MMR_LAMBDA = 0.72

W_CONTENT = 0.4
W_CF = 0.4
W_POP = 0.2


def _parse_genres(movie: dict) -> set[str]:
    g = movie.get("genres") or []
    if isinstance(g, str):
        try:
            g = json.loads(g)
        except json.JSONDecodeError:
            return set()
    return {x.get("name", "") for x in g if x.get("name")}


def _movie_text(m: dict) -> str:
    genres = " ".join(x.get("name", "") for x in (m.get("genres") or []) if isinstance(m.get("genres"), list))
    keywords = " ".join(
        x.get("name", "") for x in (m.get("keywords") or []) if isinstance(m.get("keywords"), list)
    )
    return f"{m.get('title', '')} {genres} {keywords} {(m.get('overview') or '')[:200]}"


def _freshness_factor(release_date: str | None, half_life_years: float = 8.0) -> float:
    if not release_date or len(release_date) < 4:
        return 0.85
    try:
        year = int(release_date[:4])
    except ValueError:
        return 0.85
    age = max(0, datetime.now(timezone.utc).year - year)
    return 0.5 + 0.5 * math.exp(-age / half_life_years)


def _popularity_score(m: dict) -> float:
    pop = float(m.get("popularity") or 0)
    vote = float(m.get("vote_average") or 0)
    votes = float(m.get("vote_count") or 0)
    trust = min(1.0, math.log1p(votes) / math.log1p(500))
    fresh = _freshness_factor(m.get("release_date"))
    return pop * fresh * (0.6 + 0.4 * (vote / 10.0)) * trust


def _diversity_sim(a: dict, b: dict) -> float:
    ga, gb = _parse_genres(a), _parse_genres(b)
    if not ga or not gb:
        jaccard = 0.0
    else:
        inter = len(ga & gb)
        union = len(ga | gb)
        jaccard = inter / union if union else 0.0
    director_penalty = 0.35 if a.get("director") and a.get("director") == b.get("director") else 0.0
    return min(1.0, jaccard + director_penalty)


def mmr_rerank(candidates: list[dict], limit: int, lambda_: float = MMR_LAMBDA) -> list[dict]:
    if len(candidates) <= limit:
        return candidates
    selected: list[dict] = []
    pool = candidates[:]
    pool.sort(key=lambda x: x.get("_score", 0), reverse=True)
    while pool and len(selected) < limit:
        best_idx = 0
        best_mmr = -1e9
        for i, c in enumerate(pool):
            rel = c.get("_score", 0)
            if selected:
                max_sim = max(_diversity_sim(c, s) for s in selected)
            else:
                max_sim = 0.0
            mmr = lambda_ * rel - (1 - lambda_) * max_sim
            if mmr > best_mmr:
                best_mmr = mmr
                best_idx = i
        selected.append(pool.pop(best_idx))
    for m in selected:
        m.pop("_score", None)
    return selected


class HybridRecommendationEngine:
    _movies_by_id: dict[int, dict] = {}
    _movie_ids: list[int] = []
    _id_to_idx: dict[int, int] = {}
    _content_matrix: csr_matrix | None = None
    _warm_ids: set[int] = set()
    _warm_neighbors: dict[int, list[tuple[int, float]]] = {}
    _item_cf_neighbors: dict[int, list[tuple[int, float]]] = {}
    _item_cf_built: bool = False
    _vectorizer: TfidfVectorizer | None = None
    _popular_cache: list[dict] | None = None
    _max_pop_score: float = 1.0
    _warm_ready: bool = False
    _movies_full_loaded: bool = False

    @classmethod
    def is_warm(cls) -> bool:
        return cls._warm_ready

    @classmethod
    def invalidate(cls) -> None:
        cls._movies_by_id = {}
        cls._movie_ids = []
        cls._id_to_idx = {}
        cls._content_matrix = None
        cls._warm_ids = set()
        cls._warm_neighbors = {}
        cls._item_cf_neighbors = {}
        cls._item_cf_built = False
        cls._vectorizer = None
        cls._popular_cache = None
        cls._max_pop_score = 1.0
        cls._warm_ready = False
        cls._movies_full_loaded = False

    @classmethod
    def _ensure_movies(cls) -> None:
        if cls._movies_full_loaded and cls._movies_by_id:
            return
        with db_session() as conn:
            rows = conn.execute("SELECT * FROM movies").fetchall()
        for r in rows:
            m = row_to_movie(r)
            cls._movies_by_id[m["id"]] = m
        cls._movie_ids = list(cls._movies_by_id.keys())
        cls._movies_full_loaded = True

    @classmethod
    def _build_content_index(cls) -> None:
        cls._ensure_movies()
        if cls._content_matrix is not None and len(cls._id_to_idx) == len(cls._movie_ids):
            return
        cls._content_matrix = None
        cls._id_to_idx = {}
        cls._warm_neighbors = {}
        texts = []
        ids = []
        for mid in cls._movie_ids:
            texts.append(_movie_text(cls._movies_by_id[mid]))
            ids.append(mid)
        cls._vectorizer = TfidfVectorizer(max_features=5000, stop_words="english")
        matrix = cls._vectorizer.fit_transform(texts)
        cls._content_matrix = matrix
        cls._id_to_idx = {mid: i for i, mid in enumerate(ids)}

    @classmethod
    def _top_popular_ids(cls, n: int = TOP_WARM) -> list[int]:
        ranked = sorted(
            cls._movies_by_id.values(),
            key=lambda m: (_popularity_score(m), float(m.get("vote_average") or 0)),
            reverse=True,
        )
        return [m["id"] for m in ranked[:n]]

    @classmethod
    def _refresh_popular_cache(cls, limit: int = 12) -> list[dict]:
        with db_session() as conn:
            rows = conn.execute(
                f"""
                SELECT {LIST_MOVIE_COLS} FROM movies
                WHERE vote_count >= 20
                ORDER BY popularity DESC, vote_average DESC
                LIMIT ?
                """,
                (max(limit * 4, 48),),
            ).fetchall()
        movies = [row_to_movie(r) for r in rows]
        ranked = sorted(movies, key=_popularity_score, reverse=True)
        cls._popular_cache = ranked[: max(limit, 12)]
        if cls._popular_cache:
            cls._max_pop_score = max(_popularity_score(m) for m in cls._popular_cache) or 1.0
        for m in cls._popular_cache:
            cls._movies_by_id.setdefault(m["id"], m)
        return cls._popular_cache[:limit]

    @classmethod
    def warm_up(cls) -> None:
        cls._build_content_index()
        if cls._content_matrix is None:
            return
        warm_list = cls._top_popular_ids(TOP_WARM)
        cls._warm_ids = set(warm_list)
        warm_idx = [cls._id_to_idx[mid] for mid in warm_list if mid in cls._id_to_idx]
        if not warm_idx:
            return
        warm_vectors = cls._content_matrix[warm_idx]
        sims = cosine_similarity(warm_vectors, cls._content_matrix, dense_output=True)
        for row_i, mid in enumerate(warm_list):
            if mid not in cls._id_to_idx:
                continue
            row = sims[row_i]
            ranked = np.argsort(row)[::-1]
            neighbors: list[tuple[int, float]] = []
            for col in ranked:
                other_id = cls._movie_ids[col]
                if other_id == mid:
                    continue
                score = float(row[col])
                if score <= 0.01:
                    break
                neighbors.append((other_id, score))
                if len(neighbors) >= CONTENT_TOP_K:
                    break
            cls._warm_neighbors[mid] = neighbors
        cls._build_item_cf()
        cls._refresh_popular_cache(12)
        cls._warm_ready = True

    @classmethod
    def _ensure_movie_ids(cls, ids: list[int]) -> None:
        missing = [i for i in ids if i not in cls._movies_by_id]
        if not missing:
            return
        placeholders = ",".join("?" * len(missing))
        with db_session() as conn:
            rows = conn.execute(
                f"SELECT {LIST_MOVIE_COLS} FROM movies WHERE id IN ({placeholders})",
                missing,
            ).fetchall()
        for r in rows:
            m = row_to_movie(r)
            cls._movies_by_id[m["id"]] = m

    @classmethod
    def _build_item_cf(cls) -> None:
        if cls._item_cf_built:
            return
        item_users: dict[int, dict[int, float]] = defaultdict(dict)
        with db_session() as conn:
            for row in conn.execute("SELECT user_id, movie_id, score FROM ratings").fetchall():
                w = float(row["score"]) / 10.0
                item_users[row["movie_id"]][row["user_id"]] = max(
                    item_users[row["movie_id"]].get(row["user_id"], 0), w
                )
            for row in conn.execute("SELECT user_id, movie_id FROM favorites").fetchall():
                item_users[row["movie_id"]][row["user_id"]] = max(
                    item_users[row["movie_id"]].get(row["user_id"], 0), 0.75
                )
        if not item_users:
            cls._item_cf_built = True
            return
        items = list(item_users.keys())
        item_norms = {i: math.sqrt(sum(v * v for v in item_users[i].values())) or 1.0 for i in items}
        co_counts: dict[int, dict[int, float]] = defaultdict(lambda: defaultdict(float))
        user_items: dict[int, list[tuple[int, float]]] = defaultdict(list)
        for mid, users in item_users.items():
            for uid, w in users.items():
                user_items[uid].append((mid, w))
        for uid, pairs in user_items.items():
            for i in range(len(pairs)):
                mi, wi = pairs[i]
                for j in range(i + 1, len(pairs)):
                    mj, wj = pairs[j]
                    co_counts[mi][mj] += wi * wj
                    co_counts[mj][mi] += wi * wj
        for mid in items:
            row = co_counts.get(mid, {})
            if not row:
                continue
            norm_i = item_norms[mid]
            scored: list[tuple[int, float]] = []
            for other, co in row.items():
                if other == mid:
                    continue
                sim = co / (norm_i * item_norms[other])
                if sim > 0.02:
                    scored.append((other, sim))
            scored.sort(key=lambda x: x[1], reverse=True)
            cls._item_cf_neighbors[mid] = scored[:CF_TOP_K]
        cls._item_cf_built = True

    @classmethod
    def _content_similarities(cls, movie_id: int, top_k: int = CONTENT_TOP_K) -> dict[int, float]:
        cls._build_content_index()
        if movie_id in cls._warm_neighbors:
            return dict(cls._warm_neighbors[movie_id][:top_k])
        if movie_id not in cls._id_to_idx or cls._content_matrix is None:
            return {}
        idx = cls._id_to_idx[movie_id]
        sims = cosine_similarity(cls._content_matrix[idx], cls._content_matrix).flatten()
        ranked = np.argsort(sims)[::-1]
        out: dict[int, float] = {}
        for col in ranked:
            mid = cls._movie_ids[col]
            if mid == movie_id:
                continue
            s = float(sims[col])
            if s <= 0.01:
                break
            out[mid] = s
            if len(out) >= top_k:
                break
        return out

    @classmethod
    def _cf_similarities(cls, movie_id: int) -> dict[int, float]:
        cls._build_item_cf()
        return dict(cls._item_cf_neighbors.get(movie_id, []))

    @classmethod
    def _hybrid_from_seeds(
        cls,
        seed_ids: list[int],
        exclude: set[int],
        limit: int,
        genre_boost: set[str] | None = None,
        penalize_ids: set[int] | None = None,
    ) -> list[dict]:
        cls._build_content_index()
        cls._build_item_cf()
        cls._ensure_movie_ids(seed_ids)
        if not seed_ids:
            return []
        has_cf = bool(cls._item_cf_neighbors) and len(seed_ids) > 0
        interaction_count = len(seed_ids)
        w_c, w_cf, w_p = W_CONTENT, W_CF, W_POP
        if not has_cf or interaction_count < 2:
            w_c, w_cf, w_p = 0.55, 0.15, 0.30
        elif interaction_count < 5:
            w_c, w_cf, w_p = 0.48, 0.32, 0.20

        agg: dict[int, float] = defaultdict(float)
        penalty_genres: set[str] = set()
        if penalize_ids:
            cls._ensure_movie_ids(list(penalize_ids))
            for pid in penalize_ids:
                m = cls._movies_by_id.get(pid)
                if m:
                    penalty_genres |= _parse_genres(m)

        for sid in seed_ids:
            if sid not in cls._movies_by_id:
                continue
            for oid, s in cls._content_similarities(sid, CONTENT_TOP_K).items():
                if oid not in exclude:
                    agg[oid] += w_c * s
            for oid, s in cls._cf_similarities(sid).items():
                if oid not in exclude:
                    agg[oid] += w_cf * s

        max_pop = cls._max_pop_score or 1.0
        for mid in list(agg.keys()):
            m = cls._movies_by_id.get(mid)
            if not m:
                continue
            agg[mid] += w_p * (_popularity_score(m) / max_pop)
            if genre_boost and _parse_genres(m) & genre_boost:
                agg[mid] += 0.12
            if penalty_genres and _parse_genres(m) & penalty_genres:
                agg[mid] *= 0.35

        for mid in list(agg.keys()):
            if mid in exclude:
                del agg[mid]

        candidates = []
        for mid, score in agg.items():
            m = cls._movies_by_id.get(mid)
            if not m:
                continue
            candidates.append({**m, "_score": score})
        candidates.sort(key=lambda x: x["_score"], reverse=True)
        return mmr_rerank(candidates[: max(limit * 4, 40)], limit)

    @classmethod
    def similar_movies(cls, movie_id: int, limit: int = 8) -> list[dict]:
        cls._ensure_movies()
        cls._build_content_index()
        cls._build_item_cf()
        if movie_id not in cls._movies_by_id:
            cls._ensure_movie_ids([movie_id])
        if movie_id not in cls._id_to_idx:
            cls._content_matrix = None
            cls._build_content_index()
        if movie_id not in cls._id_to_idx:
            return []
        cf_sparse = movie_id not in cls._item_cf_neighbors or len(cls._item_cf_neighbors.get(movie_id, [])) < 3
        w_c, w_cf = (0.55, 0.15) if cf_sparse else (W_CONTENT, W_CF)
        combined: dict[int, float] = defaultdict(float)
        for oid, s in cls._content_similarities(movie_id).items():
            combined[oid] += w_c * s
        for oid, s in cls._cf_similarities(movie_id).items():
            combined[oid] += w_cf * s
        max_pop = cls._max_pop_score or 1.0
        for oid in list(combined.keys()):
            m = cls._movies_by_id.get(oid)
            if m:
                combined[oid] += W_POP * (_popularity_score(m) / max_pop)
            else:
                combined[oid] += W_POP * 0.5
        candidates = [
            {**cls._movies_by_id[mid], "_score": sc}
            for mid, sc in combined.items()
            if mid != movie_id and mid in cls._movies_by_id
        ]
        candidates.sort(key=lambda x: x["_score"], reverse=True)
        return mmr_rerank(candidates[: max(limit * 3, 24)], limit)

    @classmethod
    def popular(cls, limit: int = 12) -> list[dict]:
        if cls._popular_cache and len(cls._popular_cache) >= limit:
            return cls._popular_cache[:limit]
        return cls._refresh_popular_cache(limit)[:limit]

    @classmethod
    def by_genres(cls, genres: list[str], limit: int = 12) -> list[dict]:
        if not genres:
            return cls.popular(limit)
        genre_set = set(genres)
        conditions = " OR ".join(["genres LIKE ?"] * len(genre_set))
        params = [f'%"name": "{g}"%' for g in genre_set]
        with db_session() as conn:
            rows = conn.execute(
                f"""
                SELECT {LIST_MOVIE_COLS} FROM movies
                WHERE {conditions}
                ORDER BY vote_average DESC, popularity DESC
                LIMIT ?
                """,
                [*params, limit * 4],
            ).fetchall()
        matched = [row_to_movie(r) for r in rows]
        if not matched:
            return cls.popular(limit)
        for m in matched:
            cls._movies_by_id.setdefault(m["id"], m)
        candidates = [{**m, "_score": _popularity_score(m)} for m in matched]
        return mmr_rerank(candidates, limit)

    @classmethod
    def by_genre(cls, genre: str, limit: int = 12) -> list[dict]:
        return cls.by_genres([genre], limit)

    @classmethod
    def _user_profile(cls, user_id: int) -> tuple[list[int], set[str], set[int]]:
        """返回 (正样本种子, 偏好体裁, 需排除的电影 id)。"""
        seeds: list[int] = []
        genres: set[str] = set()
        exclude: set[int] = set()
        with db_session() as conn:
            user = conn.execute(
                "SELECT favorite_genres FROM users WHERE id = ?", (user_id,)
            ).fetchone()
            if user and user["favorite_genres"]:
                try:
                    for g in json.loads(user["favorite_genres"]):
                        if g:
                            genres.add(g)
                except json.JSONDecodeError:
                    pass
            for row in conn.execute(
                """
                SELECT movie_id FROM favorites WHERE user_id = ?
                ORDER BY created_at DESC LIMIT 10
                """,
                (user_id,),
            ).fetchall():
                mid = row["movie_id"]
                if mid not in seeds:
                    seeds.append(mid)
                exclude.add(mid)
            for row in conn.execute(
                """
                SELECT movie_id, score FROM ratings WHERE user_id = ?
                ORDER BY created_at DESC
                """,
                (user_id,),
            ).fetchall():
                mid = row["movie_id"]
                score = float(row["score"])
                exclude.add(mid)
                if score >= 7 and mid not in seeds:
                    seeds.append(mid)
                elif score < 5:
                    # 低分电影：排除本身，并降低与其相似体裁的权重（在 hybrid 中额外处理）
                    exclude.add(mid)
        return seeds[:12], genres, exclude

    @classmethod
    def _user_seed_ids(cls, user_id: int) -> tuple[list[int], set[str]]:
        seeds, genres, _ = cls._user_profile(user_id)
        return seeds, genres

    @classmethod
    def personalized(cls, user_id: int, limit: int = 12) -> list[dict]:
        seeds, genres, exclude = cls._user_profile(user_id)
        low_rated = set()
        with db_session() as conn:
            for row in conn.execute(
                "SELECT movie_id FROM ratings WHERE user_id = ? AND score < 5",
                (user_id,),
            ).fetchall():
                low_rated.add(row["movie_id"])

        if not cls._warm_ready:
            items = cls.by_genres(list(genres)[:5], limit) if genres else cls.popular(limit)
            return [m for m in items if m.get("id") not in exclude][:limit]

        if seeds:
            return cls._hybrid_from_seeds(
                seeds,
                exclude,
                limit,
                genre_boost=genres or None,
                penalize_ids=low_rated or None,
            )
        if genres:
            candidates = cls.by_genres(list(genres)[:5], limit * 2)
            filtered = [m for m in candidates if m.get("id") not in exclude]
            return filtered[:limit]
        popular = cls.popular(limit * 2)
        return [m for m in popular if m.get("id") not in exclude][:limit]

    @classmethod
    def slim_movie(cls, m: dict) -> dict:
        return {k: m[k] for k in (
            "id", "title", "poster_path", "vote_average", "vote_count",
            "release_date", "original_language", "popularity",
        ) if k in m or k in ("id", "title")}
