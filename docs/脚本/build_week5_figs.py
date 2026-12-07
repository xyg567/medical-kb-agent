# -*- coding: utf-8 -*-
"""build_week5_figs.py — 第五周周报配图：领域闸门与拒答解释 / 检索过程可见事件流 / 评测基线。"""
import os

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch, FancyArrowPatch, Rectangle

ROOT = r"D:\medproject"
OUT = os.path.join(ROOT, "docs", "周报配图", "第五周")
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
GREY = "#6B7280"


def box(ax, x, y, w, h, text, fill=LBLUE, edge=BLUE, size=11, bold=True, color="#1B1B1B"):
    ax.add_patch(FancyBboxPatch((x, y), w, h, boxstyle="round,pad=0.4,rounding_size=1.0",
                                linewidth=1.4, edgecolor=edge, facecolor=fill, zorder=2))
    ax.text(x + w / 2, y + h / 2, text, ha="center", va="center", fontsize=size,
            color=color, fontweight="bold" if bold else "normal", zorder=3)


def arrow(ax, x1, y1, x2, y2, color=BLUE):
    ax.add_patch(FancyArrowPatch((x1, y1), (x2, y2), arrowstyle="-|>", mutation_scale=14,
                                 linewidth=1.6, color=color, zorder=1, shrinkA=1, shrinkB=1))


