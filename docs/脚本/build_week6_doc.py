# -*- coding: utf-8 -*-
"""build_week6_doc.py — 生成《第六周周报》（对齐智能体项目组周报的结构与风格）。

结构：概览表 → 学习内容 → 项目内容(2.1–2.6) → 问题解决 → 评测结果 → 下周计划 → 小结 → 附提交清单
"""
import os

from docx import Document
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Cm, Pt, RGBColor

ROOT = r"D:\medproject"
FIG = os.path.join(ROOT, "docs", "周报配图", "第六周")
OUT = os.path.join(ROOT, "docs", "第六周周报.docx")

DARK = RGBColor(0x1A, 0x1A, 0x1A)
GREY = RGBColor(0x59, 0x59, 0x59)
NAVY = RGBColor(0x1F, 0x38, 0x64)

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
normal.paragraph_format.line_spacing = 1.32
normal.paragraph_format.space_after = Pt(6)


def _font(run, size=10.5, bold=False, color=DARK, ascii_font="Times New Roman", ea="宋体"):
    run.font.size = Pt(size)
    run.font.bold = bold
    run.font.color.rgb = color
    run.font.name = ascii_font
    run._element.rPr.rFonts.set(qn("w:eastAsia"), ea)


def title(text):
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.paragraph_format.space_before = Pt(0)
    p.paragraph_format.space_after = Pt(4)
    _font(p.add_run(text), 18, True)


def date_line(text):
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.paragraph_format.space_after = Pt(12)
    _font(p.add_run(text), 10, False, GREY)


def h1(text):
    p = doc.add_paragraph()
    p.paragraph_format.space_before = Pt(14)
    p.paragraph_format.space_after = Pt(5)
    p.paragraph_format.keep_with_next = True
    _font(p.add_run(text), 14, True, NAVY, "黑体", "黑体")


def h2(text):
    p = doc.add_paragraph()
    p.paragraph_format.space_before = Pt(9)
    p.paragraph_format.space_after = Pt(3)
    p.paragraph_format.keep_with_next = True
    _font(p.add_run(text), 11.5, True, NAVY, "黑体", "黑体")


def body(text, indent=True):
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
    if indent:
        p.paragraph_format.first_line_indent = Cm(0.74)
    p.paragraph_format.line_spacing = 1.32
    p.paragraph_format.space_after = Pt(6)
    for i, seg in enumerate(text.split("**")):
        if not seg:
            continue
        _font(p.add_run(seg), 10.5, i % 2 == 1)
    return p


def caption(text):
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.paragraph_format.space_before = Pt(0)
    p.paragraph_format.space_after = Pt(10)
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

    for i, htxt in enumerate(headers):
        cell = t.rows[0].cells[i]
        cell.text = ""
        p = cell.paragraphs[0]
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        p.paragraph_format.space_before = Pt(2)
        p.paragraph_format.space_after = Pt(2)
        _font(p.add_run(htxt), font_size, True, DARK, "黑体", "黑体")

    for ridx, row in enumerate(rows):
        cells = t.add_row().cells
        for i, val in enumerate(row):
            cell = cells[i]
            cell.text = ""
            p = cell.paragraphs[0]
            p.paragraph_format.space_before = Pt(2)
            p.paragraph_format.space_after = Pt(2)
            p.paragraph_format.line_spacing = 1.2
            if i == 0:
                p.alignment = WD_ALIGN_PARAGRAPH.CENTER
            for k, seg in enumerate(str(val).split("**")):
                if not seg:
                    continue
                _font(p.add_run(seg), font_size, k % 2 == 1)

    for ridx, row in enumerate(t.rows):
        trPr = row._tr.get_or_add_trPr()
        trPr.append(OxmlElement("w:cantSplit"))
        for i, w in enumerate(widths):
            row.cells[i].width = Cm(w)
        if keep_together and ridx < len(t.rows) - 1:
            for cell in row.cells:
                for para in cell.paragraphs:
                    para.paragraph_format.keep_with_next = True
    doc.add_paragraph().paragraph_format.space_after = Pt(0)
    return t


# ================================================================ 标题
title("第六周周报")
date_line("2026 年 12 月 13 日")

