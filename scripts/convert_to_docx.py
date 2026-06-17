"""
Convert 课程大作业报告 Markdown → DOCX with Chinese academic formatting (v2 — simplified robust parser).

Chinese academic formatting (per 格式要求):
  - 一级标题(Heading 1): 小2号黑体 18pt SimHei
  - 二级标题(Heading 2): 小3号黑体 15pt SimHei
  - 三级标题(Heading 3): 小4号黑体 12pt SimHei
  - 正文: 小4号仿宋体 12pt FangSong, 首行缩进2字符
  - 参考文献: 5号仿宋体 10.5pt FangSong
"""
import re, sys
from docx import Document
from docx.shared import Pt, Cm
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml.ns import qn, nsdecls
from docx.oxml import parse_xml

SIMHEI, FANGSONG, SONG = 'SimHei', 'FangSong', 'SimSun'

def set_font(run, name, size_pt, bold=False):
    run.font.size = Pt(size_pt)
    run.bold = bold
    rPr = run._element.get_or_add_rPr()
    rFonts = rPr.find(qn('w:rFonts'))
    if rFonts is None:
        rFonts = parse_xml(f'<w:rFonts {nsdecls("w")} />')
        rPr.insert(0, rFonts)
    for attr in ('w:eastAsia', 'w:ascii', 'w:hAnsi'):
        rFonts.set(qn(attr), name)

def set_spacing(p, ls=1.5, sa=0, sb=0):
    pf = p.paragraph_format
    pf.line_spacing = ls; pf.space_after = Pt(sa); pf.space_before = Pt(sb)

def add_title_page(doc):
    """Cover page."""
    for _ in range(2): doc.add_paragraph()
    for txt, font, sz in [
        ('学科分类号  0809', FANGSONG, 12),
        ('', FANGSONG, 12), ('', FANGSONG, 12), ('', FANGSONG, 12),
        ('《软件应用实训》', SIMHEI, 22),
        ('', SIMHEI, 12),
        ('期末考核', SIMHEI, 18),
        ('', SIMHEI, 12), ('', SIMHEI, 12), ('', SIMHEI, 12), ('', SIMHEI, 12),
        ('题目（中文）：基于协同过滤的电影推荐系统的设计与实现', SIMHEI, 16),
        ('', SIMHEI, 12),
        ('（英文）：Design and Implementation of Movie Recommendation System Based on Collaborative Filtering', SIMHEI, 14),
        ('', SIMHEI, 12), ('', SIMHEI, 12), ('', SIMHEI, 12), ('', SIMHEI, 12),
    ]:
        p = doc.add_paragraph()
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        if txt:
            run = p.add_run(txt); set_font(run, font, sz); set_spacing(p, ls=2.0 if '：' in txt and font==FANGSONG else 1.5)

    for item in [
        '学生姓名：　　成员1、成员2、成员3、成员4',
        '学　　号：　　2200130830、0701、0702、0825',
        '院　　系：　　计算机与人工智能学院（软件学院）',
        '专　　业：　　数据科学与大数据技术',
        '指导教师：　　              （姓名）',
        '起止日期：　　2026.03 — 2026.06',
    ]:
        p = doc.add_paragraph(); p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        run = p.add_run(item); set_font(run, FANGSONG, 14); set_spacing(p, ls=2.0)

    for _ in range(2): doc.add_paragraph()
    p = doc.add_paragraph(); p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    run = p.add_run('2026 年 6 月 18 日'); set_font(run, FANGSONG, 14)
    doc.add_page_break()

