# -*- coding: utf-8 -*-
"""build_week6_doc.py — 生成《第六周周报》（对齐智能体项目组周报的结构与风格）。"""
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
    p.paragraph_format.space_after = Pt(14)
    _font(p.add_run(text), 10, False, GREY)


def h1(text):
    p = doc.add_paragraph()
    p.paragraph_format.space_before = Pt(14)
    p.paragraph_format.space_after = Pt(5)
    p.paragraph_format.keep_with_next = True
    _font(p.add_run(text), 14, True, ascii_font="黑体", ea="黑体")


def h2(text):
    p = doc.add_paragraph()
    p.paragraph_format.space_before = Pt(9)
    p.paragraph_format.space_after = Pt(3)
    p.paragraph_format.keep_with_next = True
    _font(p.add_run(text), 11.5, True, ascii_font="黑体", ea="黑体")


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
        _font(p.add_run(htxt), font_size, True, ascii_font="黑体", ea="黑体")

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

# ================================================================ 一、学习内容
h1("一、学习内容")
body("这周的主题是智能体的上下文与记忆。之前做多轮问答只有一个 history 数组，前端截六条、后端原样拼进提示词，"
     "问题很明显：轮次一多就塞不下，塞得下也会把早期的关键信息冲淡。看过这部分资料之后，把记忆拆成了三层。")
body("短期记忆是最近几轮的原话。它的价值在于指代消解——“那它的副作用呢”里的“它”，只有前一轮原话在，"
     "模型和改写模块才认得出指的是哪种治疗。所以短期这一层不能压缩，必须是原文。")
body("中期记忆是摘要。更早的对话按一定条数触发一次压缩，用大模型写成一段一百五十字以内的前情摘要，"
     "替换掉原来的原话。它保住的是主线（用户问过什么、确认了什么、还差什么），丢掉的是细节。"
     "这也解释了为什么摘要不能当证据用：它是二手信息，和原文块的可信度不是一个量级。")
body("长期记忆是主题画像。每次提问从病种词表里命中哪几个病种，就累加到该会话的计数里，"
     "形成“这个用户长期关注什么”。它不存事实，只存方向，跨会话保留，用来给检索和闸门提供先验。")
body("看完资料再对照自己的系统，一个变化很关键：记忆不是“存得越多越好”，是“在有限的上下文窗口里，"
     "把最该给模型看的东西排在最前面”。短期给原话、中期给摘要、长期给先验，就是这个排序原则的落地。")

# ================================================================ 二、项目内容
h1("二、项目内容")

h2("2.1 三层记忆落进系统")
body("新增 memory.py，一个会话一个 JSON 文件，存在 data/memory/<会话id>.json，浏览器用 cookie 绑定会话。"
     "三条规则：原话进短期，超过八条触发一次摘要；被摘要过的原话丢掉，只留最近一轮；命中病种的计数进长期，保留前六位。"
     "所有读写都吞异常，记忆坏了可以降级，不能影响答题。")
body("顺带补了两个接口：GET /memory 看当前会话的记忆状态，DELETE /memory 清空，“新对话”按钮接的就是它。")
figure("图0_三层记忆.png", 13.2,
       "图 1  三层记忆的分工与上下文拼装：短期给原话、中期给摘要、长期给先验，统一拼成上下文块进提示词")
h2("2.2 上下文拼装进提示词")
body("提示词模板新增 {context} 段，按“长期关注 + 前情摘要 + 最近对话”的顺序拼，首轮为空时整段不出现，"
     "不会给模型制造无意义的噪声。这样做的目的是让上下文可解释：出问题时能直接看到这次到底喂了什么进去，"
     "而不是一个黑盒的 messages 数组。")
figure("图2_多轮记忆.png", 12.4,
       "图 2  多轮问答实测：第一问建立主题，追问“那它的副作用呢”继承上下文，回答头部显示已记忆 4 轮")

h2("2.3 大模型接入升级")
body("这周系统真正把大模型用起来了，而且是从“能用”往“敢用”推。提示词重写成固定结构：一句结论、两到四个要点、"
     "每条要点末尾标引用编号，缩写首次出现要给中文全称，总字数控制在两百到三百五十字。"
     "同时明确禁止使用资料以外的知识。")
body("生成之后加了一道引用校验：指向不存在资料的编号直接剔除，同一处的多个编号排序去重，整段一个引用都没有时"
     "追加一句提示。“资料未提及”这类回答不误报。这一步很便宜，但把“可溯源”从口号变成了可检查的约束。")
body("可靠性上补了两处。流式接口新增 final 事件，把校正后的文本单独推一份，前端不用自己拼；"
     "云端连续失败后进入六十秒熔断，冷却期内直接走本地或摘录，不再每次提问都先等一轮超时。")

h2("2.4 领域闸门前移到检索之前")
body("上周留下的欠账。之前判断“该不该拒答”放在检索之后，看相似度和词面重合，库外的问题也要先完整跑一遍检索，"
     "万一某块语义碰巧分数高，就会被硬凑着回答——肝癌的问题拿乳腺癌的段落答，就是这么来的。")