# ================================================================ 本周概览
table(
    ["类别", "本周新增", "对应文件"],
    [
        ["记忆", "三层记忆（短期/中期/长期）与会话级存储", "memory.py"],
        ["上下文", "提示词注入上下文块，首轮为空不注入", "kb_rag.py"],
        ["生成", "提示词 v2、引用校验、云端熔断、final 事件", "kb_rag.py"],
        ["边界", "闸门前移、词表分级（强/弱负向）、理由码", "kb_rag.py"],
        ["界面", "会话历史、引用悬停、覆盖矩阵、缩略图、卡片化、移动端", "kb_web.py"],
        ["数据", "术语索引（药物 27 / 检查 8 / 病种 106 / 治疗 8）", "build_terms.py、data/terms.json"],
    ],
    [2.2, 9.6, 4.0],
    keep_together=True,
)

# ================================================================ 一、学习内容
h1("一、学习内容")
body("这周的主题是智能体的上下文与记忆。之前做多轮问答只有一个 history 数组，前端截六条、后端原样拼进提示词。"
     "问题很明显：轮次一多塞不下，塞得下也会把早期的关键信息冲淡。看完这部分资料之后，把记忆拆成了三层。")
body("**短期记忆是原话**。它的价值在指代消解——“那它的副作用呢”里的“它”，只有前一轮原话在，"
     "模型和改写模块才认得出指的是哪种治疗。所以这一层不能压缩。")
body("**中期记忆是摘要**。更早的对话按条数触发压缩，用大模型写成一段一百五十字以内的前情摘要，替换原话。"
     "它保住主线（问过什么、确认了什么、还差什么），丢掉细节。这也解释了摘要为什么不能当证据用：它是二手信息。")
body("**长期记忆是主题画像**。每次提问命中哪些病种就累加计数，形成“这个用户长期关注什么”。"
     "它不存事实，只存方向，跨会话保留，给检索和闸门提供先验。")
body("对照自己的系统，最大的体会是：记忆不是“存得越多越好”，是在有限的上下文窗口里，"
     "把最该给模型看的东西排在最前面。短期给原话、中期给摘要、长期给先验，就是这个排序原则的落地。")

# ================================================================ 二、项目内容
h1("二、项目内容")

h2("2.1 三层记忆落进系统")
body("新增 memory.py：一个会话一个 JSON，存在 data/memory/<会话id>.json，浏览器用 cookie 绑定会话。"
     "三条规则——原话进短期，超过八条触发一次摘要；被摘要过的原话丢掉，只留最近一轮；命中病种的计数进长期，保留前六位。"
     "所有读写都吞异常，记忆坏了可以降级，不能影响答题。")
body("配套两个接口：GET /memory 看当前会话的记忆状态，DELETE /memory 清空，“新对话”按钮接的就是它。")
figure("图0_三层记忆.png", 13.2,
       "图 1  三层记忆的分工与上下文拼装：短期给原话、中期给摘要、长期给先验，统一拼成上下文块")

h2("2.2 上下文拼装进提示词")
body("提示词模板新增 {context} 段，按“长期关注 → 前情摘要 → 最近对话”的顺序拼；首轮为空时整段不出现，"
     "不给模型制造无意义噪声。这样做的好处是上下文可解释：出问题时能直接看到这次到底喂了什么，"
     "而不是一个黑盒的 messages 数组。")
figure("图2_多轮记忆.png", 12.4,
       "图 2  多轮问答实测：第一问建立主题，追问继承上下文，回答头部显示已记忆 4 轮")

h2("2.3 大模型接入升级")
body("从“能用”往“敢用”推。提示词重写成固定结构：一句结论、两到四个要点、每条末尾标引用编号，"
     "缩写首次出现给中文全称，总字数两百到三百五；同时明确禁止使用资料以外的知识。")
body("生成之后加了一道引用校验：指向不存在资料的编号剔除，同一处的多个编号排序去重，整段没有引用时追加提示，"
     "“资料未提及”不误报。这一步很便宜，但把“可溯源”从口号变成了可检查的约束。")
body("可靠性补了两处：流式接口新增 final 事件，把校正后的文本单独推一份；云端连续失败后进入六十秒熔断，"
     "冷却期内直接走本地或摘录，不再每次提问都先等一轮超时。")

h2("2.4 领域闸门与边界能力")
body("上周留下的欠账。之前判断“该不该拒答”放在检索之后，库外的问题也要先跑完整检索，"
     "万一某块语义碰巧分数高，就会被硬凑着回答——肝癌的问题拿乳腺癌的段落答，就是这么来的。")
body("现在闸门前移，负向词表按风险分成两级：**疾病实体**（肝癌、糖尿病、红斑狼疮、帕金森等）算强负向，"
     "命中就拒；**器官、指标、症状**（心脏、血脂、咳嗽、失眠）算弱负向，会话已有主题且问题不长时按追问放行。"
     "此外还有伪科学说法（碱性水、饿死癌细胞）和能力越界（开处方、算生存分析）两组。")
