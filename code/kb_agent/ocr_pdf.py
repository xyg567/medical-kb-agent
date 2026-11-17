# -*- coding: utf-8 -*-
r"""ocr_pdf.py — 扫描型 PDF → OCR → 按页纯文本(第三周解析管线 v2)

针对没有文字层的 PDF:每页渲染成图片 → RapidOCR 识别 → 存 corpus\text\<名>_pNNN.txt
带断点续跑:已存在的页自动跳过,中断后重跑即可接着来。

用法:
    python ocr_pdf.py 乳腺影像报告与数据系统图谱  2013版_14184890.pdf
    python ocr_pdf.py 鼻咽癌诊疗指南.pdf
"""
import os
import sys
import time
import glob
import numpy as np
import pymupdf
from rapidocr_onnxruntime import RapidOCR

ROOT = os.path.dirname(os.path.abspath(__file__))
PDF_DIR = os.path.join(ROOT, '..', '..', 'corpus', 'pdf')
OUT_DIR = os.path.join(ROOT, '..', '..', 'corpus', 'text')
ZOOM = 2.0        # 渲染倍率:144dpi,扫描件识别常用值
MIN_CHARS = 30    # 识别字符太少视为无效页(封面/整页图)

ocr = RapidOCR()


def page_image(doc, page_no):
    """渲染某页为 BGR 数组(RapidOCR 输入格式)。"""
    pix = doc[page_no].get_pixmap(matrix=pymupdf.Matrix(ZOOM, ZOOM))
    img = np.frombuffer(pix.samples, dtype=np.uint8).reshape(pix.height, pix.width, pix.n)
    if pix.n == 4:
        img = img[:, :, :3]          # 去掉 alpha 通道
    return img[:, :, ::-1].copy()    # RGB → BGR


def ocr_page(doc, page_no):
    """识别一页,返回按阅读顺序拼接的文本。"""
    img = page_image(doc, page_no)
    result, _ = ocr(img)
    if not result:
        return ""
    # result: [[box, text, score], ...] 按检测顺序;按纵坐标分组成行再拼接
    lines = sorted(result, key=lambda r: (min(p[1] for p in r[0]), min(p[0] for p in r[0])))
    return "\n".join(r[1] for r in lines)


def out_path(stem, page_no):
    return os.path.join(OUT_DIR, f"{stem}_p{page_no + 1:03d}.txt")


def ocr_pdf(pdf_name):
    path = os.path.join(PDF_DIR, pdf_name if pdf_name.endswith('.pdf') else pdf_name + '.pdf')
    doc = pymupdf.open(path)
    stem = os.path.splitext(os.path.basename(path))[0]
    todo = [i for i in range(doc.page_count) if not os.path.exists(out_path(stem, i))]
    print(f"[START] {stem}: 共 {doc.page_count} 页,待 OCR {len(todo)} 页", flush=True)
    t0 = time.time()
    done = 0
    for i in todo:
        text = ocr_page(doc, i)
        if len(text.replace(" ", "")) >= MIN_CHARS:
            with open(out_path(stem, i), 'w', encoding='utf-8') as fh:
                fh.write(text)
        done += 1
        if done % 5 == 0 or done == len(todo):
            speed = done / (time.time() - t0)
            eta = (len(todo) - done) / max(speed, 0.01)
            print(f"  进度 {done}/{len(todo)}  速度 {speed:.2f}页/秒  预计剩余 {eta/60:.1f} 分钟", flush=True)
    doc.close()
    print(f"[DONE] {stem} 完成,耗时 {(time.time() - t0)/60:.1f} 分钟", flush=True)


def main():
    args = sys.argv[1:]
    targets = args if args else [
        "鼻咽癌诊疗指南.pdf",
        "乳腺影像报告与数据系统图谱  2013版_14184890.pdf",
    ]
    for t in targets:
        ocr_pdf(t)


if __name__ == "__main__":
    main()
