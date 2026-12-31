# -*- coding: utf-8 -*-
"""科学诚实版河流长廊 GIF（替换跨指标数值补间版本）。

原则：
- 每个指标段内，柱体从河面「生长」到真实值（几何动画允许）；
- 柱顶数字始终显示该指标的真实实测值，绝不显示跨指标插值出的假数字；
- 指标之间用硬切换（不同量纲的 TN/TP/CODMn 不应互相 morph）。
兼容 Python 3.6 / matplotlib 3.3.4。
"""
import os
import math

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.animation import PillowWriter

import make_ct_visuals as cv

OUT = cv.OUT

METRICS = [
    {"key": "TN", "name": "总氮 TN", "unit": "mg/L", "limit": 1.0,
     "denom": 2.3, "decimals": 2, "values": [1.84, 2.09, 0.78, 0.85],
     "reduction": "上游→下游 −59.3%"},
    {"key": "TP", "name": "总磷 TP", "unit": "mg/L", "limit": 0.2,
     "denom": 0.30, "decimals": 2, "values": [0.20, 0.20, 0.13, 0.09],
     "reduction": "上游→下游 −55.0%"},
    {"key": "CODMn", "name": "高锰酸盐指数 CODMn", "unit": "mg/L",
     "limit": 6.0, "denom": 7.0, "decimals": 2,
     "values": [5.84, 6.17, 5.04, 4.63], "reduction": None},
]

XS = [1.15, 3.80, 6.45, 9.10]
BASE_Y = 1.75
MAX_H = 3.85
GROW_FRAMES = 11
HOLD_FRAMES = 16
FPS = 12


def ease_cos(p):
    return 0.5 - 0.5 * math.cos(math.pi * p)


def draw_frame(ax, m, grow):
    """grow: 0..1 柱体生长进度；数字始终为真实值。"""
    ax.clear()
    ax.set_xlim(0, 11.6)
    ax.set_ylim(0, 8.7)
    ax.axis("off")

    ax.text(0.35, 8.15, m["name"], ha="left", va="center",
            fontsize=21, fontweight="bold", color="#0f3b57")
    ax.text(0.38, 7.55, "单位：%s" % m["unit"], ha="left",
            va="center", fontsize=12.5, color="#4b6575")
    if m["reduction"]:
        ax.text(11.25, 8.05, m["reduction"], ha="right", va="center",
                fontsize=15, fontweight="bold", color="#0f766e",
                bbox=dict(boxstyle="round,pad=0.32", fc="#ecfdf5",
                          ec="#0f766e", lw=1.1))

    # 河流带
    ax.plot([0.45, 10.05], [1.30, 1.30], color="#67e8f9", lw=30,
            solid_capstyle="round", alpha=0.55, zorder=1)
    ax.plot([0.55, 9.95], [1.30, 1.30], color="#0891b2", lw=16,
            solid_capstyle="round", alpha=0.90, zorder=1)
    ax.plot(cv.np.linspace(0.85, 9.65, 50), cv.np.full(50, 1.30),
            color="white", lw=1.6, ls=(0, (5, 5)), zorder=2)
    for xa in [2.7, 5.3, 7.9]:
        ax.annotate("", xy=(xa + 0.5, 1.30), xytext=(xa - 0.05, 1.30),
                    arrowprops=dict(arrowstyle="-|>", color="white", lw=2.2),
                    zorder=3)

    # Ⅲ类限值线（真实限值，不做跨指标插值）
    lim_y = BASE_Y + m["limit"] / m["denom"] * MAX_H
    ax.plot([0.5, 9.95], [lim_y, lim_y], color="#1d4ed8",
            lw=1.5, ls=(0, (6, 4)), zorder=2)
    lim_txt = "Ⅲ类 %.1f" % m["limit"]
    if m["key"] == "TN":
        lim_txt += "（参考）"
    ax.text(10.02, lim_y, lim_txt, ha="left", va="center",
            fontsize=9.8, color="#1d4ed8", zorder=6)

    # 立体柱：几何生长；数值标签始终是真实值
    for k, x in enumerate(XS):
        true_v = m["values"][k]
        h = (true_v / m["denom"]) * MAX_H * grow
        cat = cv.AUG5_CAT[k]
        color = cv.CAT_COLORS[cat]
        cv.draw_3d_column(ax, x, BASE_Y, 0.82, max(h, 0.01), color,
                          dx=0.16, dy=0.12)
        if grow > 0.55:
            ax.text(x + 0.08, BASE_Y + (true_v / m["denom"]) * MAX_H + 0.26,
                    ("%." + str(m["decimals"]) + "f") % true_v,
                    ha="center", va="bottom", fontsize=12,
                    fontweight="bold", color="#111827", zorder=8,
                    bbox=dict(boxstyle="round,pad=0.15", fc="white",
                              ec="none", alpha=0.85))
        if cv.AUG5_SEC[k] == "三林塘港":
            ax.text(x, 0.72, "三林塘港", ha="center", va="center",
                    fontsize=10.5, color="#111827")
            ax.text(x, 0.38, "来水", ha="center", va="center",
                    fontsize=9, color="#6b7280")
        else:
            ax.text(x, 0.60, cv.AUG5_SEC[k], ha="center", va="center",
                    fontsize=11, color="#111827")

    ax.text(0.35, 0.10,
            "流向为示意，无流速数据；NH₃-N 本轮未测；柱色为报告综合水质类别；柱高为生长动画，数字为实测值",
            ha="left", va="center", fontsize=9.0, color="#6b7280")


def main():
    path = os.path.join(OUT, "ct-river-nutrients.gif")
    fig = plt.figure(figsize=(9.6, 5.6), dpi=100)
    ax = fig.add_axes([0.02, 0.06, 0.96, 0.90])
    fig.patch.set_facecolor("white")

    writer = PillowWriter(fps=FPS)
    with writer.saving(fig, path, 100):
        for mi, m in enumerate(METRICS):
            for f in range(GROW_FRAMES):
                draw_frame(ax, m, ease_cos(f / float(GROW_FRAMES - 1)))
                writer.grab_frame()
            for _ in range(HOLD_FRAMES):
                draw_frame(ax, m, 1.0)
                writer.grab_frame()

    # 复用子任务的 GIF 重封装（规避 Pillow 增量帧串色）
    cv.save_normalized_gif(writer, path, int(1000 / FPS))
    plt.close(fig)

    from PIL import Image
    im = Image.open(path)
    print("WROTE", path, os.path.getsize(path), im.size, "frames=", im.n_frames)


if __name__ == "__main__":
    main()