body("现在把闸门前移：先过正向词表（本库覆盖的癌种和影像术语），命中就放行；再过负向词表。"
     "负向词表这周做了分组扩充，从二十来个词扩到一百多个，分成四类：邻近病种（甲状腺癌、胃癌、淋巴瘤等）、"
     "常见非肿瘤疾病（心血管、内分泌、神经、骨科等）、伪科学说法（碱性水、排毒、饿死癌细胞）、"
     "以及能力越界（要求开处方、调剂量、算生存分析）。")
body("拒答不再是一句“资料未提及”，而是三段式说明：为什么拒、本库覆盖哪几本书、可以把问题限定成什么样；"
     "同时给出理由码（OUT_OF_DOMAIN / LOW_CONFIDENCE / NO_EVIDENCE / UNSUPPORTED / PSEUDO），"
     "前端按码渲染不同标签，评测也能按码分类统计——边界能力从“感觉”变成“可测量”。")
figure("图3_拒答解释.png", 12.4,
       "图 3  拒答解释卡：问题涉及肝癌，系统说明不在覆盖范围、列出本库书目、给出可问的示例")

h2("2.5 前端专业化")
body("把系统的状态亮出来，而不是让用户猜。顶栏显示当前模型；首页统计和领域徽章改成接口动态返回；"
     "每条回答头部标出意图、模式、记忆轮次和耗时；来源卡片从“第几页”改成“页码 + 书名”，点开仍是原页；"
     "生成过程有光标，结束后可以一键复制。")
figure("图1_首页.png", 12.0,
       "图 4  首页：模型状态、语料规模与领域分布由接口实时返回，不再写死在模板里")

h2("2.6 会话历史与证据交互")
body("加了左侧会话历史栏：最近十二个会话存在浏览器本地，按首个问题命名，可切换、可删除，"
     "刷新页面不丢；切回旧会话时引用仍然可以点开原页。")
body("引用这块做了两级交互。鼠标悬停在 [n] 上，浮层直接显示对应原文的开头、书名和页码；"
     "点击则弹出该页 PDF 的截图。这样判断“这句话有没有依据”不用来回滚动，一秒钟就能核完。")
body("首页还补了一张覆盖矩阵：左边写能问什么（指南原文、分期分级、治疗方案、检查随访），"
     "右边写不能答什么（未收录病种、个体化用药、预后预测、统计推断）。这张表由 /coverage 接口返回，"
     "和拒答卡用的是同一份数据，不会出现“首页说能答、实际却拒”的矛盾。")
figure("图5_引用悬停预览.png", 12.4,
       "图 5  引用悬停预览：浮层显示该条引用的原文开头、书名与页码，点击可直接打开原页")
figure("图6_拒答卡与历史侧栏.png", 12.4,
       "图 6  拒答卡与历史侧栏：域外问题以红色边条和理由码区分，左侧保留最近会话")

h2("2.7 证据可视化")
body("光有页码还不够直观，所以给每条回答补了一排原文页缩略图：取前四条来源，直接渲染对应 PDF 页的小图，"
     "点开就是原页大图。这样“证据”是看得见的图，而不是一行文字编号。")
body("左侧栏底部加了语料分布条形图，按领域显示块数（乳腺影像 2156、乳腺癌 1413、肺癌 962、鼻咽癌 273），"
     "数据来自 /stats，和首页徽章同源。用户一眼能看出这个库的“重心”在哪，也能理解为什么问心血管会被拒。")
body("另外修了引用的一个可用性问题：浮层原来固定向下展开，引用贴近视口底部时会被裁掉；"
     "现在会先量下方空间，不够就改为向上展开。")
figure("图7_证据缩略图与语料分布.png", 12.4,
       "图 7  证据缩略图与语料分布：每条回答附前四页原文缩略图，左侧按领域显示块数占比")
figure("图8_浮层向上展开.png", 12.4,
       "图 8  引用浮层自适应：下方空间不足时改为向上展开，不会被视口裁掉")

h2("2.8 回答结构与移动端")
body("回答原来是一整块文字，结论和要点糊在一起。现在按“结论、要点、证据”三段排版：结论单独一行、左侧加竖线，"
     "要点保持列表，证据区单独起一行标题再排页码卡和缩略图。同一段文字，读起来快很多。")
body("移动端补了抽屉式会话栏：窄屏下侧栏默认收起，点左上角按钮滑出，带遮罩，点遮罩或选中会话自动关。"
     "顺带压窄了顶栏和输入区，手机上不再出现按钮被挤成竖排的情况。")
figure("图9_回答卡片化.png", 11.2,
       "图 9  回答卡片化：结论独占一段并加竖线，要点与证据分区，证据下方是原文缩略图")
figure("图10_移动端抽屉.png", 6.6,
       "图 10  移动端：会话栏改为抽屉，点击左上角展开，遮罩点击关闭")

h2("2.9 术语索引与输入补全")
body("为了让“库里认识哪些专业词”变成可用的东西，加了一层术语索引：从 747 页文本里按构词规则抽名词，"
     "得到药物 27 个（曲妥珠单抗、帕博利珠单抗、吡咯替尼等）、检查 8 个（钼靶、穿刺活检、免疫组化等）、"
     "病种 106 个、治疗手段 8 个，落在 data/terms.json。")
