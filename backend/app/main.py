import threading

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from .database import init_db
from .routers import admin, analytics, auth, chat, movies, recommend, reviews, social, users, watchlists
from .services.cache import cache_backend_name
from .services.recommendation import RecommendationService
from .services.recommendation_engine import HybridRecommendationEngine

app = FastAPI(title="Movie Analysis System", version="1.0.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(auth.router, prefix="/api")
app.include_router(movies.router, prefix="/api")
app.include_router(recommend.router, prefix="/api")
app.include_router(analytics.router, prefix="/api")
app.include_router(users.router, prefix="/api")
app.include_router(chat.router, prefix="/api")
app.include_router(reviews.router, prefix="/api")
app.include_router(social.router, prefix="/api")
app.include_router(watchlists.router, prefix="/api")
app.include_router(admin.router, prefix="/api")


@app.on_event("startup")
def startup():
    init_db()
    # 确保浏览历史去重索引存在（兼容已运行的旧库）
    from .database import get_connection, _migrate_browse_history, _migrate_chat, _migrate_social

    conn = get_connection()
    try:
        _migrate_browse_history(conn)
        _migrate_chat(conn)
        _migrate_social(conn)
        conn.commit()
    finally:
        conn.close()

    def warm_recommend():
        try:
            from .routers.recommend import warm_popular_cache

            warm_popular_cache()
            RecommendationService.warm_up()
            warm_popular_cache()
        except Exception:
            pass

    threading.Thread(target=warm_recommend, daemon=True).start()


@app.get("/api/health")
def health():
    return {
        "status": "ok",
        "cache": cache_backend_name(),
        "recommend_warm": HybridRecommendationEngine.is_warm(),
    }
