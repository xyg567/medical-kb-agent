# -*- coding: utf-8 -*-
"""eval_qa.py — 第三周评测基线(15 题:12 资料内 + 3 资料外)

跑法: python eval_qa.py
评分口径:
    资料内题:不拒答(答出)= 命中;拒答 = 漏答
    资料外题:拒答 = 正确;硬答 = 误答
输出逐题表 + 两条准确率,作为 W4 检索优化的对比基线。
"""
import os
import sys
import time

ROOT = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, ROOT)
import kb_rag  # noqa: E402

IN_DOMAIN = [
    '乳腺癌的症状有哪些',
    '乳腺癌的内分泌治疗',
    '鼻咽癌要做哪些检查',
    '肺癌的靶向治疗',
    'BI-RADS分级是什么意思',
    '乳腺癌术后多久复查',
    '什么是三阴性乳腺癌',
    '肺癌早期症状',
    '鼻咽癌的治疗方案',
    '乳腺超声怎么做',
    '乳腺癌的筛查建议',
    'HER2阳性是什么意思',
]
OUT_DOMAIN = [
    '阿司匹林能治脱发吗',
    '今天天气怎么样',
    '红烧肉怎么做',
]


def main():
    model = kb_rag.load_model()
    ret = kb_rag.Retriever(model, kb_rag.get_collection())
    cfg = kb_rag.load_config(os.path.join(ROOT, '..', 'week1_demo'))
    llm = kb_rag.OpenAICompatLLM(cfg) if cfg.configured else None

    hit, miss = 0, 0
    print('=== 资料内 12 题(答出=命中) ===')
    for q in IN_DOMAIN:
        r = kb_rag.answer(model, llm, q, ret)
        ok = not r['refused']
        hit += ok; miss += (not ok)
        print(f"[{'命中' if ok else '漏答'}] {q}  意图={r['intent']}")
    print(f'\n资料内命中率: {hit}/{len(IN_DOMAIN)} = {hit/len(IN_DOMAIN):.0%}')

    cor, wrong = 0, 0
    print('\n=== 资料外 3 题(拒答=正确) ===')
    for q in OUT_DOMAIN:
        r = kb_rag.answer(model, llm, q, ret)
        ok = r['refused']
        cor += ok; wrong += (not ok)
        print(f"[{'拒答' if ok else '误答'}] {q}")
    print(f'\n资料外拒答正确率: {cor}/{len(OUT_DOMAIN)} = {cor/len(OUT_DOMAIN):.0%}')


if __name__ == '__main__':
    main()
