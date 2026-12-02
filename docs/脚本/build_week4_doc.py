# -*- coding: utf-8 -*-
"""build_week4_doc.py — 生成《第四周周报》（学习周，含 1 张示意图）。"""
import os

from docx import Document
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml.ns import qn
from docx.shared import Cm, Pt, RGBColor

ROOT = r"D:\medproject"
FIG = os.path.join(ROOT, "docs", "周报配图", "第四周")
OUT = os.path.join(ROOT, "docs", "第四周周报.docx")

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


def body(text):
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
    p.paragraph_format.first_line_indent = Cm(0.78)
    p.paragraph_format.line_spacing = 1.3
    p.paragraph_format.space_after = Pt(6)
    for i, seg in enumerate(text.split("**")):
        if not seg:
            continue
        r = p.add_run(seg)
        r.font.size = Pt(11)
        r.font.bold = i % 2 == 1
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


title("第四周周报")
body("这周项目侧没有推进，时间主要花在课程学习上：主要看了 Agent 智能体这一段，重点是第 57 集《Agent 的流式输出》（黑马程序员《大模型 RAG 与 Agent 智能体项目实战教程》）。所以这周的汇报以学习内容为主，项目进展在第二部分如实说明。")

body("**学习方面**，这周弄明白了 Agent 的流式输出到底在“流”什么，分四层。第一，为什么 Agent 比普通对话更依赖流式。普通对话就一次模型调用，等三五秒还能接受；Agent 一次任务要“模型思考 → 调工具 → 拿结果 → 再让模型组织答案”，中间可能十几秒甚至更久，如果等全部跑完再一次性返回，用户看到的就是一个卡住的界面。流式的意义不只是“字一个个蹦出来”，更是把“它现在在干什么”暴露给用户。第二，invoke 和 stream 的区别。invoke 是把整条链跑完、返回最终的完整结果；stream 是每完成一步就吐出一块，调用方边收边处理（课程里是 agent.stream(input={\"messages\": [...]})）。前者写起来简单，后者才撑得起交互。第三，两种流式模式（图 1）。stream_mode=\"values\" 每一块给的是“到目前为止的完整状态快照”，messages 里是全部历史消息，直接打印会把前面的内容重复很多遍，适合开发时看全过程；stream_mode=\"messages\" 给的是 token 级增量，适合直接喂给前端逐字渲染。课程里用一个“已打印长度”的游标，每次只取 chunk 里多出来的部分——这个技巧是两种模式之间的桥，也是这次最有收获的一点。第四，工具调用本身也在流里。Agent 调工具时，流里先出现带 tool_calls 的消息块，然后是工具结果，再是最终回答。所以前端要能区分两类事件：正在调用工具、正在生成回答，不能把两者混成一个 loading。这一点正好对上我自己的系统：kb_web 现在的 SSE 只流“模型生成”这一种 token，摘录模式甚至不经过模型；如果以后要做多步 Agent（先检索、再核对、再总结），就必须补上“工具事件”这一类消息。")

body("顺带把这一点和单模型调用区分开了：之前用的 stream 只覆盖一次模型调用，回答生成完流就结束了；Agent 的流要覆盖多次调用和中间每一次工具执行，调用方拿到的是一个“事件序列”，而不是一段文字。这也解释了为什么 Agent 的流式不能只照搬聊天框那套逐字渲染，得先把事件分类再决定画什么。")

figure("图1_Agent流式事件.png", 13.0,
       "图 1  Agent 一次任务的流式事件：invoke 一次给全量，values 给状态快照，messages 给 token 增量")

body("**进展方面**，如实说，这周项目没有新增代码，git 上没有新提交，W4 原定的三件事——拒答闸门、肝癌语料扩充、切块与 rerank 对比——都没有动，顺延到下周。上周复测出来的拒答问题（4 道资料外题只拒住 1 道）也还挂着。这周唯一的“进展”是把课程内容和自己的实现对上了号：知道下一步不是加功能，而是先把“过程可见”和“该拒能拒”这两件基础的事做扎实。")

body("**问题方面**，学习上卡了两处。一是 values 和 messages 两种模式一开始混着用，打印出来要么重复一大坨、要么只剩半句，后来才想明白 values 是快照、messages 是增量，必须用游标取新增。二是工具调用阶段的 chunk 结构和纯文本 chunk 不一样，直接取 content 会是空字符串，得看 tool_calls、tool_call_chunks 字段，这部分回看了两遍才理清。项目上的问题还是老问题：拒答阈值不可移植、OCR 噪声、页码口径，一个都没解决；而且停了一周，手感会生，下周得先跑一遍评测把基线找回来再改。")

body("**下周计划**，第一，课程收尾：ReAct 和 middleware 两集看完，把流式 demo 自己跑一遍，改成“工具调用提示 + 逐字回答”两段输出。第二，恢复项目，先修拒答：加领域闸门（病种与术语表 + 开放意图单独阈值），用 30–50 题重新标定，目标跨病种拒答 ≥90%。第三，补语料：肝癌方向 10–20 份指南、共识、说明书，入库 500+ 块，把 W4 欠的账补上。第四，把学到的流式事件模型落到 kb_web：检索阶段先推一条“正在检索…”，再流答案。")

body("这周没怎么干活，但把“Agent 怎么把过程讲清楚”看明白了；下周把学到的东西落回项目，先把拒答和语料这两个欠账补上。")

doc.save(OUT)
print("saved:", OUT)
