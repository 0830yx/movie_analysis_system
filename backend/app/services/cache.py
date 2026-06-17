"""Redis 缓存（可选）；未配置时回退到进程内 LRU。"""

from __future__ import annotations

import json
import time
from typing import Any, Optional

from ..config import REDIS_URL

_redis_client = None
_memory: dict[str, tuple[float, Any]] = {}


def _get_redis():
    global _redis_client
    if _redis_client is not None:
        return _redis_client
    if not REDIS_URL:
        return None
    try:
        import redis

        _redis_client = redis.from_url(
            REDIS_URL,
            decode_responses=True,
            protocol=2,
        )
        _redis_client.ping()
    except Exception:
        _redis_client = False
    return _redis_client if _redis_client is not False else None


def cache_get(key: str) -> Any | None:
    r = _get_redis()
    if r:
        try:
            raw = r.get(key)
            return json.loads(raw) if raw else None
        except Exception:
            pass
    entry = _memory.get(key)
    if not entry:
        return None
    expires_at, value = entry
    if time.time() > expires_at:
        _memory.pop(key, None)
        return None
    return value


def cache_set(key: str, value: Any, ttl_seconds: int) -> None:
    payload = json.dumps(value, ensure_ascii=False, default=str)
    r = _get_redis()
    if r:
        try:
            r.setex(key, ttl_seconds, payload)
            return
        except Exception:
            pass
    _memory[key] = (time.time() + ttl_seconds, value)


def cache_delete(key: str) -> None:
    r = _get_redis()
    if r:
        try:
            r.delete(key)
        except Exception:
            pass
    _memory.pop(key, None)


def cache_delete_prefix(prefix: str) -> None:
    r = _get_redis()
    if r:
        try:
            for k in r.scan_iter(match=f"{prefix}*"):
                r.delete(k)
        except Exception:
            pass
    to_del = [k for k in _memory if k.startswith(prefix)]
    for k in to_del:
        _memory.pop(k, None)


def user_recommend_key(user_id: int) -> str:
    return f"rec:personal:{user_id}"


def popular_recommend_key(limit: int) -> str:
    return f"rec:popular:{limit}"


def home_recommend_key(user_id: int | None) -> str:
    return f"rec:home:{user_id or 'guest'}"


def invalidate_user_recommendations(user_id: int) -> None:
    cache_delete(user_recommend_key(user_id))
    cache_delete(home_recommend_key(user_id))


def cache_backend_name() -> str:
    r = _get_redis()
    return "redis" if r else "memory"