body("拒答不再是“资料未提及”一句，而是三段式：为什么拒、本库覆盖哪几本书、可以怎么问；并给出理由码"
     "（OUT_OF_DOMAIN / LOW_CONFIDENCE / NO_EVIDENCE / UNSUPPORTED / PSEUDO / OFF_TOPIC），"
     "前端按码渲染标签，评测也能按码分类——边界能力从“感觉”变成“可测量”。")
figure("图3_拒答解释.png", 12.4,
       "图 3  拒答解释卡：问题涉及肝癌，系统说明不在覆盖范围、列出本库书目、给出可问的示例")

h2("2.5 界面与证据")
body("**状态可见**。顶栏显示当前模型；首页统计与领域徽章由 /stats 实时返回；每条回答头部标出意图、模式、"
     "记忆轮次和耗时；首页新增覆盖矩阵（能问什么 / 不能答什么），与拒答卡同源，不会自相矛盾。")
figure("图1_首页.png", 11.8,
       "图 4  首页：模型状态、语料规模与领域分布由接口实时返回，并给出覆盖矩阵")

body("**引用可查**。悬停 [n] 显示该条引用的原文开头、书名与页码，点击打开 PDF 原页；"
     "浮层会先量下方空间，不够就向上展开，不会被视口裁掉。")
figure("图5_引用悬停预览.png", 12.4,
       "图 5  引用悬停预览：浮层显示原文开头、书名与页码，点击可直接打开原页")
figure("图8_浮层向上展开.png", 12.4,
       "图 6  引用浮层自适应：下方空间不足时改为向上展开")

body("**会话留痕**。左侧会话栏保留最近十二个会话（浏览器本地），按首个问题命名，可切换、可删除，"
     "刷新不丢；切回旧会话后引用仍可点开原页。")
figure("图6_拒答卡与历史侧栏.png", 12.4,
       "图 7  会话侧栏与拒答卡：域外问题以红色边条和理由码区分，左侧保留最近会话")

body("**证据可见**。每条回答附前四页原文缩略图，点开即原页大图；侧栏底部按领域显示语料分布，"
     "一眼看出库的重心（乳腺影像 2156 / 乳腺癌 1413 / 肺癌 962 / 鼻咽癌 273）。")
figure("图7_证据缩略图与语料分布.png", 12.4,
       "图 8  证据缩略图与语料分布：回答附原文页缩略图，侧栏按领域显示块数")

body("**回答分段**。原来一整块文字，现在按“结论 / 要点 / 证据”三段排版：结论独占一行加左侧竖线，"
     "要点保持列表，证据区单独起标题再排页码卡与缩略图。同一段文字，读起来快很多。")
figure("图9_回答卡片化.png", 11.2,
       "图 9  回答卡片化：结论独占一段并加竖线，要点与证据分区，证据下方是原文缩略图")

body("**移动端**。窄屏下会话栏改为抽屉，左上角按钮滑出，带遮罩，点遮罩或选中会话自动关；"
     "顶栏与输入区同步压缩，不再出现按钮被挤成竖排的情况。")
figure("图10_移动端抽屉.png", 6.6,
       "图 10  移动端：会话栏改为抽屉，点击左上角展开，遮罩点击关闭")

h2("2.6 术语索引与输入补全")
body("为了让“库里认识哪些专业词”可用，加了一层术语索引：从 747 页文本按构词规则抽名词，"
     "得到药物 27 个（曲妥珠单抗、帕博利珠单抗、吡咯替尼等）、检查 8 个（钼靶、穿刺活检、免疫组化等）、"
     "病种 106 个、治疗手段 8 个，落在 data/terms.json，带机构名过滤与粘连前缀清洗。")
body("索引现在用于输入框补全：打“曲妥”提示“曲妥珠单抗 / 德曲妥珠单抗”。"
     "它也是后续同义词扩展的底表——把口语说法映射到规范术语，比直接调阈值更稳。")

# ================================================================ 三、问题解决
h1("三、问题解决")

h2("扩词之后追问被误拒")
body("负向词表从二十多个扩到一百多个，首轮域外拦得准，但多轮出了问题：“化疗后心脏不舒服怎么办”“会不会影响血脂”"
     "因为带了心脏、血脂，被当成心血管问题拒掉，而它其实是同一次乳腺癌讨论的延续。六条真实追问错了四条。")
body("改法是把负向词表拆成强弱两级（见 2.4）。改完六条追问全部正常作答，而“甲状腺癌”“肝癌的介入治疗”"
     "这类换病种的问题依然拒答。这条是本轮最值得记的：**扩词表不能只看首轮准确率，必须回归多轮**。")

