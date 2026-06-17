from __future__ import annotations

import argparse
import json
import sqlite3
from collections import Counter
from pathlib import Path

import pandas as pd

from config import DB_PATH, ensure_dirs

ANALYSIS_DIR = Path(__file__).resolve().parent.parent / "data" / "analysis"


def load_movies(db_path: Path) -> pd.DataFrame:
    conn = sqlite3.connect(db_path)
    df = pd.read_sql_query("SELECT * FROM movies", conn)
    conn.close()
    return df


def parse_json_list(value: str) -> list:
    if not value:
        return []
    try:
        return json.loads(value)
    except json.JSONDecodeError:
        return []


def count_json_field(df: pd.DataFrame, field: str, name_key: str = "name", top: int | None = None) -> list[dict]:
    counter: Counter[str] = Counter()
    for raw in df[field].fillna("[]"):
        for item in parse_json_list(raw):
            name = item.get(name_key)
            if name:
                counter[name] += 1
    items = counter.most_common(top)
    return [{"name": name, "count": count} for name, count in items]


def analyze(db_path: Path | None = None, output_dir: Path | None = None) -> dict[str, str]:
    ensure_dirs()
    db = db_path or DB_PATH
    out = output_dir or ANALYSIS_DIR
    out.mkdir(parents=True, exist_ok=True)

    if not db.exists():
        raise SystemExit(f"数据库不存在: {db}，请先运行 import_to_db.py")

    df = load_movies(db)
    outputs: dict[str, str] = {}

    # 1. 体裁分布
    genres = count_json_field(df, "genres")
    outputs["genres"] = str(out / "genres.json")
    (out / "genres.json").write_text(json.dumps(genres, ensure_ascii=False), encoding="utf-8")

    # 2. 关键词 Top100
    keywords = count_json_field(df, "keywords", top=100)
    outputs["keywords"] = str(out / "keywords.json")
    (out / "keywords.json").write_text(json.dumps(keywords, ensure_ascii=False), encoding="utf-8")

    # 3. 评分分布
    bins = [0, 4, 5, 6, 7, 8, 9, 10.1]
    labels = ["0-4", "4-5", "5-6", "6-7", "7-8", "8-9", "9-10"]
    vote_dist = (
        pd.cut(df["vote_average"], bins=bins, labels=labels, right=False)
        .value_counts()
        .sort_index()
    )
    vote_data = [{"range": str(k), "count": int(v)} for k, v in vote_dist.items()]
    outputs["vote_distribution"] = str(out / "vote_distribution.json")
    (out / "vote_distribution.json").write_text(json.dumps(vote_data, ensure_ascii=False), encoding="utf-8")

    # 4. 年份趋势
    df["year"] = df["release_date"].str[:4]
    year_trend = (
        df[df["year"].str.len() == 4]
        .groupby("year")
        .size()
        .reset_index(name="count")
        .sort_values("year")
    )
    year_data = year_trend.to_dict(orient="records")
    outputs["year_trend"] = str(out / "year_trend.json")
    (out / "year_trend.json").write_text(json.dumps(year_data, ensure_ascii=False), encoding="utf-8")

    # 5. 语言分布
    lang_dist = df["original_language"].value_counts().head(15)
    lang_data = [{"language": k, "count": int(v)} for k, v in lang_dist.items()]
    outputs["language"] = str(out / "language.json")
    (out / "language.json").write_text(json.dumps(lang_data, ensure_ascii=False), encoding="utf-8")

    # 6. 时长分布 (count >= 50)
    runtime_dist = (
        df[df["runtime"] > 0]
        .groupby("runtime")
        .size()
        .reset_index(name="count")
    )
    runtime_dist = runtime_dist[runtime_dist["count"] >= 50].sort_values("runtime")
    runtime_data = runtime_dist.to_dict(orient="records")
    outputs["runtime"] = str(out / "runtime.json")
    (out / "runtime.json").write_text(json.dumps(runtime_data, ensure_ascii=False), encoding="utf-8")

    # 7. 预算 Top10
    budget_df = df[df["budget"] > 0].groupby("budget").size().reset_index(name="count")
    budget_df = budget_df.sort_values("count", ascending=False).head(10)
    budget_data = budget_df.to_dict(orient="records")
    outputs["budget"] = str(out / "budget.json")
    (out / "budget.json").write_text(json.dumps(budget_data, ensure_ascii=False), encoding="utf-8")

    # 8. 预算-票房散点 (budget > 1M)
    scatter_df = df[(df["budget"] > 1_000_000) & (df["revenue"] > 0)][
        ["title", "budget", "revenue", "vote_average"]
    ].head(200)
    scatter_data = scatter_df.to_dict(orient="records")
    outputs["budget_revenue"] = str(out / "budget_revenue.json")
    (out / "budget_revenue.json").write_text(json.dumps(scatter_data, ensure_ascii=False), encoding="utf-8")

    # 9. 体裁平均评分
    genre_scores: dict[str, list[float]] = {}
    for _, row in df.iterrows():
        for g in parse_json_list(row["genres"]):
            name = g.get("name")
            if name:
                genre_scores.setdefault(name, []).append(row["vote_average"])
    genre_avg = [
        {"genre": g, "avg_score": round(sum(scores) / len(scores), 2), "count": len(scores)}
        for g, scores in genre_scores.items()
        if len(scores) >= 20
    ]
    genre_avg.sort(key=lambda x: x["avg_score"], reverse=True)
    outputs["genre_scores"] = str(out / "genre_scores.json")
    (out / "genre_scores.json").write_text(json.dumps(genre_avg[:15], ensure_ascii=False), encoding="utf-8")

    # 10. 导演作品数 Top15
    director_counts = df[df["director"].notna() & (df["director"] != "")]
    director_top = director_counts["director"].value_counts().head(15)
    director_data = [{"director": k, "count": int(v)} for k, v in director_top.items()]
    outputs["directors"] = str(out / "directors.json")
    (out / "directors.json").write_text(json.dumps(director_data, ensure_ascii=False), encoding="utf-8")

    # 11. 概览统计
    summary = {
        "total_movies": len(df),
        "avg_rating": round(float(df["vote_average"].mean()), 2),
        "avg_runtime": round(float(df[df["runtime"] > 0]["runtime"].mean()), 0),
        "total_revenue": int(df["revenue"].sum()),
        "genre_count": len(genres),
    }
    outputs["summary"] = str(out / "summary.json")
    (out / "summary.json").write_text(json.dumps(summary, ensure_ascii=False), encoding="utf-8")

    print(f"分析完成: {len(outputs)} 个图表数据 -> {out}")
    return outputs


def main() -> None:
    parser = argparse.ArgumentParser(description="电影数据分析，导出 ECharts JSON")
    parser.add_argument("--db", type=Path, default=None)
    parser.add_argument("--output", type=Path, default=None)
    args = parser.parse_args()
    analyze(db_path=args.db, output_dir=args.output)


if __name__ == "__main__":
    main()
