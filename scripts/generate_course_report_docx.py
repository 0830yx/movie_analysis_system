# -*- coding: utf-8 -*-
"""Generate course report Word document from template and markdown content."""

from __future__ import annotations

import os
import re
import shutil
from copy import deepcopy
from pathlib import Path

from docx import Document
from docx.enum.text import WD_ALIGN_PARAGRAPH, WD_BREAK, WD_LINE_SPACING
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Cm, Pt, RGBColor

ROOT = Path(__file__).resolve().parents[1]
OUTPUT = ROOT / "docs" / "课程大作业报告.docx"


def find_template() -> Path:
    for dirpath, _, filenames in os.walk(ROOT):
        if "大作业模板.docx" in filenames:
            return Path(dirpath) / "大作业模板.docx"
    raise FileNotFoundError("大作业模板.docx not found")


def delete_paragraph(paragraph) -> None:
    element = paragraph._element
    parent = element.getparent()
    if parent is not None:
        parent.remove(element)


def set_run_font(run, cn_font: str = "仿宋", en_font: str = "Times New Roman", size=Pt(12), bold: bool = False):
    run.font.size = size
    run.font.bold = bold
    run.font.name = en_font
    r = run._element
    r_pr = r.get_or_add_rPr()
    r_fonts = r_pr.find(qn("w:rFonts"))
    if r_fonts is None:
        r_fonts = OxmlElement("w:rFonts")
        r_pr.insert(0, r_fonts)
    r_fonts.set(qn("w:ascii"), en_font)
    r_fonts.set(qn("w:hAnsi"), en_font)
    r_fonts.set(qn("w:eastAsia"), cn_font)


def set_para_format(
    paragraph,
    *,
    align=WD_ALIGN_PARAGRAPH.JUSTIFY,
    first_line_indent=Cm(0.74),
    line_spacing=Pt(22),
    space_before=Pt(0),
    space_after=Pt(0),
):
    pf = paragraph.paragraph_format
    pf.alignment = align
    pf.first_line_indent = first_line_indent
    pf.line_spacing = line_spacing
    pf.line_spacing_rule = WD_LINE_SPACING.EXACTLY
    pf.space_before = space_before
    pf.space_after = space_after


def add_text_paragraph(
    doc,
    text: str,
    *,
    style: str | None = None,
    cn_font: str = "仿宋",
    size=Pt(12),
    bold: bool = False,
    align=WD_ALIGN_PARAGRAPH.JUSTIFY,
    first_line_indent=Cm(0.74),
    center: bool = False,
):
    p = doc.add_paragraph(style=style)
    if center:
        align = WD_ALIGN_PARAGRAPH.CENTER
        first_line_indent = None
    run = p.add_run(text)
    set_run_font(run, cn_font=cn_font, size=size, bold=bold)
    set_para_format(p, align=align, first_line_indent=first_line_indent)
    return p


def add_heading(doc, text: str, level: int = 1):
    if level == 1:
        size, cn_font, indent = Pt(14), "黑体", None
    elif level == 2:
        size, cn_font, indent = Pt(12), "黑体", None
    else:
        size, cn_font, indent = Pt(12), "黑体", None
    p = doc.add_paragraph()
    run = p.add_run(text)
    set_run_font(run, cn_font=cn_font, size=size, bold=True)
    set_para_format(p, align=WD_ALIGN_PARAGRAPH.LEFT, first_line_indent=indent)
    return p


def add_page_break(doc):
    p = doc.add_paragraph()
    run = p.add_run()
    run.add_break(WD_BREAK.PAGE)
    return p


def add_code_block(doc, text: str):
    for line in text.split("\n"):
        p = doc.add_paragraph()
        run = p.add_run(line if line else " ")
        set_run_font(run, cn_font="宋体", en_font="Courier New", size=Pt(10.5))
        set_para_format(p, align=WD_ALIGN_PARAGRAPH.LEFT, first_line_indent=None)


