# -*- coding: utf-8 -*-
"""build_biweekly_report.py — 生成《近两周工作汇报》(W3–W4) 文档。

内容 = 已完成的知识库工作(附 6 张成果图) + Agent 与流式输出的学习总结(1 张整理图)。
"""
import os

from docx import Document
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Cm, Pt, RGBColor

ROOT = r"D:\medproject"
FIG = os.path.join(ROOT, "docs", "周报配图", "两周汇报")
OUT = os.path.join(ROOT, "docs", "近两周工作汇报.docx")

NAVY = RGBColor(0x1F, 0x38, 0x64)
BLUE = RGBColor(0x2E, 0x5C, 0x8A)
GREY = RGBColor(0x59, 0x59, 0x59)
DARK = RGBColor(0x1A, 0x1A, 0x1A)

doc = Document()
sec = doc.sections[0]
sec.page_width = Cm(21.59)
sec.page_height = Cm(27.94)
sec.left_margin = Cm(3.0)
sec.right_margin = Cm(3.0)
sec.top_margin = Cm(2.4)
sec.bottom_margin = Cm(2.2)

normal = doc.styles["Normal"]
normal.font.name = "Times New Roman"
normal.font.size = Pt(10.5)
normal.font.color.rgb = DARK
normal._element.rPr.rFonts.set(qn("w:eastAsia"), "宋体")
normal.paragraph_format.line_spacing = 1.26
normal.paragraph_format.space_after = Pt(4)


def _font(run, size=10.5, bold=False, color=DARK, ascii_font="Times New Roman", ea="宋体"):
    run.font.size = Pt(size)
    run.font.bold = bold
    run.font.color.rgb = color
    run.font.name = ascii_font
    run._element.rPr.rFonts.set(qn("w:eastAsia"), ea)


def _shade(element, fill):
    shd = OxmlElement("w:shd")
    shd.set(qn("w:val"), "clear")
    shd.set(qn("w:color"), "auto")
    shd.set(qn("w:fill"), fill)
    element.append(shd)


def _bottom_border(p, color="1F3864", size=8):
    pPr = p._p.get_or_add_pPr()
    pBdr = OxmlElement("w:pBdr")
    bottom = OxmlElement("w:bottom")
    bottom.set(qn("w:val"), "single")
    bottom.set(qn("w:sz"), str(size))
    bottom.set(qn("w:space"), "4")
    bottom.set(qn("w:color"), color)
    pBdr.append(bottom)
    pPr.append(pBdr)


def h1(text):
    p = doc.add_paragraph()
    p.paragraph_format.space_before = Pt(14)
    p.paragraph_format.space_after = Pt(6)
    p.paragraph_format.keep_with_next = True
    _font(p.add_run(text), 14, True, NAVY, "微软雅黑", "微软雅黑")
    _bottom_border(p)
    return p


def h2(text):
    p = doc.add_paragraph()
    p.paragraph_format.space_before = Pt(9)
    p.paragraph_format.space_after = Pt(3)
    p.paragraph_format.keep_with_next = True
    _font(p.add_run(text), 11.5, True, BLUE, "微软雅黑", "微软雅黑")
    return p


def body(text):
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
    p.paragraph_format.first_line_indent = Cm(0.74)
    p.paragraph_format.line_spacing = 1.26
    p.paragraph_format.space_after = Pt(4)
    for i, seg in enumerate(text.split("**")):
        if not seg:
            continue
        _font(p.add_run(seg), 10.5, i % 2 == 1)
    return p


def bullet(text):
    p = doc.add_paragraph()
    p.paragraph_format.left_indent = Cm(0.75)
    p.paragraph_format.first_line_indent = Cm(-0.35)
    p.paragraph_format.space_after = Pt(2)
    p.paragraph_format.line_spacing = 1.26
    _font(p.add_run("· "), 10.5, False, BLUE)
    for i, seg in enumerate(text.split("**")):
        if not seg:
            continue
        _font(p.add_run(seg), 10.5, i % 2 == 1)
    return p


def caption(text):
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.paragraph_format.space_before = Pt(0)
    p.paragraph_format.space_after = Pt(8)
    _font(p.add_run(text), 9, False, GREY)
    return p


def figure(name, width_cm, cap):
    path = os.path.join(FIG, name)
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.paragraph_format.space_before = Pt(4)
    p.paragraph_format.space_after = Pt(2)
    p.paragraph_format.keep_with_next = True
    p.add_run().add_picture(path, width=Cm(width_cm))
    caption(cap)


