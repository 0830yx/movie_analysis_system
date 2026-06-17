"""推荐与聊天服务门面（实现见 recommendation_engine）。"""

from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

from ..database import db_session
from .recommendation_engine import HybridRecommendationEngine

ROOT = Path(__file__).resolve().parent.parent.parent.parent


class RecommendationService:
    @classmethod
    def invalidate_cache(cls) -> None:
        HybridRecommendationEngine.invalidate()

    @classmethod
    def warm_up(cls) -> None:
        HybridRecommendationEngine.warm_up()

    @classmethod
    def similar_movies(cls, movie_id: int, limit: int = 10) -> list[dict]:
        return HybridRecommendationEngine.similar_movies(movie_id, limit)

    @classmethod
    def popular(cls, limit: int = 12) -> list[dict]:
        return HybridRecommendationEngine.popular(limit)

    @classmethod
    def by_genre(cls, genre: str, limit: int = 12) -> list[dict]:
        return HybridRecommendationEngine.by_genre(genre, limit)

    @classmethod
    def by_genres(cls, genres: list[str], limit: int = 12) -> list[dict]:
        return HybridRecommendationEngine.by_genres(genres, limit)

    @classmethod
    def personalized(cls, user_id: int, limit: int = 12) -> list[dict]:
        return HybridRecommendationEngine.personalized(user_id, limit)


class AdminService:
    @staticmethod
    def stats() -> dict:
        with db_session() as conn:
            return {
                "movies": conn.execute("SELECT COUNT(*) as c FROM movies").fetchone()["c"],
                "users": conn.execute("SELECT COUNT(*) as c FROM users").fetchone()["c"],
                "ratings": conn.execute("SELECT COUNT(*) as c FROM ratings").fetchone()["c"],
                "favorites": conn.execute("SELECT COUNT(*) as c FROM favorites").fetchone()["c"],
            }

    @staticmethod
    def run_pipeline(count: int = 5000, use_spark: bool = False) -> dict:
        scripts = ROOT / "scripts"
        python = sys.executable
        analyst_script = "analyst_spark.py" if use_spark else "analyst.py"
        steps = []
        for cmd, args in [
            ("crawl_tmdb.py", ["--count", str(count)]),
            ("preprocess.py", []),
            ("import_to_db.py", ["--replace"]),
            (analyst_script, []),
        ]:
            result = subprocess.run(
                [python, str(scripts / cmd), *args],
                capture_output=True,
                text=True,
                cwd=str(ROOT),
            )
            steps.append({
                "step": cmd,
                "ok": result.returncode == 0,
                "output": (result.stdout or result.stderr)[-500:],
            })
            if result.returncode != 0:
                break
        RecommendationService.invalidate_cache()
        return {"steps": steps, "success": all(s["ok"] for s in steps), "engine": "spark" if use_spark else "pandas"}