def add_toc(doc):
    """Table of contents."""
    p = doc.add_paragraph(); p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    run = p.add_run('目  录'); set_font(run, SIMHEI, 18, bold=True); set_spacing(p, sa=12)
    toc = [
        ('摘  要','I'),('关键词','I'),('Abstract','I'),('Key words','I'),
        ('1 前言','1'),('2 相关技术介绍','2'),('3 电影推荐算法设计','3'),
        ('　　3.1 协同过滤算法','3'),('　　3.2 推荐算法实验','4'),
        ('4 系统需求分析','5'),('　　4.1 可行性分析','5'),('　　4.2 需求分析','5'),
        ('5 系统总体设计','6'),('　　5.1 系统架构设计','6'),('　　5.2 系统功能结构设计','7'),
        ('　　5.3 系统功能详细设计','7'),('　　5.4 数据库设计','8'),
        ('6 系统实现','9'),('7 测试','11'),('　　7.1 测试目的','11'),
        ('　　7.2 测试环境','11'),('　　7.3 测试结果','11'),
        ('8 总结','12'),('参考文献','13'),('附录','14'),
    ]
    for item, pg in toc:
        p = doc.add_paragraph()
        p.paragraph_format.tab_stops.add_tab_stop(Cm(14.5), alignment=WD_ALIGN_PARAGRAPH.RIGHT, leader=1)
        run = p.add_run(f'{item}\t{pg}'); set_font(run, FANGSONG, 12); set_spacing(p, ls=1.8)
    doc.add_page_break()

def add_heading(doc, text, level):
    sizes = {1: 18, 2: 15, 3: 12}  # 小2, 小3, 小4
    p = doc.add_paragraph(); run = p.add_run(text)
    set_font(run, SIMHEI, sizes[level])
    sa = {1: 6, 2: 4, 3: 2}; sb = {1: 12, 2: 10, 3: 8}
    set_spacing(p, sa=sa[level], sb=sb[level])
    return p

def add_body(doc, text, indent=True):
    if not text.strip(): return
    p = doc.add_paragraph(); run = p.add_run(text)
    set_font(run, FANGSONG, 12)
    if indent: p.paragraph_format.first_line_indent = Pt(24)
    set_spacing(p)

def add_ref(doc, text):
    p = doc.add_paragraph(); run = p.add_run(text)
    set_font(run, FANGSONG, 10.5)  # 5号
    set_spacing(p, sa=2)

def add_code(doc, text):
    p = doc.add_paragraph(); run = p.add_run(text)
    set_font(run, 'Consolas', 9)
    p.paragraph_format.left_indent = Cm(1); set_spacing(p, ls=1.2)

def add_table_block(doc, headers, rows):
    table = doc.add_table(rows=1+len(rows), cols=len(headers))
    table.style = 'Table Grid'
    for i, h in enumerate(headers):
        cell = table.rows[0].cells[i]; cell.text = ''
        p = cell.paragraphs[0]; run = p.add_run(h)
        set_font(run, SIMHEI, 10.5); p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        shading = parse_xml(f'<w:shd {nsdecls("w")} w:fill="D9D9D9"/>')
        cell._element.get_or_add_tcPr().append(shading)
    for r, row in enumerate(rows):
        for c, val in enumerate(row):
            cell = table.rows[r+1].cells[c]; cell.text = ''
            p = cell.paragraphs[0]; run = p.add_run(str(val))
            set_font(run, FANGSONG, 10.5)
    doc.add_paragraph()

