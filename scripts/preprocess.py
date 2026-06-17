from __future__ import annotations

import argparse
import json
from pathlib import Path

from config import DWD_PARQUET_PATH, PROCESSED_MOVIES_PATH, RAW_MOVIES_DIR, ensure_dirs

JSON_LIST_FIELDS = (
    "genres",
    "keywords",
    "production_companies",
    "production_countries",
    "spoken_languages",
    "cast",
)


def extract_director(credits: dict) -> str | None:
    for person in credits.get("crew", []):
        if person.get("job") == "Director":
            return person.get("name")
    return None


def extract_top_cast(credits: dict, limit: int = 10) -> list[dict]:
    return [
        {"id": p.get("id"), "name": p.get("name"), "character": p.get("character")}
        for p in credits.get("cast", [])[:limit]
    ]


def normalize_movie(raw: dict) -> dict:
    keywords = raw.get("keywords", {}).get("keywords", [])
    credits = raw.get("credits", {})

    return {
        "id": raw.get("id"),
        "title": raw.get("title"),
        "original_title": raw.get("original_title"),
        "overview": raw.get("overview") or "",
        "tagline": raw.get("tagline") or "",
        "release_date": raw.get("release_date") or "",
        "runtime": raw.get("runtime") or 0,
        "budget": raw.get("budget") or 0,
        "revenue": raw.get("revenue") or 0,
        "popularity": raw.get("popularity") or 0.0,
        "vote_average": raw.get("vote_average") or 0.0,
        "vote_count": raw.get("vote_count") or 0,
        "original_language": raw.get("original_language") or "",
        "status": raw.get("status") or "",
        "homepage": raw.get("homepage") or "",
        "poster_path": raw.get("poster_path") or "",
        "backdrop_path": raw.get("backdrop_path") or "",
        "genres": [{"id": g["id"], "name": g["name"]} for g in raw.get("genres", [])],
        "keywords": [{"id": k["id"], "name": k["name"]} for k in keywords],
        "production_companies": [
            {"id": c["id"], "name": c["name"]} for c in raw.get("production_companies", [])
        ],
        "production_countries": [
            {"iso_3166_1": c["iso_3166_1"], "name": c["name"]}
            for c in raw.get("production_countries", [])
        ],
        "spoken_languages": [
            {"iso_639_1": lang["iso_639_1"], "name": lang["name"]}
            for lang in raw.get("spoken_languages", [])
        ],
        "director": extract_director(credits),
        "cast": extract_top_cast(credits),
    }


def export_parquet_from_jsonl(jsonl_path: Path, parquet_path: Path) -> int:
    """将 JSONL 导出为 DWD 层 Parquet（供 Spark 离线分析）。"""
    try:
        import pandas as pd
    except ImportError as exc:
        raise SystemExit("导出 Parquet 需要 pandas，请先安装项目依赖") from exc

    try:
        import pyarrow  # noqa: F401
    except ImportError as exc:
        raise SystemExit(
            "导出 Parquet 需要 pyarrow，请运行: pip install -r requirements-spark.txt"
        ) from exc

    rows: list[dict] = []
    with jsonl_path.open(encoding="utf-8") as handle:
        for line in handle:
            row = json.loads(line)
            for key in JSON_LIST_FIELDS:
                if isinstance(row.get(key), list):
                    row[key] = json.dumps(row[key], ensure_ascii=False)
            rows.append(row)

    if not rows:
        raise SystemExit(f"JSONL 为空: {jsonl_path}")

    df = pd.DataFrame(rows)
    parquet_path.parent.mkdir(parents=True, exist_ok=True)
    df.to_parquet(parquet_path, index=False, engine="pyarrow")
    print(f"完成: DWD Parquet {len(rows)} 条 -> {parquet_path}")
    return len(rows)


def preprocess(
    raw_dir: Path | None = None,
    output_path: Path | None = None,
    parquet_path: Path | None = None,
    skip_parquet: bool = False,
) -> int:
    ensure_dirs()
    source_dir = raw_dir or RAW_MOVIES_DIR
    target_path = output_path or PROCESSED_MOVIES_PATH

    files = sorted(source_dir.glob("*.json"))
    if not files:
        raise SystemExit(f"未找到原始数据: {source_dir}，请先运行 crawl_tmdb.py")

    count = 0
    with target_path.open("w", encoding="utf-8") as out:
        for file_path in files:
            raw = json.loads(file_path.read_text(encoding="utf-8"))
            record = normalize_movie(raw)
            out.write(json.dumps(record, ensure_ascii=False) + "\n")
            count += 1

    print(f"完成: 预处理 {count} 条记录 -> {target_path}")

    if not skip_parquet and count > 0:
        export_parquet_from_jsonl(target_path, parquet_path or DWD_PARQUET_PATH)

    return count


def main() -> None:
    parser = argparse.ArgumentParser(description="清洗 TMDB 原始 JSON 数据")
    parser.add_argument("--raw-dir", type=Path, default=None)
    parser.add_argument("--output", type=Path, default=None)
    parser.add_argument("--parquet", type=Path, default=None, help="DWD Parquet 输出路径")
    parser.add_argument("--skip-parquet", action="store_true", help="仅输出 JSONL，不生成 Parquet")
    args = parser.parse_args()
    preprocess(
        raw_dir=args.raw_dir,
        output_path=args.output,
        parquet_path=args.parquet,
        skip_parquet=args.skip_parquet,
    )


if __name__ == "__main__":
    main()