def table(headers, rows, widths, font_size=9.2, keep_together=False):
    t = doc.add_table(rows=1, cols=len(headers))
    t.style = "Table Grid"
    t.alignment = WD_TABLE_ALIGNMENT.CENTER
    t.autofit = False
    layout = OxmlElement("w:tblLayout")
    layout.set(qn("w:type"), "fixed")
    t._tbl.tblPr.append(layout)

    trPr0 = t.rows[0]._tr.get_or_add_trPr()
    trPr0.append(OxmlElement("w:tblHeader"))
    for i, htxt in enumerate(headers):
        cell = t.rows[0].cells[i]
        _shade(cell._tc.get_or_add_tcPr(), "1F3864")
        cell.text = ""
        p = cell.paragraphs[0]
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        p.paragraph_format.space_before = Pt(2)
        p.paragraph_format.space_after = Pt(2)
        _font(p.add_run(htxt), font_size, True, RGBColor(0xFF, 0xFF, 0xFF), "微软雅黑", "微软雅黑")

    for ridx, row in enumerate(rows):
        cells = t.add_row().cells
        for i, val in enumerate(row):
            cell = cells[i]
            cell.text = ""
            p = cell.paragraphs[0]
            p.paragraph_format.space_before = Pt(2)
            p.paragraph_format.space_after = Pt(2)
            p.paragraph_format.line_spacing = 1.15
            if i == 0:
                p.alignment = WD_ALIGN_PARAGRAPH.CENTER
            for k, seg in enumerate(str(val).split("**")):
                if not seg:
                    continue
                _font(p.add_run(seg), font_size, k % 2 == 1)
            if ridx % 2 == 1:
                _shade(cell._tc.get_or_add_tcPr(), "EDF1F7")

    for ridx, row in enumerate(t.rows):
        trPr = row._tr.get_or_add_trPr()
        cant = OxmlElement("w:cantSplit")
        trPr.append(cant)
        for i, w in enumerate(widths):
            row.cells[i].width = Cm(w)
        if keep_together and ridx < len(t.rows) - 1:
            for cell in row.cells:
                for para in cell.paragraphs:
                    para.paragraph_format.keep_with_next = True
    doc.add_paragraph().paragraph_format.space_after = Pt(0)
    return t


def callout(title, text, fill="F2F6FC", bar="1F3864"):
    t = doc.add_table(rows=1, cols=1)
    t.autofit = False
    cell = t.cell(0, 0)
    cell.width = Cm(15.2)
    tcPr = cell._tc.get_or_add_tcPr()
    _shade(tcPr, fill)
    borders = OxmlElement("w:tcBorders")
    for edge, sz, col in (("left", 24, bar), ("top", 4, fill), ("bottom", 4, fill), ("right", 4, fill)):
        el = OxmlElement(f"w:{edge}")
        el.set(qn("w:val"), "single")
        el.set(qn("w:sz"), str(sz))
        el.set(qn("w:color"), col)
        borders.append(el)
    tcPr.append(borders)

    p = cell.paragraphs[0]
    p.paragraph_format.space_before = Pt(4)
    p.paragraph_format.space_after = Pt(2)
    _font(p.add_run(title), 9.6, True, NAVY, "微软雅黑", "微软雅黑")
    p2 = cell.add_paragraph()
    p2.paragraph_format.space_before = Pt(0)
    p2.paragraph_format.space_after = Pt(4)
    p2.paragraph_format.line_spacing = 1.3
    _font(p2.add_run(text), 9.6, False, DARK)
    doc.add_paragraph().paragraph_format.space_after = Pt(0)


def footer():
    p = sec.footer.paragraphs[0]
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    _font(p.add_run("医学知识库 · 近两周工作汇报（2026-11-16 — 11-29）　　"), 8.5, False, GREY)
    run = p.add_run()
    fld_begin = OxmlElement("w:fldChar")
    fld_begin.set(qn("w:fldCharType"), "begin")
    instr = OxmlElement("w:instrText")
    instr.set(qn("xml:space"), "preserve")
    instr.text = " PAGE "
    fld_end = OxmlElement("w:fldChar")
    fld_end.set(qn("w:fldCharType"), "end")
    run._r.append(fld_begin)
    run._r.append(instr)
    run._r.append(fld_end)
    _font(run, 8.5, False, GREY)


footer()