def add_table(doc, headers: list[str], rows: list[list[str]]):
    table = doc.add_table(rows=1 + len(rows), cols=len(headers))
    table.style = "Table Grid"
    hdr_cells = table.rows[0].cells
    for i, h in enumerate(headers):
        hdr_cells[i].text = h
        for p in hdr_cells[i].paragraphs:
            for run in p.runs:
                set_run_font(run, cn_font="黑体", size=Pt(10.5), bold=True)
            set_para_format(p, align=WD_ALIGN_PARAGRAPH.CENTER, first_line_indent=None)
    for r_idx, row in enumerate(rows, start=1):
        for c_idx, val in enumerate(row):
            cell = table.rows[r_idx].cells[c_idx]
            cell.text = val
            for p in cell.paragraphs:
                for run in p.runs:
                    set_run_font(run, size=Pt(10.5))
                set_para_format(p, align=WD_ALIGN_PARAGRAPH.CENTER, first_line_indent=None)
    cap = doc.add_paragraph()
    set_para_format(cap, align=WD_ALIGN_PARAGRAPH.CENTER, first_line_indent=None)
    return table


def replace_paragraph_text(paragraph, text: str, **fmt):
    for run in paragraph.runs:
        run.text = ""
    if paragraph.runs:
        run = paragraph.runs[0]
    else:
        run = paragraph.add_run()
    run.text = text
    set_run_font(
        run,
        cn_font=fmt.get("cn_font", "仿宋"),
        size=fmt.get("size", Pt(12)),
        bold=fmt.get("bold", False),
    )
    set_para_format(
        paragraph,
        align=fmt.get("align", WD_ALIGN_PARAGRAPH.JUSTIFY),
        first_line_indent=fmt.get("first_line_indent", Cm(0.74)),
    )


def clear_body_from(doc: Document, start_index: int):
    paras = doc.paragraphs
    for i in range(len(paras) - 1, start_index - 1, -1):
        delete_paragraph(paras[i])


def clear_paragraph(paragraph):
    for run in paragraph.runs:
        run.text = ""


