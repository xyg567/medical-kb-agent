# -*- coding: utf-8 -*-
"""build_week3_figs.py — 生成第三周周报示意图(图1 系统数据流、图6 语料与评测看板)。

数据来源(真实):
    corpus/text 页数、Chroma 块数、eval_recall.py 与 prepare() 实测。
"""
import os

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch, FancyArrowPatch

ROOT = r"D:\medproject"
OUT = os.path.join(ROOT, "docs", "周报配图", "第三周")
os.makedirs(OUT, exist_ok=True)

plt.rcParams["font.family"] = "Microsoft YaHei"
plt.rcParams["axes.unicode_minus"] = False

NAVY = "#1F3864"
BLUE = "#2E5C8A"
LBLUE = "#EAF2FB"
ORANGE = "#C08A2E"
LORANGE = "#FFF4E2"
GREEN = "#2E7D32"
LGREEN = "#E8F5E9"
RED = "#B23A3A"
LRED = "#FDECEC"
GREY = "#6B7280"


def box(ax, x, y, w, h, title, sub="", fill=LBLUE, edge=BLUE, tsize=12.5, ssize=10):
    p = FancyBboxPatch((x, y), w, h, boxstyle="round,pad=0.4,rounding_size=1.2",
                       linewidth=1.5, edgecolor=edge, facecolor=fill, zorder=2)
    ax.add_patch(p)
    ax.text(x + w / 2, y + h / 2 + (1.2 if sub else 0), title, ha="center", va="center",
            fontsize=tsize, color="#1B1B1B", fontweight="bold", zorder=3)
    if sub:
        ax.text(x + w / 2, y + h / 2 - 2.4, sub, ha="center", va="center",
                fontsize=ssize, color="#3A3A3A", zorder=3)


def arrow(ax, x1, y1, x2, y2, color=BLUE):
    ax.add_patch(FancyArrowPatch((x1, y1), (x2, y2), arrowstyle="-|>", mutation_scale=17,
                                 linewidth=1.8, color=color, zorder=1, shrinkA=1, shrinkB=1))


def fig_arch():
    fig, ax = plt.subplots(figsize=(10.0, 5.5), dpi=260)
    ax.set_xlim(0, 100)
    ax.set_ylim(0, 55)
    ax.axis("off")
    ax.text(50, 52.6, "医疗知识库问答系统 · 数据流", ha="center", va="center",
            fontsize=16, fontweight="bold", color=NAVY)

    # ---------------- ① 离线建库 ----------------
    ax.text(2, 46.4, "① 离线建库（一次性）", fontsize=12, color=BLUE, fontweight="bold", va="center")
    ax.plot([2, 98], [44.6, 44.6], color="#D5DEEA", lw=1, ls=(0, (4, 3)))

    yA, hA, wA, gap = 36.0, 7.2, 17.2, 3.0
    xs = [2.0 + i * (wA + gap) for i in range(5)]
    items = [
        ("指南 PDF", "4 份 · 747 页", LBLUE, BLUE),
        ("解析 / OCR", "文字型 vs 扫描型", LORANGE, ORANGE),
        ("清洗 + 切块", "160 字 · 叠 30", LBLUE, BLUE),
        ("bge 向量化", "512 维 · 本地", LORANGE, ORANGE),
        ("Chroma", "4804 块", LBLUE, BLUE),
    ]
    for x, (t, s, fill, edge) in zip(xs, items):
        box(ax, x, yA, wA, hA, t, s, fill=fill, edge=edge)
    for i in range(len(xs) - 1):
        arrow(ax, xs[i] + wA + 0.5, yA + hA / 2, xs[i + 1] - 0.5, yA + hA / 2)

    # ---------------- ② 在线问答 ----------------
    ax.text(2, 31.6, "② 在线问答（每次提问）", fontsize=12, color=BLUE, fontweight="bold", va="center")
    ax.plot([2, 98], [29.8, 29.8], color="#D5DEEA", lw=1, ls=(0, (4, 3)))

    yB, hB, wB, gapB = 20.5, 7.2, 14.2, 2.6
    xsB = [2.0 + i * (wB + gapB) for i in range(6)]
    itemsB = [
        ("提问", "中文自然语言", LBLUE, BLUE),
        ("意图分类", "6 类 + 开放", LBLUE, BLUE),
        ("混合检索", "向量 + BM25", LBLUE, BLUE),
        ("拒答闸门", "阈值 + 词面", LRED, RED),
        ("双模式作答", "摘录 / AI", LGREEN, GREEN),
        ("答案 + 页码", "点开看原件", LGREEN, GREEN),
    ]
    for x, (t, s, fill, edge) in zip(xsB, itemsB):
        box(ax, x, yB, wB, hB, t, s, fill=fill, edge=edge, tsize=12, ssize=9.2)
    for i in range(len(xsB) - 1):
        arrow(ax, xsB[i] + wB + 0.3, yB + hB / 2, xsB[i + 1] - 0.3, yB + hB / 2,
              color=GREEN if i == 3 else BLUE)

    ax.text(70.6, 17.4, "摘录 = 原文直出（0.15 s）　AI = glm-4-flash（约 3 s）",
            ha="center", va="center", fontsize=9.2, color="#3A3A3A", style="italic")
    ax.text(1.6, 13.4, "拒答 = “资料未提及” + 声明本库覆盖范围", fontsize=9.2, color=RED,
            va="center", style="italic")

    p = FancyBboxPatch((2.0, 2.2), 96.0, 6.6, boxstyle="round,pad=0.35,rounding_size=1.0",
                       linewidth=1.1, edgecolor="#B9BFC9", facecolor="#F4F5F7", linestyle="--")
    ax.add_patch(p)
    ax.text(50, 5.5, "可选：Neo4j 图谱双引擎（结构化问题走精确查，内存受限时默认关闭）",
            ha="center", va="center", fontsize=9.6, color="#4B5563")

    fig.tight_layout(pad=0.15)
    path = os.path.join(OUT, "图1_系统数据流架构.png")
    fig.savefig(path, facecolor="white", bbox_inches="tight")
    plt.close(fig)
    print("saved:", path)