body("这份索引现在用于输入框的补全：打“曲妥”会提示“曲妥珠单抗”“德曲妥珠单抗”。"
     "它也是后续同义词扩展和术语高亮的底表——检索时把口语说法映射到规范术语，比直接改阈值更稳。")

# ================================================================ 三、问题解决
h1("三、问题解决")

h2("扩词之后追问被误拒")
body("负向词表从二十多个扩到一百多个，首轮域外问题拦得很准，但多轮场景出了问题："
     "“化疗后心脏不舒服怎么办”“会不会影响血脂”这类追问，因为句子里带了心脏、血脂，被当成心血管问题拒掉了，"
     "而它其实是同一次乳腺癌讨论的延续。六条真实追问里错了四条。")
body("改法是把负向词表拆成两级：疾病实体（肝癌、糖尿病、红斑狼疮等）算强负向，命中就拒，"
     "即使会话里有主题也不放行；器官、指标、症状（心脏、血脂、咳嗽、失眠）算弱负向，"
     "会话已有主题且问题不长时按追问处理，直接放行。改完六条追问全部正常作答，"
     "而“甲状腺癌”“肝癌的介入治疗”这类换病种的问题依然是拒答。")

h2("追问被闸门误杀（首版）")
body("闸门按病种词判断，第一版上线后“那它的副作用呢”这种追问直接被拒——句子里没有任何病种词。"
     "改法是让闸门接受长期记忆：短句追问且会话已有主题时，继承主题放行。这一步顺带说明了长期记忆不只是个性化，"
     "它本身就是一个降误伤的机制。")

h2("拒答文案里的书名带页码和扫描编号")
body("覆盖范围直接用了来源文档名，输出成“乳腺影像报告与数据系统图谱 2013版_14184890”这种。"
     "加了一层展示名清洗：去掉页码后缀和扫描件编号，压缩空白，现在读起来是正常的书名。")

h2("引用编号乱序、越界")
body("模型会写 [5][1]，也会写 [9] 这种只有五条资料时不存在但编号看起来很像样的引用。"
     "校验器统一处理：越界剔除、同组排序去重，输出稳定为 [1][5]。")

h2("拒答内容渲染后被清空")
body("前端在收到最终事件时用文本覆盖了整块回答，而拒答走的不是逐字流，最终文本是空的，于是拒答卡闪一下就不见了。"
     "改成拒答时先把内容写进正文变量，覆盖时不再丢。")

h2("记忆无限增长")
body("一开始每轮都往 JSON 里追加，对话一长文件越来越大、提示词也越来越长。改成超过八条触发摘要，"
     "摘要后再把原话截到最近一轮，长期主题只保留前六位。")

# ================================================================ 四、评测结果
h1("四、评测结果")
table(
    ["指标", "本周", "上周"],
    [
        ["资料内命中（12 题）", "12/12", "12/12"],
        ["资料外拒答（8 题）", "**8/8**", "1/4"],
        ["边界分类（邻近病种 / 伪科学 / 能力越界 9 题）", "**9/9**", "—"],
        ["多轮追问误拒（6 条）", "**0/6**", "—"],
        ["引用编号合规（10 条）", "10/10", "—"],
        ["AI 回答耗时", "7–9 秒", "7–8 秒"],
        ["摘录模式耗时", "约 0.15 秒", "约 0.15 秒"],
    ],
    [6.6, 3.6, 3.6],
    keep_together=True,
)
body("拒答从上周的一比四变成八比八，全部由闸门在检索前拦下，不再依赖相似度碰运气。"
     "新加的一组边界用例（甲状腺癌、胃癌、红斑狼疮、帕金森、碱性水防癌、要求算生存分析等）九题全中，"
     "而且理由码分类正确。资料内十二题保持全中，说明闸门没有误伤库内问题。")

# ================================================================ 五、下周计划
h1("五、下周计划")
body("第一，把长期记忆从“主题计数”做成可检索的事实记忆，关键结论和用户确认过的信息入向量库，跨会话可召回。"
     "第二，语料扩到心血管方向，先把心脏病、高血压的指南入库，让领域闸门的正负词表跟着扩。"
     "第三，评测扩到三十五题，补上多轮追问和记忆相关的用例，把引用准确率算成正式指标。"
     "第四，把接口文档补齐，交代参数、返回结构、出处字段和错误码，方便别的模块联调。")

# ================================================================ 六、本周小结
h1("六、本周小结")
body("这周把系统从“检索工具”往“能记住上下文的助手”推了一步。记忆的价值不在于存了多少，"
     "而在于知道什么该留原文、什么可以压缩、什么只需要一个方向。大模型这层也从接上变成了敢用："
     "提示词约束结构、校验器约束引用、熔断兜住故障，出错的时候至少知道错在哪一环。")
body("短板还是语料。四份肿瘤指南能覆盖的问题太窄，用户一问到别的病种就只能拒答。"
     "下一步先把心血管这批资料补进去，再谈记忆的事实验证和检索优化。")

doc.save(OUT)
print("saved:", OUT)
