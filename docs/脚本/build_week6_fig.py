# -*- coding: utf-8 -*-
"""build_week6_fig.py — 第六周周报配图：三层记忆与上下文拼装。"""
import os

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyArrowPatch, FancyBboxPatch

ROOT = r"D:\medproject"
OUT = os.path.join(ROOT, "docs", "周报配图", "第六周")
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
GREY = "#6B7280"


def box(ax, x, y, w, h, title, sub="", fill=LBLUE, edge=BLUE, ts=11.5, ss=9):
    ax.add_patch(FancyBboxPatch((x, y), w, h, boxstyle="round,pad=0.35,rounding_size=0.9",
                                linewidth=1.4, edgecolor=edge, facecolor=fill, zorder=2))
    ax.text(x + w / 2, y + h / 2 + (0.9 if sub else 0), title, ha="center", va="center",
            fontsize=ts, color="#1B1B1B", fontweight="bold", zorder=3)
    if sub:
        ax.text(x + w / 2, y + h / 2 - 1.7, sub, ha="center", va="center",
                fontsize=ss, color="#3A3A3A", zorder=3)


def arrow(ax, x1, y1, x2, y2, color=BLUE, ls="-"):
    ax.add_patch(FancyArrowPatch((x1, y1), (x2, y2), arrowstyle="-|>", mutation_scale=13,
                                 linewidth=1.5, color=color, linestyle=ls, zorder=1,
                                 shrinkA=1, shrinkB=1))


def main():
    fig, ax = plt.subplots(figsize=(10.6, 5.4), dpi=260)
    ax.set_xlim(0, 106)
    ax.set_ylim(0, 54)
    ax.axis("off")
    ax.text(53, 51.4, "三层记忆与提示词上下文拼装", ha="center", va="center",
            fontsize=15, fontweight="bold", color=NAVY)

    # 左：三层记忆
    ax.text(1.5, 45.6, "① 记忆分层（按“离现在多远”决定压缩方式）", fontsize=11, color=BLUE,
            fontweight="bold", va="center")
    rows = [
        (36.0, "短期记忆 · turns", "最近 4 轮原话，按原文进提示词", LGREEN, GREEN),
        (26.4, "中期记忆 · summary", "更早的对话压成 150 字摘要", LORANGE, ORANGE),
        (16.8, "长期记忆 · topics", "跨会话累计关注病种，提示领域", LBLUE, BLUE),
    ]
    for y, t, s, fill, edge in rows:
        box(ax, 1.5, y, 46.0, 7.0, t, s, fill=fill, edge=edge, ts=11, ss=8.8)

    ax.text(25, 13.2, "存储：data/memory/<会话id>.json，一浏览器一会话",
            ha="center", fontsize=8.6, color=GREY, va="center")

    # 右：拼装与去向
    ax.text(55.0, 45.6, "② 拼装成上下文，进提示词", fontsize=11, color=BLUE,
            fontweight="bold", va="center")
    box(ax, 55.0, 30.0, 24.0, 12.0, "上下文块", "长期关注 + 前情摘要\n+ 最近对话", ts=11, ss=8.6,
        fill="#F4F5F7", edge="#8A94A6")
    box(ax, 84.0, 34.6, 20.0, 8.0, "提示词模板", "类型 + 上下文\n+ 资料 + 问题", ts=10.5, ss=8.2)
    box(ax, 84.0, 22.0, 20.0, 8.0, "大模型", "glm-4-flash", ts=10.5, ss=8.2, fill=LORANGE, edge=ORANGE)

    arrow(ax, 55.0 + 24.0 + 0.4, 36.0, 84.0 - 0.4, 38.6)
    arrow(ax, 94.0, 34.6 - 0.4, 94.0, 30.0 + 0.4, color=ORANGE)
    arrow(ax, 47.5 + 0.4, 39.5, 55.0 - 0.4, 38.0, color=GREEN)
    arrow(ax, 47.5 + 0.4, 29.9, 55.0 - 0.4, 35.0, color=ORANGE)
    arrow(ax, 47.5 + 0.4, 20.3, 55.0 - 0.4, 32.0, color=BLUE)

    ax.text(67.0, 27.0, "每次回答后回写：\n原话入短期 → 满了触发摘要 →\n命中病种累加到长期",
            ha="center", va="center", fontsize=8.4, color="#3A3A3A", style="italic")

    # 底部说明
    ax.add_patch(FancyBboxPatch((1.5, 2.0), 102.5, 7.6, boxstyle="round,pad=0.3,rounding_size=0.8",
                                linewidth=1.0, edgecolor="#B9BFC9", facecolor="#F4F5F7",
                                linestyle="--"))
    ax.text(52.7, 5.8, "同时给领域闸门兜底：追问“那它的副作用呢”没有病种词，\n"
                       "用长期记忆里的主题继承领域，避免被误判成库外问题",
            ha="center", va="center", fontsize=9.0, color="#4B5563")

    fig.tight_layout(pad=0.2)
    path = os.path.join(OUT, "图0_三层记忆.png")
    fig.savefig(path, facecolor="white", bbox_inches="tight")
    plt.close(fig)
    print("saved:", path)


if __name__ == "__main__":
    main()
