# -*- coding: utf-8 -*-
"""build_week4_figs.py — 第四周周报配图：Agent 一次任务的流式事件（据课程 P57 整理）。"""
import os

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch, FancyArrowPatch, Rectangle

ROOT = r"D:\medproject"
OUT = os.path.join(ROOT, "docs", "周报配图", "第四周")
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
    fig, ax = plt.subplots(figsize=(10.2, 5.3), dpi=260)
    ax.set_xlim(0, 102)
    ax.set_ylim(0, 53)
    ax.axis("off")
    ax.text(51, 50.6, "Agent 一次任务里的流式事件（据课程 P57 整理）", ha="center", va="center",
            fontsize=15, fontweight="bold", color=NAVY)

    # ---------- 顶部：一次任务的执行阶段 ----------
    ax.text(1.5, 45.4, "一次任务的实际执行顺序（一次提问要串好几次模型/工具调用）",
            fontsize=10.5, color=BLUE, fontweight="bold", va="center")
    y_top, h_top, w_top = 38.2, 5.6, 15.4
    xs = [1.5, 18.4, 35.3, 52.2, 69.1, 86.0]
    stages = ["用户提问", "模型思考\n决定调工具", "tool_call\n查天气", "工具返回\n结果", "模型组织\n最终回答", "结束"]
    for i, (x, s) in enumerate(zip(xs, stages)):
        fill, edge = (LORANGE, ORANGE) if i in (2, 3) else (LBLUE, BLUE)
        box(ax, x, y_top, w_top, h_top, s, fill=fill, edge=edge, size=9.6, bold=False)
    for i in range(5):
        arrow(ax, xs[i] + w_top + 0.3, y_top + h_top / 2, xs[i + 1] - 0.3, y_top + h_top / 2)

    # ---------- 三种消费方式 ----------
    rows = [
        ("invoke()", "等全部跑完，一次性返回最终结果", 26.5, RED, "#FDECEC", 0.0, 6.0),
        ("stream(stream_mode=\"values\")", "每完成一步给一份完整状态快照（含历史消息，直接打印会重复）", 16.5, ORANGE, LORANGE, 0.6, 5.4),
        ("stream(stream_mode=\"messages\")", "给 token 级增量；工具调用先以 tool_calls 块出现，再是回答文字", 6.5, GREEN, LGREEN, 0.2, 6.2),
    ]
    for label, desc, y, edge, fill, dy, fs in rows:
        ax.add_patch(Rectangle((1.5, y), 96.0, 7.0, facecolor=fill, edgecolor=edge,
                               linewidth=1.2, zorder=1, alpha=0.55))
        ax.text(3.2, y + 4.9, label, fontsize=11.2, color=edge, fontweight="bold", va="center")
        ax.text(3.2, y + 2.0, desc, fontsize=9.2, color="#333333", va="center")
        # 右侧示意：返回节奏
        for k in range(5):
            ax.add_patch(Rectangle((74 + k * 4.3, y + 1.6), 3.2, 3.6, facecolor=edge,
                                   edgecolor="none", alpha=0.35 + 0.12 * k, zorder=2))

    # ---------- 底部提示 ----------
    ax.add_patch(FancyBboxPatch((1.5, 0.6), 96.0, 4.2, boxstyle="round,pad=0.3,rounding_size=0.8",
                                linewidth=1.0, edgecolor="#B9BFC9", facecolor="#F4F5F7",
                                linestyle="--"))
    ax.text(49.5, 2.7, "前端要分两类事件：正在调用工具（tool_calls） / 正在生成回答（token 增量）；"
                       "右侧方块 = 每次返回的数据块；用「已打印长度」游标只取新增内容",
            ha="center", va="center", fontsize=9.0, color="#4B5563")

    fig.tight_layout(pad=0.2)
    path = os.path.join(OUT, "图1_Agent流式事件.png")
    fig.savefig(path, facecolor="white", bbox_inches="tight")
    plt.close(fig)
    print("saved:", path)


if __name__ == "__main__":
    main()
