from __future__ import annotations

import argparse
import json
from pathlib import Path

from config import (
    CRAWL_STATE_PATH,
    RAW_MOVIES_DIR,
    TMDB_TARGET_COUNT,
    ensure_dirs,
    require_api_key,
)
from tmdb_client import TMDBClient


def load_state() -> dict:
    if CRAWL_STATE_PATH.exists():
        return json.loads(CRAWL_STATE_PATH.read_text(encoding="utf-8"))
    return {"collected_ids": [], "last_page": 0, "completed": False}


def save_state(state: dict) -> None:
    CRAWL_STATE_PATH.parent.mkdir(parents=True, exist_ok=True)
    CRAWL_STATE_PATH.write_text(json.dumps(state, ensure_ascii=False, indent=2), encoding="utf-8")


def movie_file(movie_id: int) -> Path:
    return RAW_MOVIES_DIR / f"{movie_id}.json"


def collect_movie_ids(client: TMDBClient, state: dict, target_count: int) -> list[int]:
    collected = list(dict.fromkeys(state.get("collected_ids", [])))
    page = state.get("last_page", 0)

    while len(collected) < target_count:
        page += 1
        payload = client.discover_movies(page=page)
        results = payload.get("results", [])
        if not results:
            break

        for item in results:
            movie_id = item["id"]
            if movie_id not in collected:
                collected.append(movie_id)
            if len(collected) >= target_count:
                break

        state["collected_ids"] = collected
        state["last_page"] = page
        save_state(state)
        print(f"[discover] page={page}, collected={len(collected)}/{target_count}")

        if page >= payload.get("total_pages", page):
            break

    return collected[:target_count]


def fetch_movie_details(client: TMDBClient, movie_ids: list[int], force: bool = False) -> None:
    total = len(movie_ids)
    for index, movie_id in enumerate(movie_ids, start=1):
        output = movie_file(movie_id)
        if output.exists() and not force:
            continue
        detail = client.get_movie_details(movie_id)
        output.write_text(json.dumps(detail, ensure_ascii=False, indent=2), encoding="utf-8")
        if index % 50 == 0 or index == total:
            print(f"[details] {index}/{total} saved")


def crawl(target_count: int | None = None, force: bool = False) -> None:
    ensure_dirs()
    require_api_key()
    client = TMDBClient()
    target = target_count or TMDB_TARGET_COUNT
    state = load_state()

    print(f"目标: 爬取 {target} 部电影")
    movie_ids = collect_movie_ids(client, state, target)
    fetch_movie_details(client, movie_ids, force=force)

    state["completed"] = True
    state["target_count"] = target
    save_state(state)
    print(f"完成: {len(movie_ids)} 部电影详情已保存到 {RAW_MOVIES_DIR}")


def main() -> None:
    parser = argparse.ArgumentParser(description="从 TMDB API 爬取电影数据")
    parser.add_argument("--count", type=int, default=None, help="目标电影数量")
    parser.add_argument("--force", action="store_true", help="强制重新下载已有电影")
    args = parser.parse_args()
    crawl(target_count=args.count, force=args.force)


if __name__ == "__main__":
    main()
