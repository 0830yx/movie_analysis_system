from __future__ import annotations

import argparse
import json
import sqlite3
from pathlib import Path

from config import DB_PATH, PROCESSED_MOVIES_PATH, SCHEMA_PATH, ensure_dirs


def init_db(db_path: Path) -> sqlite3.Connection:
    ensure_dirs()
    conn = sqlite3.connect(db_path)
    conn.executescript(SCHEMA_PATH.read_text(encoding="utf-8"))
    return conn


def import_movies(
    input_path: Path | None = None,
    db_path: Path | None = None,
    replace: bool = False,
) -> int:
    source = input_path or PROCESSED_MOVIES_PATH
    target_db = db_path or DB_PATH

    if not source.exists():
        raise SystemExit(f"未找到预处理文件: {source}，请先运行 preprocess.py")

    conn = init_db(target_db)
    if replace:
        conn.execute("DELETE FROM movies")

    insert_sql = """
        INSERT OR REPLACE INTO movies (
            id, title, original_title, overview, tagline, release_date, runtime,
            budget, revenue, popularity, vote_average, vote_count, original_language,
            status, homepage, poster_path, backdrop_path, director,
            genres, keywords, production_companies, production_countries,
            spoken_languages, cast
        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
    """

    count = 0
    with source.open(encoding="utf-8") as handle:
        for line in handle:
            row = json.loads(line)
            conn.execute(
                insert_sql,
                (
                    row["id"],
                    row["title"],
                    row.get("original_title"),
                    row.get("overview"),
                    row.get("tagline"),
                    row.get("release_date"),
                    row.get("runtime", 0),
                    row.get("budget", 0),
                    row.get("revenue", 0),
                    row.get("popularity", 0.0),
                    row.get("vote_average", 0.0),
                    row.get("vote_count", 0),
                    row.get("original_language"),
                    row.get("status"),
                    row.get("homepage"),
                    row.get("poster_path"),
                    row.get("backdrop_path"),
                    row.get("director"),
                    json.dumps(row.get("genres", []), ensure_ascii=False),
                    json.dumps(row.get("keywords", []), ensure_ascii=False),
                    json.dumps(row.get("production_companies", []), ensure_ascii=False),
                    json.dumps(row.get("production_countries", []), ensure_ascii=False),
                    json.dumps(row.get("spoken_languages", []), ensure_ascii=False),
                    json.dumps(row.get("cast", []), ensure_ascii=False),
                ),
            )
            count += 1

    conn.commit()
    conn.close()
    print(f"完成: 导入 {count} 条记录 -> {target_db}")
    return count


def main() -> None:
    parser = argparse.ArgumentParser(description="将清洗后的电影数据导入 SQLite")
    parser.add_argument("--input", type=Path, default=None)
    parser.add_argument("--db", type=Path, default=None)
    parser.add_argument("--replace", action="store_true", help="导入前清空 movies 表")
    args = parser.parse_args()
    import_movies(input_path=args.input, db_path=args.db, replace=args.replace)


if __name__ == "__main__":
    main()