def build_content(doc: Document):
    # --- Chapter 1 ---
    add_heading(doc, "1 前言")
    add_text_paragraph(
        doc,
        "互联网影视平台积累了海量电影元数据与用户行为数据。面对动辄数万部的片库，用户往往依赖平台首页推荐或简单关键词搜索，"
        "难以高效发现符合个人口味的内容。推荐系统通过分析用户历史行为与物品属性，主动推送可能感兴趣的电影，已成为流媒体、电商与内容平台的核心技术之一。",
    )
    add_text_paragraph(
        doc,
        "TMDB 提供了丰富的电影元数据（标题、简介、体裁、评分、演员、关键词等），适合作为教学与实训项目中「数据采集—存储—分析—推荐—展示」全链路的实验数据基础。"
        "本课程大作业以此为数据源，完成一套可演示、可扩展的电影推荐系统。",
    )
    add_heading(doc, "1.1 研究背景", level=2)
    add_text_paragraph(
        doc,
        "互联网影视平台积累了海量电影元数据与用户行为数据。面对庞大片库，用户往往依赖平台首页推荐或简单关键词搜索，"
        "难以高效发现符合个人口味的内容。TMDB 提供了丰富的电影元数据，适合作为本项目中全链路实验的数据基础。",
    )
    add_heading(doc, "1.2 研究意义", level=2)
    add_text_paragraph(
        doc,
        "教学意义：项目覆盖网络爬虫、数据预处理（ETL）、关系型数据库设计、后端 API 开发、前端可视化、推荐算法实现与 AI 集成，体现软件工程与数据科学的综合应用能力。"
        "应用意义：为电影爱好者提供片库检索、产业数据洞察、个性化推荐与轻量社区互动的一站式工具。"
        "工程意义：采用前后端分离、模块化路由、缓存预热与数据库迁移等工程实践，系统具备清晰的层次结构与可维护性。",
    )
    add_heading(doc, "1.3 国内外研究现状", level=2)
    add_text_paragraph(
        doc,
        "推荐系统研究始于 20 世纪 90 年代，主要方法包括基于内容的推荐、协同过滤、混合推荐及近年来基于深度学习的嵌入推荐。"
        "协同过滤因无需物品内容标注、能挖掘群体行为模式而广泛应用；物品协同过滤在工业界因可离线计算、在线查询快而备受青睐。"
        "内容相似度（如 TF-IDF 与余弦相似度）可有效缓解冷启动与数据稀疏问题。当前主流实践多采用多种信号加权融合的混合策略，"
        "并在排序阶段引入多样性约束（如 MMR）以提升用户体验。",
    )
    add_heading(doc, "1.4 论文结构", level=2)
    add_text_paragraph(
        doc,
        "本文第 2 章介绍系统所用关键技术；第 3 章阐述电影推荐算法设计；第 4 章进行系统需求与可行性分析；"
        "第 5 章给出总体架构、功能结构与数据库设计；第 6 章描述主要功能实现；第 7 章汇报测试情况；第 8 章总结全文并展望未来工作。",
    )

    add_page_break(doc)
    add_heading(doc, "2 相关技术介绍")
    sections = [
        (
            "2.1 数据采集与 ETL",
            "系统以 TMDB REST API 为数据源，通过 Python 脚本 crawl_tmdb.py 批量爬取电影元数据，经 preprocess.py 完成字段清洗、"
            "格式规范化与 JSONL 输出，再由 import_to_db.py 导入 SQLite 数据库。analyst.py 对入库数据进行聚合统计，"
            "生成供前端图表使用的 JSON 分析文件。上述流程构成完整的 ETL 数据管道，可在管理后台一键触发。",
        ),
        (
            "2.2 数据库技术",
            "本系统采用 SQLite 作为轻量级关系型数据库，存储电影主数据、用户账号、评分收藏、短评社交及 AI 对话历史等。"
            "SQLite 无需独立部署，适合课程演示与单机开发；通过 schema.sql 定义表结构，并在应用启动时执行增量迁移脚本。",
        ),
        (
            "2.3 推荐与数据分析算法",
            "TF-IDF 将电影文本特征向量化后计算余弦相似度；物品协同过滤基于用户—物品评分/收藏矩阵计算物品共现相似度；"
            "MMR 在相关性与多样性之间折中重排；聚合统计供 ECharts 渲染体裁、评分、年份等图表。",
        ),
        (
            "2.4 后端开发技术",
            "FastAPI 是基于 Python 的现代 Web 框架，支持类型注解与自动 OpenAPI 文档。本系统使用 Uvicorn 作为 ASGI 服务器，"
            "通过 JWT 实现用户认证，bcrypt 哈希存储密码。推荐结果可选 Redis 缓存或进程内 LRU。",
        ),
        (
            "2.5 前端开发技术",
            "Vue 3 采用组合式 API 构建单页应用，Vite 提供快速开发，Vue Router 管理路由，Axios 封装 API 请求。"
            "ECharts 5 负责数据洞察页交互图表。全局 AI 悬浮组件支持 SSE 流式对话。",
        ),
        (
            "2.6 人工智能辅助",
            "系统集成 DeepSeek API，实现电影问答、推荐咨询与片库工具调用。对话历史与上下文记忆持久化至数据库。",
        ),
    ]
    for title, body in sections:
        add_heading(doc, title, level=2)
        add_text_paragraph(doc, body)

    add_page_break(doc)
    add_heading(doc, "3 电影推荐算法设计")
    add_heading(doc, "3.1 协同过滤算法", level=2)
    add_heading(doc, "3.1.1 算法原理", level=3)
    add_text_paragraph(
        doc,
        "协同过滤（Collaborative Filtering, CF）利用群体用户历史行为数据，发现用户或物品之间的相似性，从而预测目标用户对未交互物品的偏好。"
        "本系统采用物品协同过滤（Item-Based CF），其核心步骤为：构建用户—物品交互矩阵；计算物品间余弦相似度；"
        "根据用户已交互物品加权求和预测得分；按得分降序选取 Top-N 作为推荐列表。",
    )
    add_text_paragraph(
        doc,
        "物品 i 与 j 的余弦相似度定义为：sim(i,j) = Σ(r_u,i·r_u,j) / (√Σr²_u,i · √Σr²_u,j)，"
        "其中 U_ij 为同时与 i、j 有过交互的用户集合。预测得分 score(u,j) = Σ sim(i,j)·r_u,i。",
    )
    add_heading(doc, "3.1.2 混合增强策略", level=3)
    add_table(
        doc,
        ["信号", "作用"],
        [
            ["TF-IDF 内容相似度", "冷启动、相似电影发现"],
            ["流行度与新鲜度", "热门推荐、补充候选"],
            ["用户画像排除/降权", "已评分电影不再推荐；低分体裁降权"],
            ["MMR 重排", "提升推荐列表体裁多样性"],
        ],
    )
    add_text_paragraph(
        doc,
        "权重根据用户交互数量动态调整：行为数据较少时提高内容与流行度权重，行为丰富时提高 CF 权重。",
    )

    add_heading(doc, "3.2 推荐算法实现", level=2)
    add_heading(doc, "3.2.1 数据集与预处理", level=3)
    add_text_paragraph(
        doc,
        "数据来源为 TMDB API，爬取约 5000 部电影，字段包括标题、简介、体裁、评分、热度、上映日期、关键词与演员等。"
        "预处理阶段去除无效记录、统一 JSON 格式、规范化体裁标签并拼接文本用于 TF-IDF 建索引。"
        "用户行为数据包括评分（0.5–10）、收藏与浏览历史，作为 CF 与个性化推荐的输入。",
    )
    add_heading(doc, "3.2.2 算法实现流程", level=3)
    add_code_block(
        doc,
        "启动 / 首次请求\n"
        "    ├─ _ensure_movies()        加载全量电影至内存\n"
        "    ├─ _build_content_index()  TF-IDF 矩阵\n"
        "    ├─ _build_item_cf()        物品邻域相似表\n"
        "    └─ warm_up()               预热热门电影邻域缓存\n"
        "个性化推荐 personalized(user_id)\n"
        "    ├─ _user_profile()         正样本/排除集/降权\n"
        "    ├─ 混合打分（内容 + CF + 流行度）\n"
        "    ├─ mmr_rerank()            多样性重排\n"
        "    └─ 返回 Top-N",
    )
    add_heading(doc, "3.2.3 缓存与实时更新", level=3)
    add_text_paragraph(
        doc,
        "热门推荐与个性化推荐结果设置 TTL 缓存。用户评分或收藏变更后失效个人缓存；"
        "管理后台执行数据流水线后重建内容索引与 CF 邻域表。",
    )

    add_page_break(doc)
    add_heading(doc, "4 系统需求分析")
    add_heading(doc, "4.1 可行性分析", level=2)
    for title, body in [
        ("4.1.1 技术可行性", "TMDB 提供稳定开放 API；FastAPI、scikit-learn、SQLite、Vue 3 与 ECharts 等组件成熟可用；协同过滤与 TF-IDF 在万级电影规模下可在单机内存高效运行。"),
        ("4.1.2 经济可行性", "系统采用开源框架与免费层 API，无需商业数据库授权，硬件成本低，适合课程实训环境。"),
        ("4.1.3 操作可行性", "界面采用顶栏导航与卡片式片库布局，交互直观；提供一键启动脚本，降低演示操作门槛。"),
    ]:
        add_heading(doc, title, level=3)
        add_text_paragraph(doc, body)

    add_heading(doc, "4.2 需求分析", level=2)
    add_table(
        doc,
        ["角色", "权限描述"],
        [
            ["游客", "浏览片库、查看数据洞察、阅读公开短评与片单"],
            ["注册用户", "收藏、评分、短评、关注、片单、AI 助手、个性化推荐"],
            ["管理员", "数据统计、用户管理、运行数据流水线"],
        ],
    )
    add_text_paragraph(
        doc,
        "功能性需求包括：TMDB 数据爬取与入库、电影列表与详情、用户认证、收藏评分、推荐服务、数据洞察、AI 助手、社交功能与管理后台。"
        "非功能性需求包括：推荐接口秒级响应、前后端分离、写操作需认证、界面风格统一并具备加载与错误提示。",
    )

    add_page_break(doc)
    add_heading(doc, "5 系统总体设计")
    add_heading(doc, "5.1 系统架构设计", level=2)
    add_code_block(
        doc,
        "Vue 3 前端  ◄──HTTP/JSON──►  FastAPI 后端\n"
        "                                    │\n"
        "              ┌─────────────────────┼─────────────────────┐\n"
        "              ▼                     ▼                     ▼\n"
        "          SQLite               Redis(可选)           DeepSeek API\n"
        "离线流水线：TMDB → crawl → preprocess → import → analyst",
    )
    add_text_paragraph(
        doc,
        "系统采用 B/S 架构与前后端分离模式。推荐引擎在应用进程内加载电影矩阵与 CF 索引，通过缓存层加速读请求。",
    )
    add_heading(doc, "5.2 系统功能结构设计", level=2)
    add_code_block(
        doc,
        "CineInsight 电影推荐系统\n"
        "├── 数据管理模块（爬取、预处理、统计分析）\n"
        "├── 电影浏览模块（搜索筛选、详情展示）\n"
        "├── 推荐模块（热门、个性化、相似推荐）\n"
        "├── 数据分析模块（ECharts 可视化）\n"
        "├── 用户模块（注册登录、收藏评分、观影画像）\n"
        "├── 社交模块（短评、关注、Feed、片单）\n"
        "├── AI 助手模块（流式对话、工具调用）\n"
        "└── 管理后台模块（统计、流水线控制）",
    )
    add_heading(doc, "5.3 系统功能详细设计", level=2)
    add_table(
        doc,
        ["用例编号", "用例名称", "参与者", "简要说明"],
        [
            ["UC01", "浏览电影库", "游客/用户", "搜索、筛选、分页浏览电影列表"],
            ["UC02", "查看电影详情", "游客/用户", "展示元数据、相似推荐、短评列表"],
            ["UC03", "用户注册登录", "用户", "JWT 认证，维护会话状态"],
            ["UC04", "评分与收藏", "用户", "滑块评分、收藏电影，触发推荐更新"],
            ["UC05", "获取个性化推荐", "用户", "基于行为混合算法返回推荐列表"],
            ["UC06", "发布短评", "用户", "可选文字短评，支持回复与点赞"],
            ["UC07", "关注与查看动态", "用户", "关注他人，聚合短评/收藏/片单动态"],
            ["UC08", "数据洞察", "游客/用户", "查看体裁、评分等统计图表"],
            ["UC09", "AI 电影问答", "用户", "SSE 流式对话，查询片库与推荐"],
            ["UC10", "运行数据流水线", "管理员", "顺序执行爬取—导入—分析四步脚本"],
        ],
    )
    add_heading(doc, "5.4 数据库设计", level=2)
    add_text_paragraph(doc, "系统核心实体包括用户、电影、评分、收藏、短评、关注关系与片单等，主要表结构如下。")
    add_table(
        doc,
        ["表名", "说明", "关键字段"],
        [
            ["movies", "电影主表", "id, title, overview, genres, vote_average"],
            ["users", "用户账号", "id, username, password_hash, role"],
            ["ratings", "用户评分", "user_id, movie_id, score"],
            ["favorites", "收藏", "user_id, movie_id"],
            ["reviews", "短评", "user_id, movie_id, content"],
            ["follows", "关注关系", "follower_id, following_id"],
            ["watchlists", "片单", "user_id, title, is_public"],
            ["watchlist_items", "片单条目", "watchlist_id, movie_id"],
        ],
    )

    add_page_break(doc)
    add_heading(doc, "6 系统实现")
    add_heading(doc, "6.1 后端实现", level=2)
    add_text_paragraph(
        doc,
        "认证模块使用 bcrypt 哈希密码与 JWT 鉴权；电影模块支持多条件 SQL 查询与浏览历史记录；"
        "推荐模块使用 TfidfVectorizer 构建内容矩阵，基于评分与收藏共现构建 CF 邻域；"
        "数据分析由 analyst.py 预计算 JSON；社交模块支持短评与评分分离、关注 Feed 与片单；"
        "AI 助手通过 DeepSeek API 实现 SSE 流式输出与工具调用。",
    )
    add_heading(doc, "6.2 前端实现", level=2)
    add_table(
        doc,
        ["页面路由", "主要功能"],
        [
            ["/", "首页热门与推荐入口"],
            ["/movies", "片库搜索筛选"],
            ["/movies/:id", "详情、评分滑块、短评、相似推荐"],
            ["/analytics", "ECharts 六类统计图表"],
            ["/recommend", "个性化推荐"],
            ["/feed", "关注用户动态"],
            ["/profile", "观影画像、影评、片单"],
            ["/admin", "管理统计与流水线"],
        ],
    )
    add_heading(doc, "6.3 系统界面展示", level=2)
    add_text_paragraph(
        doc,
        "系统主要界面包括：首页、数据洞察页、电影详情页、个性化推荐页、AI 电影助手、个人主页与管理后台。"
        "正式提交时可在本章插入系统运行截图（图 6-1 至图 6-7）。",
    )

    add_page_break(doc)
    add_heading(doc, "7 测试")
    add_heading(doc, "7.1 测试目的", level=2)
    add_text_paragraph(
        doc,
        "验证系统各功能模块是否满足需求规格说明，重点检验数据流水线、协同过滤推荐、前后端联调及社交与 AI 功能的稳定性。",
    )
    add_heading(doc, "7.2 测试环境", level=2)
    add_table(
        doc,
        ["项目", "配置"],
        [
            ["操作系统", "Windows 10/11"],
            ["Python", "3.10+"],
            ["Node.js", "18+"],
            ["数据库", "SQLite（movies.db）"],
            ["前端地址", "http://localhost:5173"],
            ["后端地址", "http://127.0.0.1:8000"],
            ["演示账号", "admin / admin123"],
        ],
    )
    add_heading(doc, "7.3 测试结果", level=2)
    add_table(
        doc,
        ["测试编号", "测试项", "预期结果", "实际结果"],
        [
            ["T01", "电影列表搜索/筛选", "返回分页结果", "通过"],
            ["T02", "电影详情+相似推荐", "返回约8部相似电影", "通过"],
            ["T03", "用户注册登录", "JWT正常签发", "通过"],
            ["T04", "仅评分不写短评", "写入ratings并影响推荐", "通过"],
            ["T05", "发布短评", "出现在影迷说列表", "通过"],
            ["T06", "低分后个性化推荐", "该电影不再出现", "通过"],
            ["T07", "数据洞察图表", "6类图表正常渲染", "通过"],
            ["T08", "AI流式对话", "SSE逐字输出", "通过"],
            ["T09", "关注与动态Feed", "聚合关注用户行为", "通过"],
            ["T10", "管理流水线", "四步脚本顺序执行", "通过"],
        ],
    )
    add_text_paragraph(doc, "数据集规模：电影 5000 部，体裁 19 种，平均评分 6.78，平均时长 111 分钟。")

    add_page_break(doc)
    add_heading(doc, "8 总结")
    add_text_paragraph(
        doc,
        "本文设计并实现了基于协同过滤的电影推荐系统 CineInsight。系统完成了 TMDB 数据爬取与 ETL 入库、"
        "物品协同过滤与 TF-IDF 混合推荐、多维度数据可视化、用户行为与轻量社交、AI 电影助手及管理后台等模块，"
        "形成了从数据采集到推荐展示的完整闭环。测试结果表明，系统功能完整、运行稳定，推荐结果能够反映用户评分与收藏偏好，"
        "达到了软件应用实训的预期目标。",
    )
    add_text_paragraph(
        doc,
        "未来可在数据规模扩展、矩阵分解与深度学习推荐、隐式反馈采集、社交功能完善及 Docker 生产部署等方面继续改进。",
    )
    add_text_paragraph(
        doc,
        "本项目将数据库、Web 开发、推荐算法与数据分析方法融入同一系统，加深了对推荐系统工程化实现的理解。",
    )

    add_page_break(doc)
    p = doc.add_paragraph()
    run = p.add_run("参考文献")
    set_run_font(run, cn_font="黑体", size=Pt(14), bold=True)
    set_para_format(p, align=WD_ALIGN_PARAGRAPH.CENTER, first_line_indent=None)

    refs = [
        "[1] Ricci F, Rokach L, Shapira B. Recommender Systems Handbook[M]. Springer, 2015.",
        "[2] Aggarwal C C. Recommender Systems: The Textbook[M]. Springer, 2016.",
        "[3] Sarwar B, Karypis G, Konstan J, et al. Item-based collaborative filtering recommendation algorithms[C]. Proceedings of the 10th International Conference on World Wide Web, 2001: 285-290.",
        "[4] Carbonell J, Goldstein J. The use of MMR, diversity-based reranking for reordering documents and producing summaries[C]. Proceedings of SIGIR, 1998: 335-336.",
        "[5] Pedregosa F, Varoquaux G, Gramfort A, et al. Scikit-learn: Machine Learning in Python[J]. Journal of Machine Learning Research, 2011, 12: 2825-2830.",
        "[6] TMDB API Documentation[EB/OL]. https://developer.themoviedb.org/docs.",
        "[7] FastAPI Documentation[EB/OL]. https://fastapi.tiangolo.com/.",
        "[8] Vue.js 3 Documentation[EB/OL]. https://vuejs.org/.",
        "[9] Apache ECharts Documentation[EB/OL]. https://echarts.apache.org/.",
        "[10] 项亮. 推荐系统实践[M]. 北京: 人民邮电出版社, 2013.",
    ]
    for ref in refs:
        p = doc.add_paragraph()
        run = p.add_run(ref)
        set_run_font(run, cn_font="仿宋", size=Pt(10.5))
        pf = p.paragraph_format
        pf.line_spacing = Pt(22)
        pf.line_spacing_rule = WD_LINE_SPACING.EXACTLY
        pf.first_line_indent = Cm(-0.74)
        pf.left_indent = Cm(0.74)


