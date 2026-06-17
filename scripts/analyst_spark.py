"""
Spark 离线分析：从 DWD Parquet 读取电影数据，输出 ECharts JSON（ADS 层）。

依赖：JDK 11/17 + pip install -r requirements-spark.txt
运行：python scripts/analyst_spark.py
"""

from __future__ import annotations

import argparse
from pathlib import Path

from pyspark.sql import DataFrame, SparkSession
from pyspark.sql import functions as F
from pyspark.sql.types import ArrayType, IntegerType, StringType, StructField, StructType

from config import ANALYSIS_DIR, DWD_PARQUET_PATH, PROCESSED_MOVIES_PATH, ensure_dirs
from spark_utils import create_spark, write_json

GENRE_SCHEMA = ArrayType(
    StructType(
        [
            StructField("id", IntegerType(), True),
            StructField("name", StringType(), True),
        ]
    )
)
KEYWORD_SCHEMA = GENRE_SCHEMA


def _load_movies(spark: SparkSession, parquet_path: Path, jsonl_path: Path) -> DataFrame:
    if parquet_path.exists():
        print(f"读取 DWD Parquet: {parquet_path}")
        return spark.read.parquet(str(parquet_path))

    if jsonl_path.exists():
        print(f"Parquet 不存在，从 JSONL 读取: {jsonl_path}")
        return spark.read.json(str(jsonl_path))

    raise SystemExit(
        f"未找到数据源。请先运行 preprocess.py 生成 {parquet_path} 或 {jsonl_path}"
    )


def _genre_name_col(df: DataFrame) -> DataFrame:
    if "genres" not in df.columns:
        return df.withColumn("genre_name", F.lit(None).cast("string"))
    sample = df.select("genres").where(F.col("genres").isNotNull()).first()
    if sample and isinstance(sample["genres"], str):
        return df.withColumn("genre_arr", F.from_json(F.col("genres"), GENRE_SCHEMA))
    return df.withColumn(
        "genre_arr",
        F.when(F.col("genres").isNull(), F.array()).otherwise(F.col("genres")),
    )


def _keyword_name_col(df: DataFrame) -> DataFrame:
    if "keywords" not in df.columns:
        return df.withColumn("keyword_name", F.lit(None).cast("string"))
    sample = df.select("keywords").where(F.col("keywords").isNotNull()).first()
    if sample and isinstance(sample["keywords"], str):
        return df.withColumn("keyword_arr", F.from_json(F.col("keywords"), KEYWORD_SCHEMA))
    return df.withColumn(
        "keyword_arr",
        F.when(F.col("keywords").isNull(), F.array()).otherwise(F.col("keywords")),
    )


