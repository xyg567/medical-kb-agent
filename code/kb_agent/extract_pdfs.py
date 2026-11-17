# -*- coding: utf-8 -*-
r"""extract_pdfs.py — 文字型 PDF → 按页纯文本(第三周解析管线 v1)

输出规则:
    corpus\text\<PDF名>_p001.txt     每页一个 txt,文件名自带页码 = 溯源到页
    跳过字符数 < MIN_CHARS 的页(封面/目录/空白页,没有检索价值)
用法:
    python extract_pdfs.py                 # 处理 corpus\pdf 下全部"文字型"PDF
    python extract_pdfs.py 文件名.pdf      # 只处理指定一份
"""
import os
import sys
import pymupdf

PDF_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', 'corpus', 'pdf')
OUT_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', 'corpus', 'text')
MIN_CHARS = 30          # 少于这个数的页视为无效页(封面/插图页)
SCAN_CHARS = 200        # 前 5 页平均字符低于它 → 判定扫描型,提示走 OCR


def is_scanned(doc):
    head = min(5, doc.page_count)
    chars = sum(len(doc[i].get_text().strip()) for i in range(head))
    return chars / head < SCAN_CHARS


def extract_one(path):
    doc = pymupdf.open(path)
    if is_scanned(doc):
        print(f"[SKIP] {os.path.basename(path)} 是扫描型 PDF,交给 OCR 管线(ocr_pdf.py)")
        return 0
    stem = os.path.splitext(os.path.basename(path))[0]
    saved = 0
    for i in range(doc.page_count):
        text = doc[i].get_text().strip()
        if len(text) < MIN_CHARS:
            continue
        out = os.path.join(OUT_DIR, f"{stem}_p{i + 1:03d}.txt")
        with open(out, 'w', encoding='utf-8') as fh:
            fh.write(text)
        saved += 1
    total_chars = sum(len(open(os.path.join(OUT_DIR, f), encoding='utf-8').read())
                      for f in os.listdir(OUT_DIR) if f.startswith(stem))
    print(f"[OK] {os.path.basename(path)}  {doc.page_count} 页 → 有效文本页 {saved},共 {total_chars} 字")
    return saved


def main():
    os.makedirs(OUT_DIR, exist_ok=True)
    target = sys.argv[1] if len(sys.argv) > 1 else None
    if target:
        extract_one(os.path.join(PDF_DIR, target if target.endswith('.pdf') else target + '.pdf'))
        return
    total = 0
    for p in sorted(os.listdir(PDF_DIR)):
        if p.lower().endswith('.pdf'):
            total += extract_one(os.path.join(PDF_DIR, p))
    print(f"合计产出文本页: {total}")


if __name__ == "__main__":
    main()