def fig_eval():
    fig, axes = plt.subplots(1, 2, figsize=(9.6, 3.5), dpi=260,
                             gridspec_kw={"width_ratios": [1.2, 1]})

    ax = axes[0]
    docs = [("BI-RADS 图谱", 547, 2156), ("乳腺癌指南", 98, 1413),
            ("肺癌诊疗", 39, 962), ("鼻咽癌指南", 63, 273)][::-1]
    names = [d[0] for d in docs]
    chunks = [d[2] for d in docs]
    bars = ax.barh(names, chunks, color=["#9DB4D6", "#7D9BC8", "#5C82B5", "#2E5C8A"], height=0.55)
    for b, (n, pages, ch) in zip(bars, docs):
        ax.text(ch + 30, b.get_y() + b.get_height() / 2, f"{ch} 块 / {pages} 页",
                va="center", fontsize=9)
    ax.set_xlim(0, 2650)
    ax.set_xlabel("检索块数", fontsize=9.5)
    ax.set_title("① 4 份指南 747 页 → 4804 块", fontsize=12.5, color=NAVY, fontweight="bold")
    ax.tick_params(labelsize=10)
    ax.spines[["top", "right"]].set_visible(False)
    ax.grid(axis="x", color="#E5E7EB", lw=0.8)
    ax.set_axisbelow(True)

    ax = axes[1]
    labels = ["资料内答出\n(12 题)", "检索 hit@5\n(12 题)", "资料外拒答\n(4 题)"]
    vals = [100, 92, 25]
    notes = ["12/12", "11/12", "1/4"]
    colors = [GREEN, BLUE, RED]
    bars = ax.barh(labels, vals, color=colors, height=0.5)
    for b, v, n in zip(bars, vals, notes):
        ax.text(v + 2.5, b.get_y() + b.get_height() / 2, f"{v}% ({n})", va="center", fontsize=9.5)
    ax.set_xlim(0, 120)
    ax.set_xlabel("百分比（2026-11-22 复测）", fontsize=9.5)
    ax.set_title("② 检索达标，拒答未达标", fontsize=12.5, color=NAVY, fontweight="bold")
    ax.tick_params(labelsize=10)
    ax.spines[["top", "right"]].set_visible(False)
    ax.grid(axis="x", color="#E5E7EB", lw=0.8)
    ax.set_axisbelow(True)

    fig.tight_layout(pad=1.0)
    path = os.path.join(OUT, "图6_语料与评测看板.png")
    fig.savefig(path, facecolor="white", bbox_inches="tight")
    plt.close(fig)
    print("saved:", path)


if __name__ == "__main__":
    fig_arch()
    fig_eval()
