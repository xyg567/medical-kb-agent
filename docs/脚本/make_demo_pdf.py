# -*- coding: utf-8 -*-
"""make_demo_pdf.py — 生成一份演示专用的文字型 PDF（不在现有知识库里）。

内容：高血压患者健康教育手册（3 页，纯文字），用于现场演示“上传 PDF → 增量入库 → 立刻可问”。
生成 docx 后由 LibreOffice 转成 PDF。
"""
import os

from docx import Document
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml.ns import qn
from docx.shared import Cm, Pt, RGBColor

ROOT = r"D:\medproject"
OUT_DIR = os.path.join(ROOT, "demo_env", "演示资料")
os.makedirs(OUT_DIR, exist_ok=True)
OUT = os.path.join(OUT_DIR, "高血压患者健康教育手册（演示用）.docx")

NAVY = RGBColor(0x1F, 0x38, 0x64)

doc = Document()
sec = doc.sections[0]
sec.page_width = Cm(21.0)
sec.page_height = Cm(29.7)
sec.left_margin = Cm(2.6)
sec.right_margin = Cm(2.6)
sec.top_margin = Cm(2.4)
sec.bottom_margin = Cm(2.2)

normal = doc.styles["Normal"]
normal.font.name = "Times New Roman"
normal.font.size = Pt(11)
normal._element.rPr.rFonts.set(qn("w:eastAsia"), "宋体")
normal.paragraph_format.line_spacing = 1.45
normal.paragraph_format.space_after = Pt(4)


def title(text):
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.paragraph_format.space_after = Pt(4)
    r = p.add_run(text)
    r.font.size = Pt(18)
    r.font.bold = True
    r.font.name = "黑体"
    r._element.rPr.rFonts.set(qn("w:eastAsia"), "黑体")
    r.font.color.rgb = NAVY


def sub(text):
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.paragraph_format.space_after = Pt(14)
    r = p.add_run(text)
    r.font.size = Pt(9)
    r.font.color.rgb = RGBColor(0x66, 0x66, 0x66)
    r.font.name = "宋体"
    r._element.rPr.rFonts.set(qn("w:eastAsia"), "宋体")


def h(text):
    p = doc.add_paragraph()
    p.paragraph_format.space_before = Pt(10)
    p.paragraph_format.space_after = Pt(4)
    p.paragraph_format.keep_with_next = True
    r = p.add_run(text)
    r.font.size = Pt(12.5)
    r.font.bold = True
    r.font.name = "微软雅黑"
    r._element.rPr.rFonts.set(qn("w:eastAsia"), "微软雅黑")
    r.font.color.rgb = NAVY


def body(text, bullet=False):
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
    if bullet:
        p.paragraph_format.left_indent = Cm(0.75)
        p.paragraph_format.first_line_indent = Cm(-0.4)
        p.add_run("· ")
    else:
        p.paragraph_format.first_line_indent = Cm(0.74)
    r = p.add_run(text)
    r.font.size = Pt(10.5)
    r.font.name = "宋体"
    r._element.rPr.rFonts.set(qn("w:eastAsia"), "宋体")


title("高血压患者健康教育手册")
sub("演示用资料 · 仅用于知识库功能演示，不构成诊疗建议")

h("一、什么是高血压")
body("在未使用降压药物的情况下，非同日三次测量诊室血压，收缩压 ≥140 mmHg 和（或）舒张压 ≥90 mmHg，可诊断为高血压。家庭自测血压的诊断标准为 ≥135/85 mmHg，24 小时动态血压平均值为 ≥130/80 mmHg。")
body("按血压水平分级：1 级高血压为 140—159/90—99 mmHg；2 级为 160—179/100—109 mmHg；3 级为 ≥180/110 mmHg。收缩压 ≥180 mmHg 或舒张压 ≥110 mmHg 属于高血压急症范畴，应立即就医。")
body("大多数患者早期没有明显症状，因此不能凭“有没有感觉”判断血压是否正常，规律测量才是发现高血压的主要方式。")

h("二、生活方式干预")
body("限盐是成本最低、效果最明确的措施。每人每日食盐摄入量应控制在 5 克以内（约一啤酒瓶盖），同时要留意酱油、咸菜、腌制品、加工肉制品中的“隐形盐”。", bullet=True)
body("控制体重：体质指数（BMI）保持在 18.5—23.9 之间；男性腰围控制在 90 厘米以内，女性 85 厘米以内。", bullet=True)
body("规律运动：每周至少 150 分钟中等强度有氧运动，如快走、慢跑、骑车、游泳；每周再加 2 次抗阻训练。运动应循序渐进，血压未控制稳定时避免剧烈运动。", bullet=True)
body("戒烟、限制饮酒；保证充足睡眠，避免长期熬夜；保持情绪稳定，减少紧张和焦虑。", bullet=True)

h("三、常用降压药物")
body("临床常用的降压药物有五大类，具体用哪一种、用多大剂量，需要医生根据年龄、合并疾病和血压水平决定。")
body("钙通道阻滞剂（CCB，如氨氯地平、硝苯地平）：适用于老年人和单纯收缩期高血压，常见不良反应为踝部水肿、面部潮红、牙龈增生。", bullet=True)
body("血管紧张素转换酶抑制剂（ACEI，如依那普利、培哚普利）：合并糖尿病肾病、心力衰竭者优先，常见不良反应为干咳和血钾升高，妊娠期禁用。", bullet=True)
body("血管紧张素受体拮抗剂（ARB，如缬沙坦、氯沙坦）：作用与 ACEI 类似，干咳不耐受时可替换使用。", bullet=True)
body("利尿剂（如氢氯噻嗪、吲达帕胺）：适用于老年人和盐敏感型高血压，使用时需监测电解质和尿酸。", bullet=True)
body("β 受体阻滞剂（如美托洛尔、比索洛尔）：合并冠心病、心率偏快者常用，哮喘患者慎用。", bullet=True)
body("需要强调的是：不要自行停药、换药或加减剂量；血压控制不理想时，应由医生评估是否需要联合用药。")

h("四、家庭血压监测")
body("建议每天早晚各测量一次，早晨在起床后 1 小时内、排尿后、服药前测量，晚上在睡前测量。每次连续测 2—3 遍，间隔 1 分钟，取平均值记录。")
body("测量前静坐 5 分钟，袖带与心脏保持同一水平，测量时不要说话。记录内容包括日期、时间、收缩压、舒张压和心率，复诊时带给医生看。")

h("五、随访与就医提示")
body("血压未达标者，建议每 2—4 周复诊一次，由医生调整方案；血压达标且稳定者，每 3 个月复诊一次，并每年检查一次血脂、血糖、肾功能和尿常规。")
body("出现剧烈头痛、视物模糊、胸痛、呼吸困难、肢体无力或言语不清等情况，应立即就医，不要自行加药。")

h("六、常见误区")
body("没有症状就不用吃药——错误。高血压的危害来自长期血压升高对心、脑、肾的损害，与是否有症状无关。", bullet=True)
body("血压正常就可以停药——错误。血压正常往往是药物在起作用，擅自停药会导致血压反弹。", bullet=True)
body("保健品可以替代降压药——错误。目前没有保健品被证实可以替代降压药物。", bullet=True)

doc.save(OUT)
print("saved:", OUT)
