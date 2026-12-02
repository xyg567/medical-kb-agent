# -*- coding: utf-8 -*-
"""build_week3_doc.py — 生成《第三周周报》（含 6 张配图），格式对齐前两周周报。"""
import os

from docx import Document
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml.ns import qn
from docx.shared import Cm, Pt, RGBColor

ROOT = r"D:\medproject"
FIG = os.path.join(ROOT, "docs", "周报配图", "第三周")
OUT = os.path.join(ROOT, "docs", "第三周周报.docx")

doc = Document()
sec = doc.sections[0]
sec.page_width = Cm(21.59)
sec.page_height = Cm(27.94)
sec.left_margin = Cm(3.175)
sec.right_margin = Cm(3.175)
sec.top_margin = Cm(2.54)
sec.bottom_margin = Cm(2.54)

normal = doc.styles["Normal"]
normal.font.name = "Times New Roman"
normal.font.size = Pt(11)
normal.font.color.rgb = RGBColor(0x1A, 0x1A, 0x1A)
normal._element.rPr.rFonts.set(qn("w:eastAsia"), "宋体")
normal.paragraph_format.line_spacing = 1.35
normal.paragraph_format.space_after = Pt(6)


def title(text):
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.paragraph_format.space_before = Pt(0)
    p.paragraph_format.space_after = Pt(14)
    r = p.add_run(text)
    r.font.size = Pt(16)
    r.font.bold = True
    r.font.name = "黑体"
    r._element.rPr.rFonts.set(qn("w:eastAsia"), "黑体")
    return p


def body(text):
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
    p.paragraph_format.first_line_indent = Cm(0.78)
    p.paragraph_format.line_spacing = 1.35
    p.paragraph_format.space_after = Pt(6)
    parts = text.split("**")
    for i, seg in enumerate(parts):
        if not seg:
            continue
        r = p.add_run(seg)
        r.font.size = Pt(11)
        r.font.bold = i % 2 == 1
        r.font.name = "Times New Roman"
        r._element.rPr.rFonts.set(qn("w:eastAsia"), "宋体")
    return p


def figure(name, width_cm, caption):
    path = os.path.join(FIG, name)
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.paragraph_format.space_before = Pt(6)
    p.paragraph_format.space_after = Pt(2)
    p.paragraph_format.keep_with_next = True
    p.add_run().add_picture(path, width=Cm(width_cm))

    c = doc.add_paragraph()
    c.alignment = WD_ALIGN_PARAGRAPH.CENTER
    c.paragraph_format.space_before = Pt(0)
    c.paragraph_format.space_after = Pt(10)
    r = c.add_run(caption)
    r.font.size = Pt(9)
    r.font.name = "Times New Roman"
    r._element.rPr.rFonts.set(qn("w:eastAsia"), "宋体")


title("第三周周报")
body("本周进入专项阶段第一周，任务是把上一周手写的玩具 RAG 升级成一套能用的医学知识库：真实 PDF 指南入库、扫描件 OCR、分类问答、页码级溯源，并给出第一版评测基线。这周主线基本跑通了，也踩出一个必须马上修的坑。")

body("**学习方面**，这周主要搞明白三件事。一是 PDF 的两种形态：文字型 PDF 内部有文本层，按页就能抽出来；扫描件本质是一张张照片，没有文本层，必须走 OCR。RapidOCR 是“先检测哪里有字、再逐框识别”，用 ONNX 在 CPU 上跑，不用装 torch，一页 2–5 秒，五百多页就是半小时以上的纯算力，所以只对有价值的页跑，不是无脑全量。二是切块和溯源的关系：整份 98 页文档只算一个向量，语义会被平均掉，检索等于瞎猜；切成 160 字一块、块间重叠 30 字，每块只讲一个主题，向量才有区分度，重叠是防止答案正好卡在两块交界处被切断。块的身份用“文件名#序号”表示，文件名里带页码，一条引用才能落到“哪份文件第几页”。三是检索与评测：bge-small-zh 把每块压成 512 维向量，问题也压成向量算余弦相似度；BM25 用中文二字词补关键词这一路；两路排名用 RRF 融合，好处是不用管两边分数量纲不一样。评测先定指标再谈优化——source-hit@5 看“前 5 块里有没有正确文档”，拒答正确率看“资料外的问题有没有被拦住”。")

