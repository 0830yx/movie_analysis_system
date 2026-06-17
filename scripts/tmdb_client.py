from __future__ import annotations

import os
import time
from typing import Any

import requests
from requests.adapters import HTTPAdapter
from urllib3.util.retry import Retry

from config import TMDB_API_KEY, TMDB_BASE_URL, TMDB_LANGUAGE, TMDB_REQUEST_DELAY


class TMDBClient:
    def __init__(self, api_key: str | None = None, language: str | None = None) -> None:
        self.api_key = api_key or TMDB_API_KEY
        self.language = language or TMDB_LANGUAGE
        self.session = requests.Session()
        retry = Retry(total=3, backoff_factor=1, status_forcelist=(429, 500, 502, 503, 504))
        adapter = HTTPAdapter(max_retries=retry)
        self.session.mount("https://", adapter)
        self.session.mount("http://", adapter)
        self._last_request_at = 0.0

    def _throttle(self) -> None:
        elapsed = time.monotonic() - self._last_request_at
        if elapsed < TMDB_REQUEST_DELAY:
            time.sleep(TMDB_REQUEST_DELAY - elapsed)

    def get(self, path: str, params: dict[str, Any] | None = None) -> dict[str, Any]:
        self._throttle()
        query = {"api_key": self.api_key, "language": self.language}
        if params:
            query.update(params)
        url = f"{TMDB_BASE_URL}{path}"
        proxies = {}
        for key in ("HTTP_PROXY", "HTTPS_PROXY", "http_proxy", "https_proxy"):
            if os.getenv(key):
                proxies["http"] = os.getenv("HTTP_PROXY") or os.getenv("http_proxy")
                proxies["https"] = os.getenv("HTTPS_PROXY") or os.getenv("https_proxy")
                break
        response = self.session.get(url, params=query, timeout=60, proxies=proxies or None)
        self._last_request_at = time.monotonic()
        response.raise_for_status()
        return response.json()

    def discover_movies(self, page: int = 1) -> dict[str, Any]:
        return self.get(
            "/discover/movie",
            {
                "page": page,
                "sort_by": "popularity.desc",
                "include_adult": "false",
                "include_video": "false",
                "vote_count.gte": 50,
            },
        )

    def get_movie_details(self, movie_id: int) -> dict[str, Any]:
        return self.get(
            f"/movie/{movie_id}",
            {"append_to_response": "keywords,credits"},
        )
