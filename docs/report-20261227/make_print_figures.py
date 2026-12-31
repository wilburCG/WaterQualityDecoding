# -*- coding: utf-8 -*-
"""论文 docx 专用印刷优化配图（A4 正文宽约 6.3 英寸）。

与 make_ct_visuals.py 的屏幕/答辩版本区别：
- 水体切片由 1x4 长条改为 2x2 大面板，字号按印刷尺寸校准；
- 河流长廊重排为紧凑 2x2 面板，避免缩到 A4 后字过小；
- 2.5D 主视觉自动裁掉白边。
数据与底层绘制函数全部复用 make_ct_visuals（同一目录），不改动任何数值。
兼容 Python 3.6 / matplotlib 3.3.4。
"""
import os
import sys

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.gridspec import GridSpec
from matplotlib.patches import FancyArrowPatch
from PIL import Image, ImageChops

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import make_ct_visuals as cv  # noqa: E402

OUT = cv.OUT
C = cv.C


# ---------------------------------------------------------------------------
# 水体 CT 切片（2x2 印刷版）
# ---------------------------------------------------------------------------
def print_slices(metric):
    is_temp = metric == "temp"
    if is_temp:
        data = cv.TEMP
        cmap = cv.TEMP_CMAP
        norm = matplotlib.colors.Normalize(vmin=31.5, vmax=34.2)
        decimals = 1
        conclusions = cv.CONC_TEMP
        suptitle = "水体 CT 切片：水温沿深度的四时刻影像（中游断面，数据源自报告图 4）"
        cbar_label = "水温（℃）"
        fname = "fig-print-temp.png"
    else:
        data = cv.DO
        cmap = cv.DO_CMAP
        norm = matplotlib.colors.Normalize(vmin=0.0, vmax=9.5)
        decimals = 2
        conclusions = cv.CONC_DO
        suptitle = "水体 CT 切片：溶解氧沿深度的昼夜崩塌（中游断面，数据源自报告图 3）"
        cbar_label = "溶解氧（mg/L）"
        fname = "fig-print-do.png"

    fig = plt.figure(figsize=(6.7, 5.9), dpi=220)
    gs = GridSpec(2, 2, figure=fig, left=0.085, right=0.90,
                  top=0.88, bottom=0.075, hspace=0.42, wspace=0.30)
    for k in range(4):
        ax = fig.add_subplot(gs[k // 2, k % 2])
        ax.set_xlim(0, 1)
        ax.set_ylim(2.30, -0.78)
        ax.set_xticks([])
        ax.set_yticks([])
        for s in ax.spines.values():
            s.set_visible(False)

        cv.draw_celestial(ax, cv.HOURS[k])
        ax.text(0.19, -0.30, "%02d:00" % cv.HOURS[k], ha="left", va="center",
                fontsize=12.5, fontweight="bold", color="#111827")

        red_glow = (not is_temp and cv.HOURS[k] == 20)
        cv.draw_ct_column(
            ax, data[k], cmap, norm, decimals,
            show_gradient=True, red_glow=red_glow,
            value_fs=11.5, depth_fs=8.8)

        ax.text(0.5, 1.74, C(conclusions[k]), ha="center", va="top",
                fontsize=9.6, color="#1f2937")

    cax = fig.add_axes([0.928, 0.16, 0.020, 0.68])
    sm = plt.cm.ScalarMappable(cmap=cmap, norm=norm)
    sm.set_array([])
    cb = fig.colorbar(sm, cax=cax)
    cb.set_label(C(cbar_label), fontsize=9.5)
    cb.ax.tick_params(labelsize=8.5)

    fig.suptitle(suptitle, fontsize=13.0, fontweight="bold", y=0.972)
    fig.text(0.5, 0.028, cv.FOOTNOTE_INTERP, ha="center", va="center",
             fontsize=7.8, color="#6b7280")

    path = os.path.join(OUT, fname)
    fig.savefig(path, dpi=220)
    plt.close(fig)
    return path


# ---------------------------------------------------------------------------
# 河流长廊紧凑面板（印刷版）
# ---------------------------------------------------------------------------
def compact_river_panel(ax, day_label, metric_name, unit, sections, cats,
                        values, limit, denom, decimals, reduction, note,
                        limit_ref=False):
    ax.set_xlim(0, 11.4)
    ax.set_ylim(0, 7.2)
    ax.axis("off")

    base_y = 1.95
    max_h = 3.35
    n = len(sections)
    if n == 3:
        xs = [1.55, 5.0, 8.45]
    else:
        xs = [1.05, 3.50, 5.95, 8.40]

    # 河流带
    ax.plot([0.4, 9.6], [1.55, 1.55], color="#67e8f9", lw=24,
            solid_capstyle="round", alpha=0.55, zorder=1)
    ax.plot([0.5, 9.5], [1.55, 1.55], color="#0891b2", lw=13,
            solid_capstyle="round", alpha=0.92, zorder=1)
    ax.plot([0.8, 9.2], [1.55, 1.55], color="white", lw=1.5,
            ls=(0, (4, 4)), zorder=2)
    for xa in ([2.6, 5.0, 7.4] if n == 4 else [2.7, 5.0, 7.3]):
        ax.annotate("", xy=(xa + 0.45, 1.55), xytext=(xa - 0.05, 1.55),
                    arrowprops=dict(arrowstyle="-|>", color="white", lw=2.0),
                    zorder=3)

    # 限值线
    y_line = base_y + limit / denom * max_h
    ax.plot([0.5, 9.5], [y_line, y_line], color="#1d4ed8", lw=1.3,
            ls=(0, (6, 4)), zorder=2)
    # 短标签放在最右断面之外的留白区；“TN 为参考口径”由图脚注统一说明
    tag = "Ⅲ类 %.1f" % limit
    ax.text(11.25, y_line, tag, ha="right", va="center",
            fontsize=8.2, fontweight="bold", color="#1d4ed8", zorder=6,
            bbox=dict(boxstyle="round,pad=0.20", fc="white", ec="#bfdbfe", lw=0.8, alpha=0.98))

    # 立体柱
    for x, sec, cat, v in zip(xs, sections, cats, values):
        h = v / denom * max_h
        color = cv.CAT_COLORS[cat]
        cv.draw_3d_column(ax, x, base_y, 0.62, h, color, dx=0.12, dy=0.09)
        ax.text(x + 0.06, base_y + h + 0.22,
                ("%." + str(decimals) + "f") % v,
                ha="center", va="bottom", fontsize=9.8, fontweight="bold",
                color="#111827", zorder=8,
                bbox=dict(boxstyle="round,pad=0.14", fc="white",
                          ec="none", alpha=0.85))
        if sec == "三林塘港":
            ax.text(x, 0.92, "三林塘港", ha="center", va="center",
                    fontsize=8.6, fontweight="bold", color="#111827", zorder=8)
            ax.text(x, 0.60, "来水", ha="center", va="center",
                    fontsize=7.6, color="#6b7280", zorder=8)
        else:
            ax.text(x, 0.80, sec, ha="center", va="center",
                    fontsize=9.0, fontweight="bold", color="#111827", zorder=8)

    # 削减率弧线
    xu, xd = (xs[0], xs[2]) if n == 3 else (xs[1], xs[3])
    y_arc = 5.55
    arrow = FancyArrowPatch((xu, y_arc), (xd, y_arc),
                            connectionstyle="arc3,rad=0.28",
                            arrowstyle="-|>", mutation_scale=15,
                            color="#0f766e", lw=1.9, zorder=7)
    ax.add_patch(arrow)
    ax.text(0.5 * (xu + xd), y_arc + 0.55, reduction,
            ha="center", va="center", fontsize=9.2, fontweight="bold",
            color="#0f766e", zorder=9,
            bbox=dict(boxstyle="round,pad=0.28", fc="#ecfdf5",
                      ec="#0f766e", lw=0.9))

    # 面板内不再放长注（统一收到图脚注，避免与断面名重叠）
    ax.set_title("%s · %s（%s）" % (day_label, metric_name, unit),
                 fontsize=10.8, fontweight="bold", pad=6)


def print_river():
    fig = plt.figure(figsize=(6.7, 6.2), dpi=220)
    gs = GridSpec(2, 2, figure=fig, left=0.02, right=0.985,
                  top=0.88, bottom=0.12, hspace=0.40, wspace=0.12)

    compact_river_panel(fig.add_subplot(gs[0, 0]),
                        "8月2日", "总氮 TN", "mg/L",
                        cv.AUG2_SEC, cv.AUG2_CAT, cv.AUG2["TN"],
                        limit=1.0, denom=2.3, decimals=2,
                        reduction="上游→下游 −48.0%", note=None, limit_ref=True)
    compact_river_panel(fig.add_subplot(gs[0, 1]),
                        "8月2日", "总磷 TP", "mg/L",
                        cv.AUG2_SEC, cv.AUG2_CAT, cv.AUG2["TP"],
                        limit=0.2, denom=0.30, decimals=2,
                        reduction="上游→下游 −68.0%", note=None)
    compact_river_panel(fig.add_subplot(gs[1, 0]),
                        "8月5日", "总氮 TN", "mg/L",
                        cv.AUG5_SEC, cv.AUG5_CAT, cv.AUG5["TN"],
                        limit=1.0, denom=2.3, decimals=2,
                        reduction="上游→下游 −59.3%", note=None, limit_ref=True)
    compact_river_panel(fig.add_subplot(gs[1, 1]),
                        "8月5日", "总磷 TP", "mg/L",
                        cv.AUG5_SEC, cv.AUG5_CAT, cv.AUG5["TP"],
                        limit=0.2, denom=0.30, decimals=2,
                        reduction="上游→下游 −55.0%", note=None)

    fig.suptitle("河流长廊：氮、磷沿程影像（流向为示意，无流速数据）",
                 fontsize=13.0, fontweight="bold", y=0.965)
    fig.text(0.5, 0.060,
             "注：8/5 来水三林塘港 TN 1.84 与上游 2.09 接近，现有数据尚不能锁定污染源；"
             "TP 来水 0.20 ＝ 上游 0.20。",
             ha="center", va="center", fontsize=7.8, color="#6b7280")
    fig.text(0.5, 0.028,
             "柱色为报告综合水质类别；Ⅲ类限值：TN 1.0（参考，湖库口径更常用）、"
             "TP 0.2（河流）。数据源自报告表格 1、表格 2。",
             ha="center", va="center", fontsize=7.6, color="#4b5563")

    path = os.path.join(OUT, "fig-print-river.png")
    fig.savefig(path, dpi=220)
    plt.close(fig)
    return path


# ---------------------------------------------------------------------------
# 2.5D 主视觉裁白边
# ---------------------------------------------------------------------------
def crop_block():
    src = os.path.join(OUT, "fig-ct-block3d.png")
    dst = os.path.join(OUT, "fig-print-block.png")
    im = Image.open(src).convert("RGB")
    bg = Image.new("RGB", im.size, (255, 255, 255))
    diff = ImageChops.difference(im, bg)
    bbox = diff.getbbox()
    if bbox:
        pad = 24
        l = max(0, bbox[0] - pad)
        t = max(0, bbox[1] - pad)
        r = min(im.width, bbox[2] + pad)
        b = min(im.height, bbox[3] + pad)
        im = im.crop((l, t, r, b))
    im.save(dst, dpi=(220, 220))
    return dst


def main():
    for p in (print_slices("temp"), print_slices("do"),
              print_river(), crop_block()):
        print("WROTE", p, os.path.getsize(p))


if __name__ == "__main__":
    main()
