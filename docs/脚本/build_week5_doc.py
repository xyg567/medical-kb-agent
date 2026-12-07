# -*- coding: utf-8 -*-
"""build_week5_doc.py — 生成《第五周周报》（文章体，含 3 张配图与测试表）。"""
import os

from docx import Document
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml.ns import qn
from docx.shared import Cm, Pt, RGBColor

ROOT = r"D:\medproject"
FIG = os.path.join(ROOT, "docs", "周报配图", "第五周")
OUT = os.path.join(ROOT, "docs", "第五周周报.docx")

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
normal.paragraph_format.line_spacing = 1.3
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


def section(text):
    p = doc.add_paragraph()
    p.paragraph_format.space_before = Pt(10)
    p.paragraph_format.space_after = Pt(6)
    r = p.add_run(text)
    r.font.size = Pt(12)
    r.font.bold = True
    r.font.name = "黑体"
    r._element.rPr.rFonts.set(qn("w:eastAsia"), "黑体")


def body(text):
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
    p.paragraph_format.first_line_indent = Cm(0.78)
    p.paragraph_format.line_spacing = 1.3
    p.paragraph_format.space_after = Pt(6)
    r = p.add_run(text)
    r.font.size = Pt(11)
    r.font.name = "Times New Roman"
    r._element.rPr.rFonts.set(qn("w:eastAsia"), "宋体")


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


title("第五周周报")
body("2026 年 12 月 6 日")

section("一、学习内容")
body("这周把上周顺延的课程收了尾，主要是 ReAct 模式和 middleware 两集，另外把流式演示自己跑通了一遍。看下来对 ReAct 的理解和一开始不太一样。它不是我原来以为的那种新架构，更像是把第一周就学过的规划、工具、反思这三件事压缩成一个循环。模型先想这一步缺什么信息，再决定调哪个工具、给什么参数，然后看工具结果里有什么、够不够，不够就再来一轮，够了才组织答案。以前我的系统是分类、检索、生成一条道走到黑，检索完不管够不够都直接生成，对照 ReAct 的观察环节才发现中间缺了一步核对。")
body("middleware 的收获偏工程。它是在模型调用前后插的钩子，课程里用它做重试、日志和输入改写。这和我早前在网页服务里手写的大模型流式重试其实是同一件事，区别在于手写版散在各个调用处，middleware 版集中在一条链上，失败重试、耗时统计这些横切逻辑不用每个函数抄一遍。")

section("二、项目内容：完善智能体")
body("这周项目侧的主线是把上周学的过程可见和该拒能拒真正落进系统，围绕领域闸门和事件流两件事展开。")
body("第一件事是检索前加了领域闸门。以前的拒答靠检索之后再判断，看相似度有没有过阈值，再看问题和检索块有没有共同词。库外的问题也要先完整跑一遍检索，万一某块语义碰巧分数高，就会被硬凑着回答。现在把闸门前移到检索之前，用病种和术语表对问题主题做匹配，命中才进混合检索，感冒、高血压这类库外主题在零点四秒内直接走拒答分支，不再进向量库。")
body("第二件事是把拒答升级成拒答解释。以前拒答只有资料未提及一句，用户的感受就是这系统没用。现在拒答会输出三段，先说为什么拒，是问题主题和库的覆盖范围不重合，词面零重合而且向量低于阈值；再说本库覆盖什么，列出四份指南；最后给两三个示例问题，告诉用户可以问什么。同样的拒答，从死胡同变成地图，这也正是可核验定位里拒答可解释的那一项。")
body("第三件事是检索过程可见。把上周学的流式事件模型落到网页服务里，接口返回的事件按类型拆开，有状态提示、证据块、回答逐字增量、引用列表四类。检索完成先把证据块推给前端再流答案，用户能看见系统此刻在干什么。摘录模式也统一走这条事件流，不因为它不经大模型就另开一条通道。")
body("第四件事是把多轮对话的追问改写接进闸门。改写出来的完整问题会先过一遍闸门再检索，避免改写环节把库外词带进来，或者把乳腺癌这样的库内主语丢掉之后被误判成库外。")

figure("图1_领域闸门与拒答解释.png", 13.6,
       "图 1  领域闸门放在检索之前：库内主题走混合检索，库外主题直接返回拒答解释卡")

figure("图2_检索过程可见事件流.png", 13.6,
       "图 2  网页服务的事件分类：状态、证据、逐字、引用四类，前端按类型渲染")