body("**进展方面**，系统已经能实际演示了，代码在 code\\kb_agent，网页跑在 5001 端口。语料上，4 份指南共 747 页、65 万字，切成 4804 块全部带页码入库：BI-RADS 图谱 2156 块（547 页，扫描件全量 OCR）、乳腺癌指南 1413 块、肺癌 962 块、鼻咽癌 273 块。功能上，上传 PDF 会自动判文字型还是扫描型再分别解析，OCR 支持断点续跑；意图分 6 类（症状、治疗、药物、检查、预防随访、概念），置信度低于 0.45 归“开放问题”；问答有两条路：摘录模式（默认，不调大模型，约 0.15 秒直接给原文和页码）和 AI 模式（智谱 glm-4-flash，约 3 秒，把原文组织成回答并标 [编号]）；回答底部的页码可以点开看原 PDF 那一页的截图；多轮追问会把“那副作用呢”这类省略句补成完整问题；输出走 SSE 流式；另外补了一份交接文档和双击即用的一键启动器，保证关掉对话也能接着跑。11/18 的首版评测是：资料内 12 题全部答出，source-hit@5 纯向量 92%、混合检索 92%，资料外 3 题拒答 3/3——最后这个数后来被我自己推翻了，见问题部分。")

figure("图1_系统数据流架构.png", 14.0,
       "图 1  系统数据流：上为离线建库，下为在线问答；4804 块全部带页码元数据")

figure("图2_网页摘录问答实测.png", 13.0,
       "图 2  摘录模式实测：问“乳腺癌的内分泌治疗”，返回 5 条原文，每条带文件名与页码")

figure("图3_页码溯源点击核对原件.png", 10.6,
       "图 3  点页码核对原件：打开 PDF 第 34 页（指南印刷页码为 42，差 8 页是封面、前言、目录）")

body("**问题方面**，这周最大的收获是发现“拒答”没有想象中可靠，而且是我自己复核出来的。第一，跨病种问题会被硬答。用 4 道资料外题复测，只有“今天天气怎么样”被拒（相似度 0.39，低于 0.40 的阈值），另外三道全部放行：肝癌的介入治疗适应症 0.638、感冒发烧吃什么药 0.559、糖尿病怎么控制血糖 0.508。系统于是拿着乳腺癌、肺癌的段落回答肝癌问题，引用和页码都“有”，内容却是错的，这比直接拒答危险得多。原因有两层：bge 对短中文问句的相似度整体偏高，0.4–0.6 是常态，单一阈值不可移植；词面校验只问“有没有共同二字词”，被“怎么、治疗、药”这类通用词骗过去了。11/18 那次的 3/3 口径太窄——三题里两道是生活类问题，换成真实的跨病种问题就露馅了。第二，语料清洗还有噪声：OCR 把页眉插进了句子中间，参考文献尾巴也混进正文块（图 5 第 [1] 条开头就是“[J].中国癌症杂志…”），既影响阅读也污染向量。第三，页码口径不统一：网页显示的是 PDF 页序，和指南印刷页码差 8 页，核对的人会愣一下，要么改叫“PDF 第 X 页”，要么做映射表。第四，内存是硬约束，16GB 下 Neo4j、7B 本地模型、bge 三者不能共存，图谱双引擎只能默认关掉，这周没有更好的办法。第五，混合检索没有超过纯向量（92% 对 92%），语料小、专有名词少，BM25 没有发挥空间，等语料扩到肝癌 10–20 份再看。")

figure("图4_资料外诚实拒答.png", 14.0,
       "图 4  资料外问题拒答：给出相似度与阈值，并声明本库的覆盖范围")

figure("图5_拒答漏洞_跨病种误答.png", 13.0,
       "图 5  复核发现的拒答漏洞：问“肝癌的介入治疗适应症”，系统拿乳腺癌指南第 33/75/85/94 页硬答（相似度 0.638，高于阈值）")

figure("图6_语料与评测看板.png", 14.0,
       "图 6  语料构成与本周评测复核（2026-11-22 实测）：检索达标，拒答未达标")

body("**下周计划**（W4，11/23–11/29）：第一优先是把拒答修好，这是“可溯源”定位的底线。做法是加“领域闸门”：病种与术语表、开放意图单独阈值、可选的 LLM 兜底裁判，再用 30–50 题（含 10 条域外）重新标定，而不是拍脑袋改 0.4。第二是扩语料：肝癌方向 10–20 份指南、共识、说明书，入库 500+ 块，把“肝癌问题”从域外变成域内，这同时是跟影像组对齐病种的准备。第三是检索优化：切块 160/300/500 三组对比、混合检索权重、上 bge-reranker 重排，指标看 Recall@5 和引用准确率。第四是清洗与展示：截断参考文献、去页眉重复行、摘录按句号截断。第五是评测升级：题库扩到 30–50 题，出评测报告草表，作为 W6 正式报告的基础。")

body("一句总结：这周把“能答、能溯源”跑通了，但“该拒的能拒住”还没做到——下周先补这个洞，再谈扩语料和优化。")

doc.save(OUT)
print("saved:", OUT)
