from __future__ import annotations

import argparse
import subprocess
import sys
from pathlib import Path

SCRIPTS_DIR = Path(__file__).resolve().parent


def run_step(script: str, extra_args: list[str] | None = None) -> None:
    cmd = [sys.executable, str(SCRIPTS_DIR / script), *(extra_args or [])]
    print(f"\n>>> {' '.join(cmd)}")
    subprocess.run(cmd, check=True)


def main() -> None:
    parser = argparse.ArgumentParser(description="TMDB 数据流水线: 爬取 -> 预处理 -> 入库 -> 分析")
    parser.add_argument("--count", type=int, default=None, help="爬取电影数量")
    parser.add_argument("--skip-crawl", action="store_true", help="跳过爬取，仅预处理和入库")
    parser.add_argument("--force", action="store_true", help="强制重新下载")
    parser.add_argument("--replace", action="store_true", help="入库前清空表")
    parser.add_argument(
        "--spark",
        action="store_true",
        help="使用 Spark 离线分析（需 JDK + requirements-spark.txt）",
    )
    parser.add_argument("--skip-parquet", action="store_true", help="预处理时不生成 Parquet")
    parser.add_argument("--skip-analyze", action="store_true", help="跳过分析步骤")
    args = parser.parse_args()

    if not args.skip_crawl:
        crawl_args = []
        if args.count:
            crawl_args.extend(["--count", str(args.count)])
        if args.force:
            crawl_args.append("--force")
        run_step("crawl_tmdb.py", crawl_args)

    preprocess_args = []
    if args.skip_parquet:
        preprocess_args.append("--skip-parquet")
    run_step("preprocess.py", preprocess_args)

    import_args = []
    if args.replace:
        import_args.append("--replace")
    run_step("import_to_db.py", import_args)

    if not args.skip_analyze:
        analyst_script = "analyst_spark.py" if args.spark else "analyst.py"
        run_step(analyst_script)

    print("\n全部完成。数据库: data/db/movies.db | 分析: data/analysis/")


if __name__ == "__main__":
    main()
