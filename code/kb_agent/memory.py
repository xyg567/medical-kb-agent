# -*- coding: utf-8 -*-
"""memory.py — 三层记忆（短期 / 中期 / 长期）。

设计目标：让多轮问答在大模型上下文里"记得住、放得下、跨会话还在"。

    短期记忆  turns      最近 4 轮原话，直接进提示词（保证指代能对上）
    中期记忆  summary    更早的对话压成一段摘要（控制 token，不丢主线）
    长期记忆  topics     跨会话累计的关注领域，用来提示"这个用户长期看什么"

存储：data/memory/<sid>.json（本地文件，不入库；一个浏览器一个 sid）。
所有操作都吞异常——记忆坏了可以降级，不能影响答题。
"""
from __future__ import annotations

import json
import os
import re
import time

MAX_TURNS = 8          # 原话最多留 4 轮（user+assistant 各 4 条）
SUMMARY_LIMIT = 220    # 摘要最多 220 字，避免挤占上下文
TOPIC_LIMIT = 6

TOPIC_WORDS = ["乳腺癌", "肺癌", "鼻咽癌", "乳腺影像", "BI-RADS", "高血压", "心脏", "肝癌", "糖尿病"]


def _dir(root):
    p = os.path.join(root, "data", "memory")
    os.makedirs(p, exist_ok=True)
    return p


def load(root, sid):
    path = os.path.join(_dir(root), f"{sid}.json")
    if not os.path.exists(path):
        return {"summary": "", "turns": [], "topics": {}, "updated": 0}
    try:
        with open(path, encoding="utf-8") as fh:
            data = json.load(fh)
        data.setdefault("summary", "")
        data.setdefault("turns", [])
        data.setdefault("topics", {})
        return data
    except Exception:
        return {"summary": "", "turns": [], "topics": {}, "updated": 0}


def save(root, sid, data):
    try:
        data["updated"] = int(time.time())
        path = os.path.join(_dir(root), f"{sid}.json")
        tmp = path + ".tmp"
        with open(tmp, "w", encoding="utf-8") as fh:
            json.dump(data, fh, ensure_ascii=False, indent=1)
        os.replace(tmp, path)
    except Exception:
        pass


def clear(root, sid):
    try:
        path = os.path.join(_dir(root), f"{sid}.json")
        if os.path.exists(path):
            os.remove(path)
    except Exception:
        pass


def add_turn(data, role, content):
    data["turns"].append({"role": role, "content": content[:600]})
    if len(data["turns"]) > MAX_TURNS:
        data["turns"] = data["turns"][-MAX_TURNS:]


def detect_topics(question):
    return [w for w in TOPIC_WORDS if w in question]


def bump_topics(data, question):
    for t in detect_topics(question):
        data["topics"][t] = data["topics"].get(t, 0) + 1
    if len(data["topics"]) > TOPIC_LIMIT:
        keep = sorted(data["topics"].items(), key=lambda kv: -kv[1])[:TOPIC_LIMIT]
        data["topics"] = dict(keep)


def summary_block(data):
    """拼给提示词用的上下文：长期关注 + 中期摘要 + 最近原话。"""
    parts = []
    topics = [k for k, v in sorted(data.get("topics", {}).items(), key=lambda kv: -kv[1]) if v >= 2]
    if topics:
        parts.append("用户长期关注：" + "、".join(topics[:4]))
    if data.get("summary"):
        parts.append("前情摘要：" + data["summary"])
    turns = data.get("turns") or []
    recent = turns[-4:]
    if recent:
        lines = []
        for t in recent:
            who = "用户" if t.get("role") == "user" else "助手"
            text = re.sub(r"\s+", " ", str(t.get("content") or ""))[:120]
            lines.append(f"{who}：{text}")
        parts.append("最近对话：\n" + "\n".join(lines))
    return "\n".join(parts)


def should_summarize(data):
    return len(data.get("turns", [])) >= MAX_TURNS


def build_summary_prompt(data):
    turns = data.get("turns", [])[:-2]          # 留最近一轮在原文里
    if not turns:
        return None
    lines = []
    for t in turns[-10:]:
        who = "用户" if t.get("role") == "user" else "助手"
        text = re.sub(r"\s+", " ", str(t.get("content") or ""))[:160]
        lines.append(f"{who}：{text}")
    return (
        "把下面的医患问答对话压缩成一段不超过 150 字的中文摘要，"
        "保留用户关注的主题、已确认的事实和未解决的问题，不要添加新信息。\n\n"
        "对话：\n" + "\n".join(lines) + "\n\n摘要："
    )


def after_summary(data, summary):
    """摘要生成后，把被压缩的早期原话丢掉，只留最近一轮。"""
    if summary:
        data["summary"] = summary.strip()[:SUMMARY_LIMIT]
    data["turns"] = data["turns"][-2:]