# ================================================================ 标题
p = doc.add_paragraph()
p.paragraph_format.space_before = Pt(2)
p.paragraph_format.space_after = Pt(2)
_font(p.add_run("医学知识库 · 工作汇报"), 9.5, True, BLUE, "微软雅黑", "微软雅黑")

p = doc.add_paragraph()
p.paragraph_format.space_before = Pt(0)
p.paragraph_format.space_after = Pt(2)
_font(p.add_run("近两周工作汇报"), 24, True, NAVY, "微软雅黑", "微软雅黑")

p = doc.add_paragraph()
p.paragraph_format.space_before = Pt(0)
p.paragraph_format.space_after = Pt(10)
_font(p.add_run("PDF 知识库系统 · Agent 与流式输出学习　｜　2026-11-16 — 2026-11-29"), 11, False, BLUE,
      "微软雅黑", "微软雅黑")

table(
    ["项目", "内容"],
    [
        ["汇报周期", "2026-11-16 — 2026-11-29（第 3—4 周）"],
        ["方向定位", "B-05 医疗问答 / 医学知识库（RAG 线）"],
        ["两周产出", "① 可运行、可演示的 PDF 知识库问答系统　② 两篇周报　③ Agent 与流式输出学习总结"],
        ["演示入口", "code\\kb_agent\\kb_web.py → http://127.0.0.1:5001"],
        ["资料来源", "4 份中文医学指南 PDF，共 747 页"],
    ],
    [3.0, 12.2],
)

# ================================================================ 一
h1("一、两周概览")
body("这两周的工作分两条线。第一条是把 4 份医学指南 PDF 做成一套可溯源的知识库问答系统：能解析、能检索、能带页码回答，这部分已经跑起来、能演示；第二条是系统学习 Agent 智能体与流式输出，边学边对照自己的系统，弄清楚下一步该补什么。汇报按这两条线展开，最后给下一阶段的计划。")
table(
    ["关键指标", "结果"],
    [
        ["语料规模", "4 份指南 / 747 页 / 约 65 万字"],
        ["可检索块", "4804 块，每块带文件名与页码"],
        ["回答模式", "摘录约 0.15 秒 / AI 约 3 秒"],
        ["检索命中 source-hit@5", "92%（纯向量 92%，混合检索 92%）"],
        ["资料内 12 题", "12 题全部答出"],
        ["资料外 4 题", "拒答 1 题（复测，见 2.5）"],
    ],
    [5.2, 9.6],
)
callout("一句话结论",
        "“能答、能溯源”已经跑通；“该拒的还没完全拒住”。下一步先补拒答这个洞，再谈扩语料和检索优化。")

# ================================================================ 二
h1("二、PDF 知识库：从指南到可溯源的答案")
h2("2.1 系统总览")
body("系统的目标很具体：给几份指南 PDF，用户用中文提问，返回原文片段和页码，点页码能看到 PDF 原页；资料里没有的，明确说没有。整条链路分两段——离线建库和在线问答（图 1）。")
figure("图1_系统数据流.png", 12.4, "图 1  系统数据流：上为离线建库，下为在线问答；4804 块全部带页码元数据")

h2("2.2 入库：两种 PDF、两步处理")
body("PDF 要分两种。文字型 PDF 内部有文本层，用 PyMuPDF 按页就能抽出文字；扫描件本质是一页页图片，没有文本层，直接抽是空的，必须走 OCR。四份资料里，乳腺癌、肺癌、鼻咽癌三份指南是文字型；BI-RADS 图谱 547 页是扫描件，用 RapidOCR 全部跑了一遍（先检测文字区域，再逐框识别，CPU 推理，一页 2—5 秒）。")
body("抽出来的文本按页存成 txt，文件名里带页码。之后清洗掉页眉页脚、接上被换页切断的句子，再按 160 字切块、块间重叠 30 字。为什么切：整份文档只算一个向量，语义会被平均掉，检索等于瞎猜；160 字能让一块聚焦一个主题，30 字重叠是防止答案正好卡在两块交界处被切断。每块的身份写成“文件名#序号”，文件名带页码，一条引用才能落到具体哪一页。")
table(
    ["文档", "类型", "页数", "块数"],
    [
        ["BI-RADS 图谱 2013", "扫描件（OCR）", "547", "2156"],
        ["乳腺癌诊治指南 2026", "文字型", "98", "1413"],
        ["肺癌临床诊疗 2024", "文字型", "39", "962"],
        ["鼻咽癌诊疗指南", "文字型", "63", "273"],
        ["合计", "—", "747", "4804"],
    ],
    [6.0, 3.8, 2.6, 2.8],
    keep_together=True,
)

