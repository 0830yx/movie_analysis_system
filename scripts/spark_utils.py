"""PySpark 会话与运行环境工具。"""

from __future__ import annotations

import os
import shutil
import subprocess
import sys
from pathlib import Path

from pyspark.sql import SparkSession


def java_version() -> str | None:
    java = shutil.which("java")
    if not java:
        return None
    try:
        out = subprocess.run(
            [java, "-version"],
            capture_output=True,
            text=True,
            check=False,
        )
        # java -version 输出在 stderr
        line = (out.stderr or out.stdout).strip().splitlines()
        return line[0] if line else None
    except OSError:
        return None


def check_spark_environment() -> dict:
    """检查 Java 与 PySpark 是否可用。"""
    result = {
        "java_ok": False,
        "java_version": java_version(),
        "pyspark_ok": False,
        "pyspark_version": None,
        "java_home": os.environ.get("JAVA_HOME", ""),
        "errors": [],
    }
    if result["java_version"]:
        result["java_ok"] = True
    else:
        result["errors"].append("未检测到 Java，请安装 JDK 11 或 17 并配置 JAVA_HOME")

    try:
        import pyspark

        result["pyspark_ok"] = True
        result["pyspark_version"] = pyspark.__version__
    except ImportError:
        result["errors"].append("未安装 PySpark，请运行: pip install -r requirements-spark.txt")

    return result


def create_spark(app_name: str = "CineInsight") -> SparkSession:
    env = check_spark_environment()
    if not env["java_ok"]:
        raise RuntimeError(env["errors"][0] if env["errors"] else "Java 不可用")
    if not env["pyspark_ok"]:
        raise RuntimeError(env["errors"][-1] if env["errors"] else "PySpark 未安装")

    builder = (
        SparkSession.builder.appName(app_name)
        .master(os.getenv("SPARK_MASTER", "local[*]"))
        .config("spark.driver.memory", os.getenv("SPARK_DRIVER_MEMORY", "2g"))
        .config("spark.sql.shuffle.partitions", os.getenv("SPARK_SHUFFLE_PARTITIONS", "4"))
        .config("spark.ui.showConsoleProgress", "false")
    )
    if os.name == "nt":
        # Windows 本地模式减少 Hadoop 依赖告警
        builder = builder.config("spark.hadoop.fs.defaultFS", "file:///")

    return builder.getOrCreate()


def write_json(path: Path, data) -> None:
    import json

    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, ensure_ascii=False), encoding="utf-8")
