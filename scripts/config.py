from __future__ import annotations

import os
from pathlib import Path

from dotenv import load_dotenv

ROOT_DIR = Path(__file__).resolve().parent.parent
load_dotenv(ROOT_DIR / ".env")

DATA_DIR = ROOT_DIR / "data"
RAW_DIR = DATA_DIR / "raw"
PROCESSED_DIR = DATA_DIR / "processed"
DB_DIR = DATA_DIR / "db"
LAKE_DIR = DATA_DIR / "lake"
LAKE_ODS_DIR = LAKE_DIR / "ods" / "movies"
LAKE_DWD_DIR = LAKE_DIR / "dwd" / "movies"
ANALYSIS_DIR = DATA_DIR / "analysis"
RAW_MOVIES_DIR = RAW_DIR / "movies"

TMDB_BASE_URL = "https://api.themoviedb.org/3"
TMDB_API_KEY = os.getenv("TMDB_API_KEY", "").strip()
TMDB_TARGET_COUNT = int(os.getenv("TMDB_TARGET_COUNT", "5000"))
TMDB_REQUEST_DELAY = float(os.getenv("TMDB_REQUEST_DELAY", "0.25"))
TMDB_LANGUAGE = os.getenv("TMDB_LANGUAGE", "zh-CN")

DB_PATH = DB_DIR / "movies.db"
PROCESSED_MOVIES_PATH = PROCESSED_DIR / "movies.jsonl"
DWD_PARQUET_PATH = LAKE_DWD_DIR / "movies.parquet"
CRAWL_STATE_PATH = RAW_DIR / "crawl_state.json"
SCHEMA_PATH = ROOT_DIR / "schema.sql"


def ensure_dirs() -> None:
    for path in (
        RAW_DIR,
        RAW_MOVIES_DIR,
        PROCESSED_DIR,
        DB_DIR,
        LAKE_DIR,
        LAKE_ODS_DIR,
        LAKE_DWD_DIR,
        ANALYSIS_DIR,
    ):
        path.mkdir(parents=True, exist_ok=True)


def require_api_key() -> str:
    if not TMDB_API_KEY:
        raise SystemExit(
            "未配置 TMDB_API_KEY。请复制 .env.example 为 .env 并填入 API Key。\n"
            "申请地址: https://www.themoviedb.org/settings/api"
        )
    return TMDB_API_KEY
