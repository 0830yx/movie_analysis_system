"""检查 Spark 离线分析环境（Java + PySpark）。"""

from __future__ import annotations

import json
import sys

from spark_utils import check_spark_environment, create_spark


def main() -> int:
    env = check_spark_environment()
    print(json.dumps(env, ensure_ascii=False, indent=2))

    if not env["java_ok"] or not env["pyspark_ok"]:
        print("\n环境未就绪，请参考 docs/Spark离线分析说明.md", file=sys.stderr)
        return 1

    print("\n正在启动 Spark 会话测试...")
    spark = create_spark("CineInsight-EnvCheck")
    version = spark.version
    spark.stop()
    print(f"Spark 会话测试通过，版本: {version}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
