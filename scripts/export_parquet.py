"""从已有 JSONL 导出 DWD Parquet（无需重新 preprocess）。"""

from __future__ import annotations

import argparse
from pathlib import Path

from config import DWD_PARQUET_PATH, PROCESSED_MOVIES_PATH, ensure_dirs
from preprocess import export_parquet_from_jsonl


def main() -> None:
    parser = argparse.ArgumentParser(description="JSONL -> DWD Parquet")
    parser.add_argument("--input", type=Path, default=PROCESSED_MOVIES_PATH)
    parser.add_argument("--output", type=Path, default=DWD_PARQUET_PATH)
    args = parser.parse_args()
    ensure_dirs()
    export_parquet_from_jsonl(args.input, args.output)


if __name__ == "__main__":
    main()
