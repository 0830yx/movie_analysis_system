# CineInsight · 影视推荐与分析系统

基于 TMDB 自建数据的 **影视推荐 + 数据分析 + 轻量社区 + AI 助手** Web 平台，覆盖从数据爬取、清洗入库、统计分析到在线推荐与可视化的完整链路。

**在线仓库**：[github.com/0830yx/movie_analysis_system](https://github.com/0830yx/movie_analysis_system)

---

## 功能概览

| 模块 | 说明 |
|------|------|
| 电影浏览 | 片库检索、详情页、海报与元数据展示 |
| 数据洞察 | 体裁分布、评分、年份趋势、预算票房等 ECharts 可视化 |
| 智能推荐 | 基于 TF-IDF / 余弦相似度 / 用户行为的混合推荐 |
| AI 助手 | DeepSeek 驱动的流式电影问答（支持工具调用） |
| 用户系统 | 注册登录、收藏、评分、观影清单 |
| 轻量社区 | 影评、动态 Feed、用户主页 |
| 管理后台 | 数据流水线一键触发、系统管理 |

**当前数据规模**：5000 部电影 · 19 种体裁 · 平均评分 6.78

**演示账号**：`admin` / `admin123`

---

## 技术栈

```
Vue 3 + Vite + ECharts  ←→  FastAPI + Uvicorn  ←→  SQLite
                                    ↓
                          Redis（可选）/ DeepSeek API
```

| 层次 | 技术 |
|------|------|
| 前端 | Vue 3、Vue Router、Axios、Element Plus、ECharts 5 |
| 后端 | FastAPI、Uvicorn、JWT、bcrypt |
| 数据 | SQLite、scikit-learn、NumPy、SciPy |
| 数据源 | TMDB API |
| AI | DeepSeek API（OpenAI 兼容接口） |

---

## 快速开始

### 环境要求

- Python 3.10+
- Node.js 18+
- （可选）Redis — 用于推荐缓存，未启动时自动回退为进程内 LRU

### 1. 克隆项目

```powershell
git clone https://github.com/0830yx/movie_analysis_system.git
cd movie_analysis_system
```

### 2. 配置环境变量

```powershell
copy .env.example .env
```

编辑 `.env`，至少配置：

- `TMDB_API_KEY` — 在 [TMDB Settings](https://www.themoviedb.org/settings/api) 申请
- `DEEPSEEK_API_KEY` — 在 [DeepSeek Platform](https://platform.deepseek.com) 申请（AI 助手功能需要）

> 仓库已包含预处理好的 `data/db/movies.db` 与分析 JSON，**可直接启动演示**，无需重新爬取。

### 3. 安装依赖

```powershell
# 后端
pip install -r backend/requirements.txt

# 前端
cd frontend
npm install
cd ..
```

### 4. 启动服务

```powershell
# 终端 1 — 后端（http://localhost:8000）
.\start_backend.bat

# 终端 2 — 前端（http://localhost:5173）
.\start_frontend.bat
```

浏览器访问 **http://localhost:5173**。

API 文档：**http://localhost:8000/docs**

---

## 项目结构

```
movie_analysis_system/
├── backend/app/          # FastAPI 应用（路由、服务、推荐引擎）
├── frontend/src/         # Vue 3 前端（页面、组件、API 封装）
├── scripts/              # 数据爬取、清洗、分析、入库脚本
├── data/
│   ├── db/movies.db      # SQLite 数据库
│   └── analysis/         # 图表用统计 JSON
├── docs/                 # 项目文档与课程报告
├── schema.sql            # 数据库表结构
├── start_backend.bat
└── start_frontend.bat
```

---

## 数据流水线

离线 ETL 四步（亦可在管理后台触发）：

```
TMDB 爬取 → 数据清洗 → 入库 SQLite → 生成分析 JSON
```

```powershell
python scripts/run_pipeline.py
```

Spark 离线分析说明见 [`docs/Spark离线分析说明.md`](docs/Spark离线分析说明.md)。

---

## 主要页面

| 路由 | 页面 |
|------|------|
| `/` | 首页 — 数据概览与热门推荐 |
| `/movies` | 电影列表与搜索 |
| `/analytics` | 数据分析 Dashboard |
| `/recommend` | 个性化推荐 |
| `/chat` | AI 电影助手 |
| `/feed` | 社区动态 |
| `/admin` | 管理后台 |

---

## 文档

- [项目完整介绍](docs/项目完整介绍.md) — 架构、API、推荐算法详解
- [产品设计说明](PRODUCT.md)
- [视觉设计规范](DESIGN.md)

---

## 作者

| 项目 | 信息 |
|------|------|
| GitHub | [@0830yx](https://github.com/0830yx) |
| 课程 | 2026 大三下 · 电影数据分析系统大作业 |

---

## License

本项目为课程作业用途，数据来源于 [TMDB API](https://www.themoviedb.org/)，仅供学习与研究使用。
