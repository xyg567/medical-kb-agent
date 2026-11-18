# -*- coding: utf-8 -*-
"""eval_recall.py — 检索质量对比:纯向量 vs 混合检索(向量+BM25)的 source-hit@5

12 题每道标注"正确答案应在哪份文档"(source 前缀)。
hit@5 = top-5 检索块里有没有 ≥1 块来自正确文档。
跑法: python eval_recall.py
"""
import os
import sys

ROOT = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, ROOT)
import kb_rag  # noqa: E402

QA = [
    ('乳腺癌的症状有哪些', '乳腺癌诊治指南'),
    ('乳腺癌的内分泌治疗', '乳腺癌诊治指南'),
    ('鼻咽癌要做哪些检查', '鼻咽癌'),
    ('肺癌的靶向治疗', '肺癌'),
    ('BI-RADS分级是什么意思', '乳腺影像'),
    ('乳腺癌术后多久复查', '乳腺癌诊治指南'),
    ('什么是三阴性乳腺癌', '乳腺癌诊治指南'),
    ('肺癌早期症状', '肺癌'),
    ('鼻咽癌的治疗方案', '鼻咽癌'),
    ('乳腺超声怎么做', '乳腺癌诊治指南'),
    ('乳腺癌的筛查建议', '乳腺癌诊治指南'),
    ('HER2阳性是什么意思', '乳腺癌诊治指南'),
]


def main():
    model = kb_rag.load_model()
    ret = kb_rag.Retriever(model, kb_rag.get_collection())

    for label, hybrid in [('纯向量', False), ('混合检索', True)]:
        hit = 0
        print(f'\n=== {label} source-hit@5 ===')
        for q, prefix in QA:
            _, metas, _ = ret.retrieve(q, top_k=5, hybrid=hybrid)
            ok = any(m['source'].startswith(prefix) for m in metas)
            hit += ok
            print(f"[{'✓' if ok else '✗'}] {q}  → 期望《{prefix}》")
        print(f'{label} hit@5: {hit}/{len(QA)} = {hit/len(QA):.0%}')


if __name__ == '__main__':
    main()