def main():
    # ---------- 图 1：领域闸门与拒答解释 ----------
    fig, ax = plt.subplots(figsize=(10.2, 5.6), dpi=260)
    ax.set_xlim(0, 102)
    ax.set_ylim(0, 56)
    ax.axis("off")
    ax.text(51, 53.6, "智能体问答主流程：检索前的领域闸门 + 拒答解释", ha="center", va="center",
            fontsize=15, fontweight="bold", color=NAVY)

    # 主链
    xs, y, h, w = [1.5, 21.5, 41.5], 41.0, 7.0, 16.0
    labels = ["用户提问", "意图分类\n6 类 + 低置信开放", "领域闸门\n病种/术语表 + 词面校验"]
    for x, s in zip(xs, labels):
        box(ax, x, y, w, h, s, fill=LBLUE, edge=BLUE, size=10.0, bold=False)
    for i in range(2):
        arrow(ax, xs[i] + w + 0.3, y + h / 2, xs[i + 1] - 0.3, y + h / 2)

    # 命中分支
    arrow(ax, xs[2] + w / 2, y, xs[2] + w / 2, y - 1.6, color=GREEN)
    ax.text(xs[2] + w / 2 + 1.2, y - 2.6, "命中：库内主题", fontsize=9.5, color=GREEN, fontweight="bold")
    box(ax, 24.0, 24.5, 24.0, 8.0, "混合检索\n向量 + BM25，RRF 融合", fill=LGREEN, edge=GREEN, size=10.0, bold=False)
    arrow(ax, 36.0, 24.5, 36.0, 22.9, color=GREEN)
    box(ax, 24.0, 14.5, 24.0, 8.0, "流式回答\n[编号] 引用 + 文件#页码", fill=LGREEN, edge=GREEN, size=10.0, bold=False)

    # 未命中分支
    arrow(ax, 58.6, y + h / 2, 73.2, y + h / 2, color=RED)
    ax.text(66.0, y + h / 2 + 1.8, "未命中：库外主题", fontsize=9.5, color=RED,
            fontweight="bold", ha="center")
    card = FancyBboxPatch((74.0, 12.0), 26.5, 36.0, boxstyle="round,pad=0.4,rounding_size=1.2",
                          linewidth=1.4, edgecolor=RED, facecolor="#FDECEC", zorder=2)
    ax.add_patch(card)
    ax.text(87.2, 45.4, "拒答解释卡（不再只说「未提及」）", ha="center", va="center",
            fontsize=10.2, color=RED, fontweight="bold")
    lines = [
        ("① 为什么拒", "问题主题与本库覆盖\n范围不重合（词面 0 重合\n且向量低于阈值）"),
        ("② 本库覆盖什么", "乳腺癌 2026 / BI-RADS\n2013 / 肺癌 2024 /\n鼻咽癌诊疗指南"),
        ("③ 可以问什么", "给 2–3 个示例问题，\n把死胡同变成地图"),
    ]
    yy = 39.0
    for t, d in lines:
        ax.text(76.0, yy, t, fontsize=9.6, color=RED, fontweight="bold", va="center")
        ax.text(76.0, yy - 2.4, d, fontsize=8.6, color="#333333", va="top")
        yy -= 11.0

    # 底部说明
    ax.add_patch(FancyBboxPatch((1.5, 0.8), 70.0, 8.2, boxstyle="round,pad=0.3,rounding_size=0.8",
                                linewidth=1.0, edgecolor="#B9BFC9", facecolor="#F4F5F7", linestyle="--"))
    ax.text(36.5, 4.9, "闸门放在检索之前：库外问题不进向量库，0.4 秒内直接返回解释，\n"
                       "既省一次检索，也避免「硬凑一个看似相关的块」去回答感冒这类问题",
            ha="center", va="center", fontsize=9.0, color="#4B5563")

    fig.tight_layout(pad=0.2)
    path = os.path.join(OUT, "图1_领域闸门与拒答解释.png")
    fig.savefig(path, facecolor="white", bbox_inches="tight")
    plt.close(fig)
    print("saved:", path)

    # ---------- 图 2：检索过程可见（SSE 事件流） ----------
    fig, ax = plt.subplots(figsize=(10.2, 5.0), dpi=260)
    ax.set_xlim(0, 102)
    ax.set_ylim(0, 50)
    ax.axis("off")
    ax.text(51, 47.6, "检索过程可见：kb_web 的 SSE 事件分类（按课程 P57 落地）", ha="center", va="center",
            fontsize=15, fontweight="bold", color=NAVY)

    ax.text(1.5, 42.0, "一次提问的事件序列（时间从左到右）", fontsize=10.5, color=BLUE,
            fontweight="bold", va="center")
    y_top, h_top, w_top = 33.0, 6.2, 16.4
    xs = [1.5, 19.6, 37.7, 55.8, 73.9]
    stages = [
        ("status\n正在检索…", BLUE, LBLUE),
        ("evidence\n证据块（文件#页码）", GREEN, LGREEN),
        ("status\n正在生成…", BLUE, LBLUE),
        ("tokens\n回答逐字增量", ORANGE, LORANGE),
        ("citations\n引用列表 + 页码", GREEN, LGREEN),
    ]
    for i, (x, (s, edge, fill)) in enumerate(zip(xs, stages)):
        box(ax, x, y_top, w_top, h_top, s, fill=fill, edge=edge, size=9.8, bold=False)
        if i < 4:
            arrow(ax, x + w_top + 0.3, y_top + h_top / 2, xs[i + 1] - 0.3, y_top + h_top / 2)

    rows = [
        ("改动前", "只有一种事件：模型生成的 token；检索阶段界面空白，摘录模式瞬间出结果没有过程感", RED, "#FDECEC"),
        ("改动后", "事件带类型前缀：status → 画 loading；evidence → 画原文卡片；tokens → 逐字渲染；摘录模式统一走同一条事件流", GREEN, LGREEN),
    ]
    yy = 22.0
    for label, desc, edge, fill in rows:
        ax.add_patch(Rectangle((1.5, yy - 1.0), 96.0, 8.2, facecolor=fill, edgecolor=edge,
                               linewidth=1.2, zorder=1, alpha=0.55))
        ax.text(3.2, yy + 5.2, label, fontsize=11.0, color=edge, fontweight="bold", va="center")
        ax.text(3.2, yy + 2.2, desc, fontsize=9.2, color="#333333", va="center")
        yy -= 10.5

    ax.add_patch(FancyBboxPatch((1.5, 0.8), 96.0, 6.6, boxstyle="round,pad=0.3,rounding_size=0.8",
                                linewidth=1.0, edgecolor="#B9BFC9", facecolor="#F4F5F7", linestyle="--"))
    ax.text(49.5, 4.1, "摘录模式出结果太快（约 0.15 秒），状态行会闪一下就消失：对耗时 < 300ms 的 status 事件不做渲染，避免闪烁",
            ha="center", va="center", fontsize=9.0, color="#4B5563")

    fig.tight_layout(pad=0.2)
    path = os.path.join(OUT, "图2_检索过程可见事件流.png")
    fig.savefig(path, facecolor="white", bbox_inches="tight")
    plt.close(fig)
    print("saved:", path)

    # ---------- 图 3：评测基线 ----------
    fig, ax = plt.subplots(figsize=(8.6, 4.4), dpi=260)
    items = [
        ("资料内命中\n（12 题，回归）", 12, 12, GREEN),
        ("资料外拒答\n（3 题，旧基线）", 3, 3, GREEN),
        ("资料外拒答\n（6 道新常见病题）", 6, 6, GREEN),
        ("检索 source-hit@5\n（纯向量 = 混合）", 11, 12, ORANGE),
    ]
    names = [t[0] for t in items]
    hit = [t[1] for t in items]
    total = [t[2] for t in items]
    colors = ["#2E7D32", "#2E7D32", "#66BB6A", "#C08A2E"]
    ypos = list(range(len(items)))[::-1]
    for yp, n, h, t, c in zip(ypos, names, hit, total, colors):
        ax.barh(yp, t, height=0.52, color="#E5E7EB", zorder=1)
        ax.barh(yp, h, height=0.52, color=c, zorder=2)
        ax.text(t + 0.15, yp, f"{h}/{t}（{h / t * 100:.0f}%）", va="center", fontsize=11,
                fontweight="bold", color=c)
    ax.set_yticks(ypos)
    ax.set_yticklabels(names, fontsize=10.5)
    ax.set_xlim(0, 14.2)
    ax.set_xticks(range(0, 13, 2))
    ax.set_xlabel("题数", fontsize=10)
    ax.set_title("第五周复测：领域闸门上线后评测基线（eval_qa / eval_recall）", fontsize=13,
                 fontweight="bold", color=NAVY, pad=10)
    for spine in ("top", "right"):
        ax.spines[spine].set_visible(False)
    ax.tick_params(axis="x", labelsize=9)
    fig.tight_layout(pad=0.4)
    path = os.path.join(OUT, "图3_评测基线.png")
    fig.savefig(path, facecolor="white", bbox_inches="tight")
    plt.close(fig)
    print("saved:", path)


if __name__ == "__main__":
    main()
