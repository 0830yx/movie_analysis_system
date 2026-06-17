from fastapi import APIRouter, Depends, Query

from ..auth import get_current_user, require_user
from ..config import CACHE_TTL_PERSONAL, CACHE_TTL_POPULAR
from ..routers.movies import enrich_poster
from ..services.cache import (
    cache_get,
    cache_set,
    home_recommend_key,
    popular_recommend_key,
    user_recommend_key,
)
from ..services.recommendation import RecommendationService
from ..services.recommendation_engine import HybridRecommendationEngine

router = APIRouter(prefix="/recommend", tags=["recommend"])


def _slim_enrich_list(movies: list[dict]) -> list[dict]:
    return [enrich_poster(HybridRecommendationEngine.slim_movie(m)) for m in movies]


def warm_popular_cache(limit: int = 12) -> None:
    """启动时预热热门推荐 Redis 缓存，首屏无需等待混合引擎 warm_up。"""
    _cached_popular(limit)


def _enrich_list(movies: list[dict]) -> list[dict]:
    return _slim_enrich_list(movies)


def _cached_popular(limit: int) -> list[dict]:
    key = popular_recommend_key(limit)
    cached = cache_get(key)
    if cached is not None:
        return cached
    items = _enrich_list(RecommendationService.popular(limit))
    cache_set(key, items, CACHE_TTL_POPULAR)
    return items


def _cached_personal(user_id: int, limit: int) -> list[dict]:
    if not HybridRecommendationEngine.is_warm():
        return _enrich_list(RecommendationService.personalized(user_id, limit))
    key = user_recommend_key(user_id)
    cached = cache_get(key)
    if cached is not None:
        return cached
    items = _enrich_list(RecommendationService.personalized(user_id, limit))
    cache_set(key, items, CACHE_TTL_PERSONAL)
    return items


@router.get("/popular")
def popular(limit: int = Query(12, ge=1, le=50)):
    return {"items": _cached_popular(limit)}


@router.get("/similar/{movie_id}")
def similar(movie_id: int, limit: int = Query(8, ge=1, le=20)):
    return {"items": _enrich_list(RecommendationService.similar_movies(movie_id, limit))}


@router.get("/genre/{genre}")
def by_genre(genre: str, limit: int = Query(12, ge=1, le=50)):
    return {"items": _enrich_list(RecommendationService.by_genre(genre, limit))}


@router.get("/personal")
def personal(limit: int = Query(12, ge=1, le=50), user=Depends(require_user)):
    items = _cached_personal(user["id"], limit)
    return {"items": items}


@router.get("/home")
def home(user=Depends(get_current_user)):
    uid = user["id"] if user else None
    home_key = home_recommend_key(uid)
    cached_home = cache_get(home_key)
    if cached_home is not None:
        return cached_home

    popular_items = _cached_popular(8)
    personalized = _cached_personal(uid, 8) if uid else []
    payload = {"popular": popular_items, "personalized": personalized}
    cache_set(home_key, payload, CACHE_TTL_PERSONAL if uid else CACHE_TTL_POPULAR)
    return payload