section("三、问题解决")
body("闸门第一版误伤了库内问题。一开始术语表做得太严，内分泌治疗这种库内的高频词没进表，被当成库外拒掉了。后来改成主题词表和文档名匹配双通道，问题里出现任一即放行，误伤就消除了。")
body("事件流刚接上时页面渲染乱了。状态提示和回答文字混在同一个通道里，前端把正在检索这几个字当成正文渲染了出来。改成事件带类型前缀，前端按类型分流，状态画加载提示，证据画原文卡片，回答文字才逐字上屏。")
body("摘录模式的状态行会闪一下。摘录大约零点一五秒出结果，正在检索刚画出来就消失了，看起来像闪屏。加了一条规则，总耗时小于三百毫秒的状态事件不渲染。快本身是好事，不用假装在忙。")

section("四、测试结果")
body("复跑评测脚本，资料内十二题、资料外旧基线三题的结果和第三周持平，说明闸门前移没有伤到库内命中。另外加了六道常见病域外题，感冒、高血压、糖尿病、阑尾炎、偏头痛、骨折，全部正确拒答，而且都给出了覆盖范围提示。")
figure("图3_评测基线.png", 12.0,
       "图 3  第五周复测基线：资料内命中与拒答保持满分，检索命中率维持九成二")

rows = [
    ("测试项", "结果", "说明"),
    ("资料内问答，12 题", "通过", "全部命中并给出文件和页码引用"),
    ("资料外拒答，旧 3 题", "通过", "与第三周基线持平"),
    ("资料外拒答，新 6 道常见病", "通过", "全部拒答，且输出覆盖范围和示例问题"),
    ("检索 source-hit@5", "通过", "纯向量与混合检索均为 92%"),
    ("摘录模式耗时", "通过", "约 0.15 秒，闸门未增加耗时"),
    ("AI 模式耗时", "通过", "约 3 秒，流式正常"),
    ("多轮追问改写", "通过", "改写后的问题正确通过闸门再检索"),
    ("检索过程提示", "通过", "状态、证据、逐字按顺序渲染，无闪烁"),
]
table = doc.add_table(rows=len(rows), cols=3)
table.style = "Table Grid"
for i, r in enumerate(rows):
    for j, cell in enumerate(r):
        c = table.cell(i, j)
        c.text = ""
        p = c.paragraphs[0]
        run = p.add_run(cell)
        run.font.size = Pt(10)
        run.font.name = "Times New Roman"
        run._element.rPr.rFonts.set(qn("w:eastAsia"), "宋体")
        if i == 0:
            run.font.bold = True

section("五、下周计划")
body("第一是还语料的账，肝癌方向十到二十份指南、共识和说明书，入库五百块以上，这是从第四周一直顺延的欠账，放下周第一优先。第二是把评测扩到三十到五十题，含十道域外和五道多轮追问，把拒答正确率和引用准确率算成正式指标。第三是切块三百、五百、八百三组对比，加上重排模型实验，出对比表。第四是把引用升级到文件名加段落位置，为下周评测报告的逐条核验表做准备。")

section("六、本周小结与后续方向")
body("这周项目从问答系统往智能体实实在在挪了一步。闸门让它知道自己的边界在哪，拒答解释让它能把边界讲给用户听，事件流让它把过程亮出来。学习上，ReAct 和 middleware 补齐了为什么该这么做的理论侧。短板也清楚，语料还停在四份肿瘤指南，下周先还这笔账。")
body("学长这次提的要求，核心是让系统真正把大模型用起来，而不是停留在数据调用。现在默认的摘录模式，本质上是把检索到的原文块原样摆出来，用户看到的是一堆证据，不是一段回答。证据摆出来是好事，可核对、不编造，这个底线不能丢，但作为面向人的产品，缺了组织语言这一层，体验上确实像在查数据库。我理解的后续优化主要有三块。第一是继续加强知识库本身，语料是地基，库越厚，模型能组织的内容才越多，肝癌主线要继续，常见病方向也可以按需补进来。第二是大模型的语言生成，按问题类型区分回答的组织方式，问症状的先讲典型表现再提示何时就医，问治疗的先给结论再列要点，每句话保留编号引用，随时能点开原文核对，结尾统一加就医提示。大模型负责把话说通顺，原文和页码负责兜底，两边各司其职。第三是前端和展示，后续想做一个疾病概览卡片，命中某个病种后，回答上方先出现一张卡，把定义、常见症状、主要治疗、随访建议摆出来，每项后面带页码，点开就是指南原文那一页。这三件事的先后关系很清楚，先把库做厚，再把话说好，最后才是界面，顺序反过来就是界面好看但一问三不知。")

doc.save(OUT)
print("saved:", OUT)