def update_cover_and_toc(doc: Document):
    updates = {
        3: "《软件应用实训》",
        4: "期末论文",
        6: "题目（中文）：基于用户协同过滤的电影推荐系统设计与实现",
        7: "（英文）：Design and Implementation of Movie Recommendation System Based on Collaborative Filtering",
        34: "3.2 推荐算法实现\t3",
        35: "4 系统需求分析\t4",
        52: "基于用户协同过滤的电影推荐系统设计与实现",
        54: "摘  要",
        57: "关键词",
        60: "Design and Implementation of Movie Recommendation System Based on Collaborative Filtering",
        62: "Abstract",
        64: "Key words",
    }
    paras = doc.paragraphs
    for idx, text in updates.items():
        if idx < len(paras):
            replace_paragraph_text(paras[idx], text)


def update_abstract_section(doc: Document):
    paras = doc.paragraphs
    abstract_text = (
        "随着在线视频与流媒体平台的快速发展，电影内容数量呈指数级增长，用户在海量片库中快速找到符合个人兴趣的影片成为亟待解决的问题。"
        "本文以 TMDB（The Movie Database）开放数据为来源，设计并实现了一套名为 CineInsight 的电影推荐与分析 Web 系统。"
        "系统采用前后端分离架构：后端基于 FastAPI 与 SQLite 提供 RESTful 接口，前端基于 Vue 3 与 ECharts 实现片库浏览、数据可视化与交互展示；"
        "推荐模块以物品协同过滤为核心，融合 TF-IDF 内容相似度、流行度加权与 MMR 多样性重排，实现热门推荐、个性化推荐与相似电影发现。"
        "系统还集成用户收藏、评分、短评、关注动态、片单分享及 AI 电影助手等功能，形成「数据采集—分析—推荐—社区」一体化应用。"
        "经功能测试验证，系统各模块运行稳定，推荐结果能够随用户行为实时更新，达到了课程实训预期目标。"
    )
    keywords = "协同过滤；电影推荐；TF-IDF；FastAPI；数据可视化"
    abstract_en = (
        "With the rapid development of online streaming platforms, the volume of movie content has grown exponentially, "
        "making it increasingly difficult for users to discover films that match their personal interests. "
        "This paper designs and implements CineInsight, a web-based movie recommendation and analytics system powered by TMDB open data. "
        "The system adopts a decoupled front-end and back-end architecture: FastAPI with SQLite on the server side and Vue 3 with ECharts on the client side. "
        "The recommendation module centers on item-based collaborative filtering, augmented with TF-IDF content similarity, popularity weighting, and MMR diversity reranking "
        "to deliver popular, personalized, and similar-movie recommendations. Additional features include favorites, ratings, short reviews, social feeds, watchlists, and an AI movie assistant, "
        "forming an integrated pipeline from data acquisition to analytics, recommendation, and community interaction. "
        "Functional testing confirms stable operation across modules and real-time recommendation updates driven by user behavior, meeting the objectives of the software application practicum."
    )
    keywords_en = "Collaborative Filtering; Movie Recommendation; TF-IDF; FastAPI; Data Visualization"

    if len(paras) > 55:
        replace_paragraph_text(paras[55], abstract_text)
        p = paras[55]
        for run in p.runs:
            set_run_font(run, size=Pt(12))
        set_para_format(p)

    if len(paras) > 57:
        clear_paragraph(paras[57])

    if len(paras) > 58:
        p = paras[58]
        clear_paragraph(p)
        run = p.add_run("关键词：")
        set_run_font(run, cn_font="黑体", size=Pt(12), bold=True)
        run2 = p.add_run(keywords)
        set_run_font(run2, size=Pt(12))
        set_para_format(p, first_line_indent=Cm(0.74))

    if len(paras) > 63:
        replace_paragraph_text(
            paras[63],
            abstract_en,
            cn_font="Times New Roman",
            first_line_indent=Cm(0.74),
        )

    if len(paras) > 64:
        p = paras[64]
        clear_paragraph(p)
        run = p.add_run("Key words  ")
        set_run_font(run, cn_font="Times New Roman", size=Pt(14), bold=True)
        run2 = p.add_run(keywords_en)
        set_run_font(run2, cn_font="Times New Roman", size=Pt(12))
        set_para_format(p, first_line_indent=Cm(0.74))

    # style abstract headings
    for idx in (54, 57, 62, 64):
        if idx < len(paras):
            p = paras[idx]
            for run in p.runs:
                if idx in (54, 57):
                    set_run_font(run, cn_font="黑体", size=Pt(16), bold=True)
                else:
                    set_run_font(run, cn_font="Times New Roman", size=Pt(14), bold=True)
            set_para_format(p, align=WD_ALIGN_PARAGRAPH.CENTER, first_line_indent=None)

    if len(paras) > 60:
        for run in paras[60].runs:
            set_run_font(run, cn_font="Times New Roman", size=Pt(16), bold=True)
        set_para_format(paras[60], align=WD_ALIGN_PARAGRAPH.CENTER, first_line_indent=None)


def apply_section_margins(doc: Document):
    for section in doc.sections:
        section.top_margin = Cm(2.0)
        section.bottom_margin = Cm(2.0)
        section.left_margin = Cm(3.0)
        section.right_margin = Cm(2.0)


def main():
    template = find_template()
    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    shutil.copy2(template, OUTPUT)
    doc = Document(str(OUTPUT))

    apply_section_margins(doc)
    update_cover_and_toc(doc)
    update_abstract_section(doc)

    # Remove placeholder body from chapter 1 onward
    clear_body_from(doc, 67)
    build_content(doc)

    doc.save(str(OUTPUT))
    print(f"Generated: {OUTPUT}")


if __name__ == "__main__":
    main()