h2("2.3 检索与回答")
body("检索走两路：向量一路用 bge-small-zh 把问题和块都编码成 512 维向量，算余弦相似度，负责“意思像”；关键词一路用中文 BM25，按二字词打分，负责“字面像”。两路排名用 RRF 融合（按 1/(60+排名) 加权），好处是不用管两边分数量纲。检索前先判意图，分症状、治疗、药物、检查、预防随访、概念六类，置信度低于 0.45 的归“开放问题”。")
body("回答有两种模式。默认摘录模式不调大模型，约 0.15 秒，把检索到的原文和页码直接列出来（图 2）；AI 模式用 glm-4-flash，约 3 秒，把原文组织成回答并在引用处标编号。两种模式下方都有页码按钮，点开就是 PDF 对应页的截图（图 3），可以当场核对。")
figure("图2_摘录问答.png", 11.6, "图 2  摘录模式实测：问“乳腺癌的内分泌治疗”，返回 5 条原文，每条带文件名与页码")
figure("图3_页码溯源.png", 8.4, "图 3  点页码核对原件：打开 PDF 第 34 页（指南印刷页码为 42，差 8 页为封面、前言、目录）")

h2("2.4 评测结果")
body("评测先定口径：资料内的题看“答没答出来”，资料外的题看“有没有拒答”，检索看 source-hit@5（前 5 块里有没有正确文档）。这一轮的结果：资料内 12 题全部答出；检索命中率纯向量 92%、混合检索 92%；资料外 4 题只拒住 1 题（图 4）。")
body("需要说明两点：第一，“答出”不等于“答对”，引用段落是否真的支撑结论还要人工核验，这是下一步评测报告要补的；第二，拒答这一项在复测时被自己推翻过一次，下面单独说。")
figure("图4_评测看板.png", 12.6, "图 4  语料构成与评测复核（2026-11-22 实测）：检索达标，拒答未达标")

h2("2.5 复核发现的问题")
body("复测资料外问题时发现，拒答没有设计时想的可靠。“今天天气怎么样”被拒了（相似度 0.39，低于 0.40 阈值，图 5），但“肝癌的介入治疗适应症”（0.638）、“感冒发烧吃什么药”（0.559）、“糖尿病怎么控制血糖”（0.508）都放行了，系统于是拿乳腺癌的段落去答肝癌（图 6）。原因有两层：bge 对短中文问句的相似度整体偏高，0.4—0.6 是常态，单一阈值不可移植；词面校验只问“有没有共同二字词”，被“怎么、治疗、药”这类通用词骗过去。")
body("另外还有三个问题：扫描件 OCR 有噪声，页眉有时被插进句子中间，参考文献的尾巴也混进正文块；网页显示的页码是 PDF 页序，和指南印刷页码差 8 页，核对的人会疑惑；混合检索在现有语料上没有超过纯向量（都是 92%），语料小、专有名词少，BM25 没有发挥空间。还有一个硬约束：16GB 内存下 Neo4j、本地 7B 模型、bge 三者不能共存，图谱双引擎只能默认关掉。")
figure("图5_资料外拒答.png", 10.8, "图 5  资料外问题正常拒答：给出相似度与阈值，并声明本库覆盖范围")
figure("图6_拒答漏洞.png", 11.6, "图 6  复核发现的拒答漏洞：问“肝癌的介入治疗适应症”，系统拿乳腺癌指南硬答（相似度 0.638）")

# ================================================================ 三
h1("三、学习：Agent 智能体与流式输出")
body("这两周把 Agent 智能体与流式输出系统学了一遍，边看边对照自己的系统做笔记。下面写的是理解，不是新写的代码——学习要落到项目上，还差动手验证这一步。")

h2("3.1 Agent 是什么")
body("普通对话是问一句答一句；Agent 是给模型一批工具，让它自己决定什么时候调哪个、拿到结果后决定下一步，循环到能回答为止。所以 Agent 的核心不是提示词写得多花，而是三件事：**工具、循环、可观测**——工具是确定性函数，循环是“模型→工具→模型”的重复，可观测是每一步都能看到调了什么、返回了什么。")
body("这也解释了 RAG 和 Agent 的关系：RAG 是 Agent 可以调用的一个工具，不是 Agent 的同义词。RAG 负责“把相关文档捞出来”，Agent 负责“决定什么时候捞、捞几篇、够不够”。")

