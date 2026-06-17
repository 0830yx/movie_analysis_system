# Spark 离线分析 + Parquet 数据分层

## 架构

```
data/raw/movies/*.json          ODS 原始层（TMDB 爬取）
        ↓ preprocess.py
data/processed/movies.jsonl     兼容 SQLite 导入
data/lake/dwd/movies/movies.parquet   DWD 明细层（Parquet）
        ↓ analyst_spark.py
data/analysis/*.json            ADS 应用层（ECharts 图表）
        ↓ /api/analytics
前端 Analytics 页面
```

在线业务（用户、评分、推荐）仍使用 SQLite + FastAPI，**无需 Hadoop 集群**。

## 环境要求

| 组件 | 版本 |
|------|------|
| Java JDK | 11 或 17 |
| Python | 3.10+ |
| PySpark | 3.5.x |
| PyArrow | 14+ |

## 安装

```powershell
# 1. 安装 JDK 17 并配置 JAVA_HOME

# 2. 安装 Spark 分析依赖（与后端依赖分开，避免环境过重）
pip install -r requirements-spark.txt

# 3. 检查环境
python scripts/check_spark_env.py
```

## 使用方式

### 仅对现有数据做 Spark 分析（最快验证）

```powershell
# 若已有 movies.jsonl，先补生成 Parquet：
python scripts/preprocess.py --skip-crawl
# 或若 jsonl 已存在，单独导出 parquet：
python -c "from scripts.preprocess import export_parquet_from_jsonl; from scripts.config import PROCESSED_MOVIES_PATH, DWD_PARQUET_PATH; export_parquet_from_jsonl(PROCESSED_MOVIES_PATH, DWD_PARQUET_PATH)"

# 运行 Spark 分析
python scripts/analyst_spark.py
# 或双击
.\run_spark_analyst.bat
```

### 完整流水线（含 Spark）

```powershell
python scripts/run_pipeline.py --skip-crawl --replace --spark
```

### 管理后台

管理员登录后调用：

```
POST /api/admin/pipeline?count=5000&use_spark=true
```

## 与 Pandas 版对比

| 项目 | analyst.py | analyst_spark.py |
|------|------------|------------------|
| 引擎 | Pandas | Apache Spark |
| 数据源 | SQLite | Parquet（优先）/ JSONL |
| 输出 | data/analysis/*.json | 相同格式 |
| 前端 | 无需改动 | 无需改动 |

`summary.json` 在 Spark 模式下会多一个字段 `"engine": "spark"`。

## 答辩表述建议

> 离线分析采用 Apache Spark 本地模式对 Parquet 格式电影数据进行批处理统计，体现大数据离线计算能力；在线推荐与用户行为仍使用 SQLite 保证开发与部署简便，形成「批算离线、轻量在线」的分层架构。

## 常见问题

**Q: 没有 Parquet 只有 jsonl 可以吗？**  
可以，`analyst_spark.py` 会自动回退读取 JSONL。

**Q: 必须装 Hadoop 吗？**  
不需要，`local[*]` 模式读写本地文件即可。

**Q: Spark 分析失败怎么办？**  
流水线仍可使用 `analyst.py`（Pandas + SQLite），不加 `--spark` 即可。