# ────────────────────────────────────────────────
def convert(md_path, docx_path):
    with open(md_path, 'r', encoding='utf-8') as f:
        lines = f.readlines()

    doc = Document()
    sec = doc.sections[0]
    sec.page_width = Cm(21); sec.page_height = Cm(29.7)
    sec.top_margin = Cm(2.54); sec.bottom_margin = Cm(2.54)
    sec.left_margin = Cm(3.17); sec.right_margin = Cm(3.17)

    # ── Simple line-by-line parsing ──
    # Skip frontmatter lines (lines before the second `# 基于协同过滤...`)
    # Find the body start: after the second `# 基于协同过滤...` occurrence

    # States
    MODE_SKIP = 0       # skip until body
    MODE_ABSTRACT = 1   # in abstract section
    MODE_BODY = 2       # main body
    MODE_REF = 3        # references
    MODE_APPENDIX = 4   # appendix
    MODE_CODE = 5       # code block

    mode = MODE_SKIP
    abstract_cn = []; abstract_en = []; keywords_cn = ''; keywords_en = ''
    abstract_side = None  # 'cn' or 'en'
    code_lines = []
    table_active = False; table_hdrs = []; table_data = []

    i = 0
    second_title_seen = False

    while i < len(lines):
        line = lines[i].rstrip()
        raw = lines[i]  # keep trailing spaces

        # ── Detect second title occurrence ──
        if line.strip().startswith('# ') and '基于协同过滤' in line:
            if not second_title_seen:
                second_title_seen = True
                # Generate title page + TOC
                add_title_page(doc)
                add_toc(doc)
                mode = MODE_ABSTRACT
                i += 1
                continue

        if mode == MODE_SKIP:
            i += 1
            continue

        # ── Code block toggle ──
        if line.startswith('```'):
            if mode == MODE_CODE:
                for cl in code_lines:
                    add_code(doc, cl)
                code_lines = []
                mode = MODE_BODY
            else:
                mode = MODE_CODE
            i += 1
            continue

        if mode == MODE_CODE:
            code_lines.append(line)
            i += 1
            continue

        # ── Section boundaries ──
        if line.strip() == '## 参考文献':
            mode = MODE_REF
            doc.add_page_break()
            add_heading(doc, '参考文献', 2)
            i += 1
            continue

        if line.strip().startswith('## 附录'):
            mode = MODE_APPENDIX
            doc.add_page_break()
            add_heading(doc, '附录：部署与使用说明', 2)
            i += 1
            continue

        # ── Mode-specific processing ──
        if mode == MODE_ABSTRACT:
            if line.startswith('## 摘 要'):
                abstract_side = 'cn'
                i += 1; continue
            elif line.startswith('## 关键词'):
                abstract_side = 'cn_kw'
                i += 1; continue
            elif line.startswith('### Abstract'):
                # Flush CN abstract
                p = doc.add_paragraph(); p.alignment = WD_ALIGN_PARAGRAPH.CENTER
                run = p.add_run('摘  要'); set_font(run, SIMHEI, 15)
                if abstract_cn:
                    p2 = doc.add_paragraph(); run2 = p2.add_run(' '.join(abstract_cn))
                    set_font(run2, FANGSONG, 12)
                    p2.paragraph_format.first_line_indent = Pt(24)
                if keywords_cn:
                    p3 = doc.add_paragraph(); run3a = p3.add_run('关键词：'); set_font(run3a, SIMHEI, 12)
                    run3b = p3.add_run(keywords_cn); set_font(run3b, FANGSONG, 12)
                abstract_cn = []; abstract_side = 'en'
                i += 1; continue
            elif line.startswith('### Key words'):
                # Flush EN abstract
                p = doc.add_paragraph(); p.alignment = WD_ALIGN_PARAGRAPH.CENTER
                run = p.add_run('Abstract'); set_font(run, SIMHEI, 15)
                if abstract_en:
                    p2 = doc.add_paragraph(); run2 = p2.add_run(' '.join(abstract_en))
                    set_font(run2, FANGSONG, 12)
                    p2.paragraph_format.first_line_indent = Pt(24)
                p3 = doc.add_paragraph(); run3a = p3.add_run('Key words: '); set_font(run3a, SIMHEI, 12)
                run3b = p3.add_run(keywords_en); set_font(run3b, FANGSONG, 12)
                abstract_en = []; abstract_side = None
                doc.add_page_break()
                mode = MODE_BODY
                i += 1; continue
            elif line.startswith('---'):
                i += 1; continue
            elif line.startswith('#'):
                i += 1; continue
            elif line.strip():
                if abstract_side == 'cn_kw':
                    keywords_cn = line.strip()
                    abstract_side = 'cn'
                elif abstract_side == 'cn':
                    abstract_cn.append(line.strip())
                elif abstract_side == 'en':
                    if line.startswith('### Key words'):
                        keywords_en = lines[i+1].strip() if i+1 < len(lines) else ''
                        i += 2; continue
                    abstract_en.append(line.strip())
            i += 1; continue

        # ── References ──
        if mode == MODE_REF:
            if line.startswith('[') and not line.startswith('\\['):
                add_ref(doc, line)
                i += 1; continue
            if line.startswith('---') or line.startswith('*文档版本') or line.startswith('#'):
                i += 1; continue
            if line.strip():
                add_ref(doc, line)
            i += 1; continue

        # ── Appendix ──
        if mode == MODE_APPENDIX:
            if line.startswith('### '):
                add_heading(doc, line[4:], 2)
            elif line.startswith('```'):
                mode = MODE_CODE
            elif line.startswith('|') and i+1 < len(lines) and '|---' in lines[i+1]:
                table_hdrs = [c.strip() for c in line.split('|')[1:-1]]
                table_data = []; table_active = True; i += 2; continue
            elif table_active:
                if line.startswith('|'):
                    table_data.append([c.strip() for c in line.split('|')[1:-1]])
                    i += 1; continue
                else:
                    add_table_block(doc, table_hdrs, table_data)
                    table_active = False
            elif line.strip() and not line.startswith('*') and not line.startswith('---'):
                add_body(doc, line, indent=False)
            i += 1; continue

        # ── Main body ──
        if mode == MODE_BODY:
            # Headings
            m_h1 = re.match(r'^## (\d+) (.+)', line)       # ## 1 前言
            m_h2 = re.match(r'^### (\d+\.\d+) (.+)', line)  # ### 1.1 研究背景
            m_h3 = re.match(r'^#### (\d+\.\d+\.\d+) (.+)', line)  # #### 1.1.1 ...
            m_hx = re.match(r'^### (A\.\d+) (.+)', line)   # ### A.1 环境准备 (appendix)

            if m_h1 and not line.startswith('## 关键词') and not line.startswith('## 摘'):
                add_heading(doc, f'{m_h1.group(1)} {m_h1.group(2)}', 1)
            elif m_h2:
                add_heading(doc, f'{m_h2.group(1)} {m_h2.group(2)}', 2)
            elif m_h3:
                add_heading(doc, f'{m_h3.group(1)} {m_h3.group(2)}', 3)
            elif m_hx:
                add_heading(doc, f'{m_hx.group(1)} {m_hx.group(2)}', 2)

            # Tables
            elif line.startswith('|') and i+1 < len(lines) and '|---' in lines[i+1]:
                table_hdrs = [c.strip() for c in line.split('|')[1:-1]]
                table_data = []; table_active = True; i += 2; continue
            elif table_active:
                if line.startswith('|'):
                    table_data.append([c.strip() for c in line.split('|')[1:-1]])
                    i += 1; continue
                else:
                    add_table_block(doc, table_hdrs, table_data)
                    table_active = False
                    # fall through to handle current line

            # Code block trigger in body
            elif line.startswith('```'):
                mode = MODE_CODE; i += 1; continue

            # Horizontal rule
            elif line.strip() == '---':
                i += 1; continue

            # Blockquote
            elif line.startswith('> '):
                add_body(doc, line[2:])

            # Bold text on its own line
            elif line.startswith('**') and line.endswith('**'):
                p = doc.add_paragraph(); run = p.add_run(line[2:-2])
                set_font(run, FANGSONG, 12, bold=True)
                p.paragraph_format.first_line_indent = Pt(24)

            # Formula (skip display math delimiters)
            elif line.startswith('\\[') or line.startswith('\\]') or line.startswith('\\tag'):
                i += 1; continue

            # Regular body text
            elif line.strip():
                add_body(doc, line)

            i += 1
            continue

        i += 1

    doc.save(docx_path)
    print(f'OK — saved to {docx_path}')
    print(f'  Paragraphs: {len(doc.paragraphs)}')
    total = sum(len(p.text) for p in doc.paragraphs)
    print(f'  Total chars: {total}')

if __name__ == '__main__':
    md = sys.argv[1] if len(sys.argv) > 1 else 'd:/sx/movie_analysis_system/docs/课程大作业报告_new.md'
    docx = sys.argv[2] if len(sys.argv) > 2 else 'd:/sx/movie_analysis_system/docs/课程大作业报告_new.docx'
    convert(md, docx)
