@echo off
setlocal
cd /d "%~dp0"

echo [1/3] 检查 Spark 环境...
python scripts\check_spark_env.py
if errorlevel 1 (
    echo.
    echo 请先安装: pip install -r requirements-spark.txt
    echo 并安装 JDK 11 或 17，配置 JAVA_HOME
    pause
    exit /b 1
)

echo.
echo [2/3] 确保 DWD Parquet 存在...
if not exist "data\lake\dwd\movies\movies.parquet" (
    if exist "data\processed\movies.jsonl" (
        python scripts\export_parquet.py
    ) else (
        echo 未找到 data\processed\movies.jsonl，请先运行 preprocess.py
        pause
        exit /b 1
    )
)

echo.
echo [3/3] 运行 Spark 离线分析...
python scripts\analyst_spark.py
if errorlevel 1 pause
exit /b %errorlevel%
