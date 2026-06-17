import json
from pathlib import Path

from fastapi import APIRouter, HTTPException

from ..config import ANALYSIS_DIR, CACHE_TTL_CHART, CACHE_TTL_SUMMARY
from ..services.cache import cache_get, cache_set

router = APIRouter(prefix="/analytics", tags=["analytics"])


@router.get("/charts")
def list_charts():
    if not ANALYSIS_DIR.exists():
        return {"available": False, "charts": []}
    charts = [p.stem for p in ANALYSIS_DIR.glob("*.json") if p.stem != "summary"]
    return {"available": bool(charts), "charts": sorted(charts)}


@router.get("/charts/{name}")
def get_chart(name: str):
    key = f"analytics:chart:{name}"
    cached = cache_get(key)
    if cached is not None:
        return cached
    path = ANALYSIS_DIR / f"{name}.json"
    if not path.exists():
        raise HTTPException(404, f"图表 {name} 不存在，请先运行 analyst.py")
    data = json.loads(path.read_text(encoding="utf-8"))
    cache_set(key, data, CACHE_TTL_CHART)
    return data


@router.get("/summary")
def summary():
    key = "analytics:summary"
    cached = cache_get(key)
    if cached is not None:
        return cached
    path = ANALYSIS_DIR / "summary.json"
    if not path.exists():
        raise HTTPException(404, "分析数据未生成")
    data = json.loads(path.read_text(encoding="utf-8"))
    cache_set(key, data, CACHE_TTL_SUMMARY)
    return data