h2("3.2 一次任务的执行序列与流式")
body("Agent 一次任务要串好几次模型和工具调用，十几秒很正常。如果等全部跑完再一次性返回，用户看到的就是一个卡住的界面；流式输出把“现在在干什么”暴露出来（图 7）。")
body("这里有个容易混淆的点：Agent 流的不是一段文字，而是一串事件。调工具时，流里先出现“要调用某个工具”的消息块，然后是这个工具的结果，最后才是模型组织好的回答。所以前端要把“正在调用工具”和“正在生成回答”当成两类事件分开显示，不能混成一个 loading。")
figure("图7_Agent流式事件.png", 12.0, "图 7  Agent 一次任务里的流式事件：invoke 一次给全量，values 给状态快照，messages 给 token 增量")

h2("3.3 三种消费方式")
table(
    ["方式", "拿到什么", "适合场景", "注意点"],
    [
        ["invoke", "全部跑完后的最终结果", "后台任务、批处理", "交互场景会长时间空白"],
        ["stream(values)", "每完成一步的完整状态快照", "开发调试、看全过程", "含历史消息，直接打印会重复"],
        ["stream(messages)", "token 级增量", "前端逐字渲染", "工具调用块与文本块要分开处理"],
    ],
    [3.4, 5.0, 3.8, 3.8],
    keep_together=True,
)
body("一个实用的处理办法是记一个“已打印长度”的游标，每次只取新增的部分，这样即使用快照模式也不会重复。")

h2("3.4 ReAct 与中间件")
body("ReAct 是“想一步、做一步”：模型先输出思考过程，决定调哪个工具、传什么参数；工具返回后，模型基于结果继续想，直到能给出答案。它把推理和行动放进同一个循环，能力上限取决于工具设计和循环的停止条件（模型不再要工具，或到最大步数）。")
body("中间件是给 Agent 的每一步加钩子：模型调用前后、工具调用前后都可以插逻辑，典型用途是日志、重试、权限控制和敏感信息拦截。它的价值是把工程上必须有的东西从业务代码里拆出来，不用每加一个需求就改主流程。")

h2("3.5 对照自己的系统")
body("把学到的和现有系统对了一遍，差距很清楚：网页里的流式（SSE）现在只流“模型生成”这一种 token，摘录模式甚至不经过模型；也就是说，现在做的是“单次调用的流式”，不是“Agent 的流式”。如果下一步要做多步流程——先检索、再核对、再总结——就必须补上“工具事件”这一类消息，前端也要能分阶段提示。这是学习之后最明确的一个待办。")

# ================================================================ 四
h1("四、下一阶段计划")
table(
    ["优先级", "事项", "具体做法", "目标"],
    [
        ["1", "修复拒答", "领域闸门：病种与术语表 + 开放意图单独阈值；30—50 题重新标定", "跨病种拒答 ≥90%"],
        ["2", "扩充语料", "肝癌方向 10—20 份指南、共识、说明书", "入库 500+ 块"],
        ["3", "检索优化", "切块 160/300/500 对比、混合权重、rerank", "Recall@5 有提升"],
        ["4", "流式事件落地", "网页增加“检索中 / 生成中”分阶段事件", "过程可见"],
        ["5", "评测升级", "题库 30—50 题（含 10 条域外），出评测报告", "三指标 + 逐条核验"],
    ],
    [1.6, 3.2, 8.0, 2.4],
    keep_together=True,
)

# ================================================================ 五
h1("五、产出清单")
bullet("**代码**：code\\kb_agent（kb_rag.py 检索引擎、kb_web.py 网页服务、extract_pdfs.py / ocr_pdf.py 解析、eval_qa.py / eval_recall.py 评测）")
bullet("**数据**：corpus\\pdf 4 份原件、corpus\\text 747 页按页文本、corpus\\chroma 向量库（4804 块）")
bullet("**文档**：系统交接文档、W3 执行手册、第 3/4 周周报")
bullet("**演示**：双击 demo_env\\启动知识库.lnk，或运行 kb_web.py 后访问 5001 端口")

body("一句话总结：这两周把“PDF 变成能溯源的知识库”跑通了，也把“Agent 的流式到底流什么”想明白了；系统现在能答、能溯源，但还不能完全拒住不该答的问题——下一步先补这个洞，再谈扩语料和优化。")

doc.save(OUT)
print("saved:", OUT)