h2("追问被闸门误杀（首版）")
body("首版闸门只认病种词，“那它的副作用呢”直接拒。改法是让闸门接受长期记忆：短追问且会话有主题时继承主题放行。"
     "这一步顺带说明，长期记忆不只是个性化，它本身就是一个降误伤的机制。")

h2("拒答文案里的书名带页码和扫描编号")
body("覆盖范围直接用了来源文档名，输出成“乳腺影像报告与数据系统图谱 2013版_14184890”。"
     "加了一层展示名清洗：去掉页码后缀与扫描件编号，压缩空白，现在是正常书名。")

h2("引用编号乱序、越界")
body("模型会写 [5][1]，也会写 [9] 这种只有五条资料时并不存在的编号。校验器统一处理：越界剔除、"
     "同组排序去重，输出稳定为 [1][5]。")

h2("拒答内容渲染后被清空")
body("前端收到最终事件时用文本覆盖整块回答，而拒答不走逐字流，最终文本是空的，于是拒答卡闪一下就不见了。"
     "改成拒答时先把内容写进正文变量，覆盖时不再丢。")

h2("记忆无限增长")
body("一开始每轮都追加，对话一长文件越来越大、提示词也越来越长。改成超过八条触发摘要，"
     "摘要后把原话截到最近一轮，长期主题只留前六位。")

# ================================================================ 四、评测结果
h1("四、评测结果")
table(
    ["指标", "本周", "上周"],
    [
        ["资料内命中（12 题）", "12/12", "12/12"],
        ["资料外拒答（8 题）", "**8/8**", "1/4"],
        ["边界分类（邻近病种 / 伪科学 / 能力越界，9 题）", "**9/9**", "—"],
        ["多轮追问误拒（6 条）", "**0/6**", "—"],
        ["引用编号合规（10 条）", "10/10", "—"],
        ["AI 回答耗时", "7–9 秒", "7–8 秒"],
        ["摘录模式耗时", "约 0.15 秒", "约 0.15 秒"],
    ],
    [7.0, 3.4, 3.4],
    keep_together=True,
)
body("拒答从上周的一比四变成八比八，全部由闸门在检索前拦下，不再依赖相似度碰运气。"
     "新加的边界用例（甲状腺癌、胃癌、红斑狼疮、帕金森、碱性水防癌、要求算生存分析）九题全中且理由码正确；"
     "六条真实追问零误拒；资料内十二题保持全中，说明闸门没有误伤库内问题。")

# ================================================================ 五、下周计划
h1("五、下周计划")
body("第一，把长期记忆从“主题计数”做成可检索的事实记忆，关键结论与用户确认过的信息入向量库，跨会话可召回。"
     "第二，语料扩到心血管方向（心脏病、高血压指南），闸门词表与领域徽章跟着扩。"
     "第三，用刚建的术语索引做同义词扩展，把口语说法映射到规范术语，看能否提升召回。"
     "第四，评测扩到三十五题（含多轮与记忆用例），把引用准确率算成正式指标，并补接口文档。")

# ================================================================ 六、本周小结
h1("六、本周小结")
body("这周把系统从“检索工具”往“能记住上下文的助手”推了一步。记忆的价值不在存了多少，"
     "而在于知道什么该留原文、什么可以压缩、什么只需要一个方向。")
body("大模型这层从“接上”变成“敢用”：提示词约束结构、校验器约束引用、熔断兜住故障；"
     "边界这层从“靠阈值碰运气”变成“检索前判定 + 理由码可解释”。")
body("短板还是语料。四份肿瘤指南能覆盖的问题太窄，用户一问到别的病种就只能拒答。"
     "下一步先把心血管这批资料补进去，再谈记忆的事实化和检索优化。")

# ================================================================ 附：提交
h1("附：本周提交")
table(
    ["提交", "内容"],
    [
        ["1f71352", "三层记忆、上下文拼装、领域闸门、大模型接入"],
        ["e64c607", "README 重写，对齐当前能力与评测"],
        ["3cf870a", "会话历史、引用悬停、覆盖矩阵、边界扩容与理由码"],
        ["28a2481", "追问误拒修复、证据缩略图、语料分布、浮层自适应"],
        ["24a21e8", "回答三段式排版、移动端抽屉"],
        ["9859265", "术语索引与输入补全"],
    ],
    [3.0, 11.6],
    font_size=8.8,
    keep_together=True,
)

doc.save(OUT)
print("saved:", OUT)
