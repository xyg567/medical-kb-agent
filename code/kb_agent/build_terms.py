# -*- coding: utf-8 -*-
"""build_terms.py — 从语料里抽术语，生成 data/terms.json（药物 / 检查 / 病种 / 治疗手段）。

用途：
    1. 前端输入框自动补全；
    2. 检索时做同义词扩展（可选）；
    3. 统计"这个库认识哪些专业词"。

抽取方式：规则 + 频次。医学名词有明显构词规律（单抗/替尼/霉素/西林/沙坦/洛尔/靶向/放疗…），
比通用分词更可控，也不需要额外模型。
"""
import json
import os
import re
from collections import Counter

ROOT = os.path.dirname(os.path.abspath(__file__))
TEXT_DIR = os.path.join(ROOT, "..", "..", "corpus", "text")
OUT = os.path.join(ROOT, "..", "..", "data", "terms.json")

RULES = {
    "drug": [r"[\u4e00-\u9fffA-Za-z0-9]{2,10}(?:单抗|替尼|霉素|西林|沙坦|洛尔|地平|唑|胺|酸|瑞|韦)"],
    "exam": [r"(?:钼靶|超声|MRI|CT|PET-CT|穿刺活检|病理检查|免疫组化|基因检测|FISH|IHC)"],
    "disease": [r"[\u4e00-\u9fff]{2,8}(?:癌|瘤|综合征)"],
    "therapy": [r"(?:内分泌治疗|靶向治疗|免疫治疗|化疗|放疗|手术|新辅助|辅助治疗|姑息治疗|介入治疗)"],
}

# 过滤明显的噪声词
NOISE = {"可能", "如果", "因此", "可以", "建议", "上述", "以下", "下列", "不能", "需要", "应该",
         "同时", "此外", "但是", "并且", "以及", "或者", "包括", "表现为", "考虑", "诊断", "治疗",
         "疾病", "肿瘤", "癌症", "患者", "医院", "医生", "检查", "手术"}
# 含这些片段的一律丢掉（机构名、文件名、页码残留）
NOISE_PARTS = ("中国", "中华", "协会", "委员会", "指南", "规范", "专家", "共识", "分会",
               "年版", "目录", "附录", "见表", "如下", "以上", "附属", "大学", "医院", "研究所")


def main():
    counter = {k: Counter() for k in RULES}
    files = [f for f in os.listdir(TEXT_DIR) if f.endswith(".txt")]
    for fname in files:
        text = open(os.path.join(TEXT_DIR, fname), encoding="utf-8").read()
        for kind, patterns in RULES.items():
            for pat in patterns:
                for m in re.finditer(pat, text):
                    term = m.group(0)
                    if not (2 <= len(term) <= 14):
                        continue
                    if term in NOISE or any(p in term for p in NOISE_PARTS):
                        continue
                    # 去掉粘连在词首的连接词/副词
                    for pre in ("而后", "以及", "建议", "如果", "对于", "目前", "其中", "因此", "可考虑", "采用"):
                        if term.startswith(pre) and len(term) - len(pre) >= 3:
                            term = term[len(pre):]
                            break
                    counter[kind][term] += 1

    data = {}
    for kind, cnt in counter.items():
        # 至少出现 3 次才收录，避免一次性噪声
        data[kind] = [t for t, c in cnt.most_common(120) if c >= 3]

    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    with open(OUT, "w", encoding="utf-8") as fh:
        json.dump(data, fh, ensure_ascii=False, indent=1)

    print("pages:", len(files))
    for k, v in data.items():
        print(f"{k:8s} {len(v):3d} 个  例：{'、'.join(v[:8])}")
    print("saved:", OUT)


if __name__ == "__main__":
    main()