def analyze_spark(
    parquet_path: Path | None = None,
    jsonl_path: Path | None = None,
    output_dir: Path | None = None,
) -> dict[str, str]:
    ensure_dirs()
    parquet = parquet_path or DWD_PARQUET_PATH
    jsonl = jsonl_path or PROCESSED_MOVIES_PATH
    out = output_dir or ANALYSIS_DIR
    out.mkdir(parents=True, exist_ok=True)

    spark = create_spark("CineInsight-Analyst")
    outputs: dict[str, str] = {}

    try:
        df = _load_movies(spark, parquet, jsonl)
        total = df.count()
        if total == 0:
            raise SystemExit("电影数据为空")

        # 1. 体裁分布
        genres_df = (
            _genre_name_col(df)
            .withColumn("genre", F.explode_outer("genre_arr"))
            .where(F.col("genre.name").isNotNull())
            .groupBy("genre.name")
            .count()
            .orderBy(F.desc("count"))
        )
        genres = [{"name": r["name"], "count": int(r["count"])} for r in genres_df.collect()]
        outputs["genres"] = str(out / "genres.json")
        write_json(out / "genres.json", genres)

        # 2. 关键词 Top100
        keywords_df = (
            _keyword_name_col(df)
            .withColumn("keyword", F.explode_outer("keyword_arr"))
            .where(F.col("keyword.name").isNotNull())
            .groupBy("keyword.name")
            .count()
            .orderBy(F.desc("count"))
            .limit(100)
        )
        keywords = [{"name": r["name"], "count": int(r["count"])} for r in keywords_df.collect()]
        outputs["keywords"] = str(out / "keywords.json")
        write_json(out / "keywords.json", keywords)

        # 3. 评分分布
        vote_df = (
            df.withColumn(
                "range",
                F.when(F.col("vote_average") < 4, "0-4")
                .when(F.col("vote_average") < 5, "4-5")
                .when(F.col("vote_average") < 6, "5-6")
                .when(F.col("vote_average") < 7, "6-7")
                .when(F.col("vote_average") < 8, "7-8")
                .when(F.col("vote_average") < 9, "8-9")
                .otherwise("9-10"),
            )
            .groupBy("range")
            .count()
            .orderBy("range")
        )
        vote_data = [{"range": r["range"], "count": int(r["count"])} for r in vote_df.collect()]
        outputs["vote_distribution"] = str(out / "vote_distribution.json")
        write_json(out / "vote_distribution.json", vote_data)

        # 4. 年份趋势
        year_df = (
            df.withColumn("year", F.substring(F.col("release_date"), 1, 4))
            .where(F.length("year") == 4)
            .groupBy("year")
            .count()
            .orderBy("year")
        )
        year_data = [{"year": r["year"], "count": int(r["count"])} for r in year_df.collect()]
        outputs["year_trend"] = str(out / "year_trend.json")
        write_json(out / "year_trend.json", year_data)

        # 5. 语言分布 Top15
        lang_df = (
            df.groupBy("original_language")
            .count()
            .orderBy(F.desc("count"))
            .limit(15)
        )
        lang_data = [
            {"language": r["original_language"] or "unknown", "count": int(r["count"])}
            for r in lang_df.collect()
        ]
        outputs["language"] = str(out / "language.json")
        write_json(out / "language.json", lang_data)

        # 6. 时长分布 (count >= 50)
        runtime_df = (
            df.where(F.col("runtime") > 0)
            .groupBy("runtime")
            .count()
            .where(F.col("count") >= 50)
            .orderBy("runtime")
        )
        runtime_data = [{"runtime": int(r["runtime"]), "count": int(r["count"])} for r in runtime_df.collect()]
        outputs["runtime"] = str(out / "runtime.json")
        write_json(out / "runtime.json", runtime_data)

        # 7. 预算 Top10（按相同 budget 的电影数量）
        budget_df = (
            df.where(F.col("budget") > 0)
            .groupBy("budget")
            .count()
            .orderBy(F.desc("count"))
            .limit(10)
        )
        budget_data = [{"budget": int(r["budget"]), "count": int(r["count"])} for r in budget_df.collect()]
        outputs["budget"] = str(out / "budget.json")
        write_json(out / "budget.json", budget_data)

        # 8. 预算-票房散点
        scatter_df = (
            df.where((F.col("budget") > 1_000_000) & (F.col("revenue") > 0))
            .select("title", "budget", "revenue", "vote_average")
            .limit(200)
        )
        scatter_data = [row.asDict() for row in scatter_df.collect()]
        outputs["budget_revenue"] = str(out / "budget_revenue.json")
        write_json(out / "budget_revenue.json", scatter_data)

        # 9. 体裁平均评分
        genre_score_df = (
            _genre_name_col(df)
            .withColumn("genre", F.explode_outer("genre_arr"))
            .where(F.col("genre.name").isNotNull())
            .groupBy("genre.name")
            .agg(
                F.round(F.avg("vote_average"), 2).alias("avg_score"),
                F.count("*").alias("count"),
            )
            .where(F.col("count") >= 20)
            .orderBy(F.desc("avg_score"))
            .limit(15)
        )
        genre_avg = [
            {"genre": r["name"], "avg_score": float(r["avg_score"]), "count": int(r["count"])}
            for r in genre_score_df.collect()
        ]
        outputs["genre_scores"] = str(out / "genre_scores.json")
        write_json(out / "genre_scores.json", genre_avg)

        # 10. 导演 Top15
        director_df = (
            df.where(F.col("director").isNotNull() & (F.col("director") != ""))
            .groupBy("director")
            .count()
            .orderBy(F.desc("count"))
            .limit(15)
        )
        director_data = [{"director": r["director"], "count": int(r["count"])} for r in director_df.collect()]
        outputs["directors"] = str(out / "directors.json")
        write_json(out / "directors.json", director_data)

        # 11. 概览
        stats = df.agg(
            F.count("*").alias("total_movies"),
            F.round(F.avg("vote_average"), 2).alias("avg_rating"),
            F.round(F.avg(F.when(F.col("runtime") > 0, F.col("runtime"))), 0).alias("avg_runtime"),
            F.sum("revenue").alias("total_revenue"),
        ).collect()[0]
        summary = {
            "total_movies": int(stats["total_movies"]),
            "avg_rating": float(stats["avg_rating"] or 0),
            "avg_runtime": float(stats["avg_runtime"] or 0),
            "total_revenue": int(stats["total_revenue"] or 0),
            "genre_count": len(genres),
            "engine": "spark",
        }
        outputs["summary"] = str(out / "summary.json")
        write_json(out / "summary.json", summary)

        print(f"Spark 分析完成: {len(outputs)} 个图表 -> {out}")
        return outputs
    finally:
        spark.stop()


def main() -> None:
    parser = argparse.ArgumentParser(description="Spark 离线分析，导出 ECharts JSON")
    parser.add_argument("--parquet", type=Path, default=None, help="DWD Parquet 路径")
    parser.add_argument("--jsonl", type=Path, default=None, help="JSONL 回退路径")
    parser.add_argument("--output", type=Path, default=None)
    args = parser.parse_args()
    analyze_spark(
        parquet_path=args.parquet,
        jsonl_path=args.jsonl,
        output_dir=args.output,
    )


if __name__ == "__main__":
    main()
