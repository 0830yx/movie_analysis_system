import os
from pathlib import Path

from dotenv import load_dotenv

ROOT_DIR = Path(__file__).resolve().parent.parent.parent
load_dotenv(ROOT_DIR / ".env", override=True)
DATA_DIR = ROOT_DIR / "data"
DB_PATH = DATA_DIR / "db" / "movies.db"
ANALYSIS_DIR = DATA_DIR / "analysis"
SCHEMA_PATH = ROOT_DIR / "schema.sql"

SECRET_KEY = "movie-analysis-system-secret-key-change-in-production"
ALGORITHM = "HS256"
ACCESS_TOKEN_EXPIRE_MINUTES = 60 * 24 * 7

TMDB_IMAGE_BASE = "https://image.tmdb.org/t/p/w500"

REDIS_URL = os.getenv("REDIS_URL", "").strip()
CACHE_TTL_SUMMARY = int(os.getenv("CACHE_TTL_SUMMARY", "3600"))
CACHE_TTL_CHART = int(os.getenv("CACHE_TTL_CHART", "86400"))
CACHE_TTL_PERSONAL = int(os.getenv("CACHE_TTL_PERSONAL", "1800"))
CACHE_TTL_POPULAR = int(os.getenv("CACHE_TTL_POPULAR", "1800"))

DEFAULT_ADMIN = {"username": "admin", "password": "admin123", "email": "admin@example.com"}

# DeepSeek API（OpenAI 兼容，AI 助手）
DEEPSEEK_API_KEY = os.getenv("DEEPSEEK_API_KEY", "").strip()
DEEPSEEK_BASE_URL = os.getenv("DEEPSEEK_BASE_URL", "https://api.deepseek.com").strip()
# deepseek-v4-flash：非推理模式，高性价比（勿用 deepseek-reasoner / thinking 模式）
DEEPSEEK_MODEL = os.getenv("DEEPSEEK_MODEL", "deepseek-v4-flash").strip()
CHAT_MAX_HISTORY = int(os.getenv("CHAT_MAX_HISTORY", "8"))
CHAT_MAX_TOOL_ROUNDS = int(os.getenv("CHAT_MAX_TOOL_ROUNDS", "4"))
CHAT_MAX_OUTPUT_TOKENS = int(os.getenv("CHAT_MAX_OUTPUT_TOKENS", "800"))
