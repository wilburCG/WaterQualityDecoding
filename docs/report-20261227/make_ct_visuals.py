# -*- coding: utf-8 -*-
"""
《给小河照个CT》论文增强配图 + 答辩 GIF 生成脚本
兼容 Python 3.6 / matplotlib 3.3.4 / Pillow 8.4.0，仅使用 PillowWriter。
所有数据手工转录自课题报告，不得改动数值。
"""
import os
import math
import numpy as np

import matplotlib
matplotlib.use("Agg")
from matplotlib import font_manager
import matplotlib.pyplot as plt
from matplotlib.gridspec import GridSpec
from matplotlib.colors import LinearSegmentedColormap
from matplotlib.patches import Rectangle, Circle, Wedge, Polygon, FancyArrowPatch
from matplotlib.animation import PillowWriter

font_manager.fontManager.addfont('/usr/share/fonts/wqy-microhei/wqy-microhei.ttc')
plt.rcParams['font.sans-serif'] = ['WenQuanYi Micro Hei']
plt.rcParams['axes.unicode_minus'] = False

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, 'figures')
if not os.path.isdir(OUT):
    os.makedirs(OUT)

# ----------------------------------------------------------------------------
# 数据（逐字来自任务单 / 报告）
# ----------------------------------------------------------------------------
HOURS = [10, 15, 17, 20]
DEPTHS = [0.1, 0.5, 1.0, 1.5]

TEMP = [
    [33.0, 32.3, 31.9, 31.8],   # 10时
    [33.9, 32.5, 32.3, 32.0],   # 15时
    [34.0, 33.2, 32.5, 31.8],   # 17时
    [32.1, 32.1, 32.1, 32.1],   # 20时
]
DO = [
    [1.97, 1.81, 0.75, 0.48],
    [6.71, 3.72, 2.67, 2.27],
    [9.14, 7.57, 4.81, 1.29],
    [0.25, 0.17, 0.14, 0.13],
]

CONC_TEMP = [
    "表层开始升温",
    "垂向温差加大",
    "热分层最强：表底温差 2.2℃",
    "全柱 32.1℃，分层消失、上下混合",
]
CONC_DO = [
    "整柱 DO 偏低（0.48–1.97）",
    "表层产氧升至 6.71",
    "表层峰值 9.14，底层仅 1.29",
    "全柱 0.13–0.25，接近缺氧",
]

# 8月2日（上游、中游、下游）
AUG2_SEC = ["上游", "中游", "下游"]
AUG2_CAT = ["Ⅴ类", "Ⅳ类", "Ⅲ类"]
AUG2 = {
    "TN": [1.73, 1.21, 0.90],
    "TP": [0.25, 0.16, 0.08],
    "CODMn": [4.61, 4.56, 4.14],
    "NH3N": [0.47, 0.18, 0.28],
}

# 8月5日（三林塘港(来水)、上游、中游、下游）
AUG5_SEC = ["三林塘港", "上游", "中游", "下游"]
AUG5_CAT = ["Ⅴ类", "劣Ⅴ类", "Ⅲ类", "Ⅲ类"]
AUG5 = {
    "TN": [1.84, 2.09, 0.78, 0.85],
    "TP": [0.20, 0.20, 0.13, 0.09],
    "CODMn": [5.84, 6.17, 5.04, 4.63],
}

CAT_COLORS = {
    "Ⅲ类": "#16a34a",
    "Ⅳ类": "#ca8a04",
    "Ⅴ类": "#ea580c",
    "劣Ⅴ类": "#dc2626",
}

TEMP_CMAP = LinearSegmentedColormap.from_list(
    "ct_temp",
    ["#1e6091", "#2a93d5", "#74c0fc", "#ffd43b", "#f76707", "#d9480f"],
)
DO_CMAP = LinearSegmentedColormap.from_list(
    "ct_do",
    ["#b91c1c", "#ea580c", "#f59f00", "#12b886", "#1971c2"],
)

FOOTNOTE_INTERP = ("实测仅 10/15/17/20 四个时刻；色段在实测深度间线性插值，"
                   "仅用于可视化，不代表连续监测。")


def C(s):
    """WenQuanYi Micro Hei 的 U+2103(℃) 为空字形，改用 mathtext 度号。"""
    return s.replace("℃", r"$^\circ$C")

# ----------------------------------------------------------------------------
# 通用辅助
# ----------------------------------------------------------------------------
def shade(hex_color, factor):
    """颜色明暗缩放，factor>1 变亮，<1 变暗。"""
    hex_color = hex_color.lstrip('#')
    r, g, b = [int(hex_color[i:i + 2], 16) / 255.0 for i in (0, 2, 4)]
    if factor <= 1.0:
        r *= factor
        g *= factor
        b *= factor
    else:
        r = r + (1 - r) * (factor - 1.0)
        g = g + (1 - g) * (factor - 1.0)
        b = b + (1 - b) * (factor - 1.0)
    return (max(0.0, min(1.0, r)), max(0.0, min(1.0, g)), max(0.0, min(1.0, b)))


def depth_grid_values(values, n=90):
    """在 0~1.6 m 密网格上对 4 个实测深度线性插值（两端取边值）。"""
    z = np.linspace(0.0, 1.6, n)
    v = np.interp(z, DEPTHS, np.asarray(values, dtype=float))
    return z, v


def max_gradient_layer(values):
    """返回梯度最大的相邻深度区间 (d_top, d_bot, diff)；全相等返回 None。"""
    diffs = [abs(values[i + 1] - values[i]) for i in range(len(values) - 1)]
    k = int(np.argmax(diffs))
    if diffs[k] <= 1e-12:
        return None
    return DEPTHS[k], DEPTHS[k + 1], diffs[k]


def draw_celestial(ax, hour):
    """用等比例 inset 轴画不变形的太阳/月亮，位置在 ax 左上角。"""
    ins = ax.inset_axes([0.005, 0.85, 0.15, 0.13])
    ins.set_xlim(0, 1)
    ins.set_ylim(0, 1)
    ins.set_aspect("equal")
    ins.axis("off")
    if hour >= 20:
        ins.add_patch(Circle((0.46, 0.5), 0.34, facecolor="#fde68a",
                             edgecolor="#d97706", lw=1.2, zorder=6))
        ins.add_patch(Circle((0.60, 0.62), 0.30, facecolor="white",
                             edgecolor="white", lw=0.0, zorder=7))
    else:
        core = "#f97316" if hour >= 17 else "#f59e0b"
        ins.add_patch(Circle((0.5, 0.5), 0.25, facecolor=core,
                             edgecolor="#b45309", lw=1.0, zorder=6))
        for k in range(8):
            a = k * math.pi / 4.0
            x1 = 0.5 + 0.34 * math.cos(a)
            y1 = 0.5 + 0.34 * math.sin(a)
            x2 = 0.5 + 0.47 * math.cos(a)
            y2 = 0.5 + 0.47 * math.sin(a)
            ins.plot([x1, x2], [y1, y2], color=core, lw=2.4,
                     solid_capstyle="round", zorder=6)
    return ins


def draw_ct_column(ax, values, cmap, norm, decimals, show_gradient=True,
                   red_glow=False, value_fs=10.5, depth_fs=8.0,
                   col_x0=0.36, col_x1=0.62, label_x=0.665):
    """在当前 ax（x:0-1, y: 深度，倒置）绘制一根 CT 水体柱。"""
    z, vz = depth_grid_values(values)
    grad = vz.reshape(-1, 1)
    ax.imshow(grad, extent=[col_x0, col_x1, 1.6, 0.0], aspect="auto",
              cmap=cmap, norm=norm, zorder=1, interpolation="bilinear")
    # 柱边框
    ax.add_patch(Rectangle((col_x0, 0.0), col_x1 - col_x0, 1.6,
                           fill=False, edgecolor="#1f2937", lw=1.3, zorder=4))
    # 夜间缺氧淡红强调
    if red_glow:
        ax.add_patch(Rectangle((col_x0 - 0.035, -0.03),
                               (col_x1 - col_x0) + 0.07, 1.66,
                               facecolor="#fecaca", edgecolor="#dc2626",
                               lw=2.0, ls=(0, (5, 3)), alpha=0.45, zorder=0))
    # 深度刻度小字
    for d in DEPTHS:
        ax.text(col_x0 - 0.025, d, ("%.1f" % d), ha="right", va="center",
                fontsize=depth_fs, color="#4b5563", zorder=6)
    # 实测点 + 数值
    xc = 0.5 * (col_x0 + col_x1)
    for d, v in zip(DEPTHS, values):
        ax.plot([xc], [d], marker="o", ms=7.5, mfc="white",
                mec="#111827", mew=1.3, zorder=7)
        txt = ("%." + str(decimals) + "f") % v
        ax.text(label_x, d, txt, ha="left", va="center",
                fontsize=value_fs, color="#111827", zorder=7)
    # 梯度最大层虚线
    if show_gradient:
        layer = max_gradient_layer(values)
        if layer is not None:
            dtop, dbot, _diff = layer
            ax.add_patch(Rectangle((col_x0, dtop), col_x1 - col_x0,
                                   dbot - dtop, fill=False,
                                   edgecolor="#111827", lw=1.5,
                                   ls=(0, (4, 2)), zorder=6))
            ym = 0.5 * (dtop + dbot)
            ax.text(0.5 * (col_x0 + col_x1), ym, "梯度最大层",
                    ha="center", va="center", fontsize=8.2, color="#111827",
                    zorder=8,
                    bbox=dict(boxstyle="round,pad=0.18", fc="white",
                              ec="none", alpha=0.78))


def new_column_axes(fig, rect):
    ax = fig.add_axes(rect)
    ax.set_xlim(0, 1)
    ax.set_ylim(2.38, -0.66)
    ax.set_xticks([])
    ax.set_yticks([])
    for s in ax.spines.values():
        s.set_visible(False)
    return ax


# ----------------------------------------------------------------------------
# 图 1 / 图 2：四时刻水体 CT 切片关键帧
# ----------------------------------------------------------------------------
def make_frames_figure(metric):
    is_temp = (metric == "temp")
    if is_temp:
        data = TEMP
        cmap = TEMP_CMAP
        norm = matplotlib.colors.Normalize(vmin=31.5, vmax=34.2)
        decimals = 1
        conclusions = CONC_TEMP
        suptitle = "水体 CT 切片：水温沿深度的四时刻影像（中游断面，数据源自报告图 4）"
        cbar_label = "水温 TEMP（℃）"
        fname = "fig-ct-temp-frames.png"
    else:
        data = DO
        cmap = DO_CMAP
        norm = matplotlib.colors.Normalize(vmin=0.0, vmax=9.5)
        decimals = 2
        conclusions = CONC_DO
        suptitle = "水体 CT 切片：溶解氧沿深度的昼夜崩塌（中游断面，数据源自报告图 3）"
        cbar_label = "溶解氧 DO（mg/L）"
        fname = "fig-ct-do-frames.png"

    fig = plt.figure(figsize=(16, 5.2), dpi=150)
    gs = GridSpec(1, 4, figure=fig, left=0.055, right=0.895,
                  top=0.80, bottom=0.175, wspace=0.62)
    axes = [fig.add_subplot(gs[0, k]) for k in range(4)]
    for k, ax in enumerate(axes):
        ax.set_xlim(0, 1)
        ax.set_ylim(2.16, -0.60)
        ax.set_xticks([])
        ax.set_yticks([])
        for s in ax.spines.values():
            s.set_visible(False)

        draw_celestial(ax, HOURS[k])
        ax.text(0.185, -0.30, "%02d:00" % HOURS[k], ha="left", va="center",
                fontsize=13.5, fontweight="bold", color="#111827")

        red_glow = (not is_temp and HOURS[k] == 20)
        draw_ct_column(ax, data[k], cmap, norm, decimals,
                       show_gradient=True, red_glow=red_glow)

        ax.text(0.5, 1.74, C(conclusions[k]), ha="center", va="top",
                fontsize=10.5, color="#1f2937", wrap=True)

    cax = fig.add_axes([0.925, 0.205, 0.013, 0.55])
    sm = plt.cm.ScalarMappable(cmap=cmap, norm=norm)
    sm.set_array([])
    cb = fig.colorbar(sm, cax=cax)
    cb.set_label(C(cbar_label), fontsize=10.5)
    cb.ax.tick_params(labelsize=9)

    fig.suptitle(suptitle, fontsize=17, fontweight="bold", y=0.965)
    fig.text(0.5, 0.05, FOOTNOTE_INTERP, ha="center", va="center",
             fontsize=9.2, color="#6b7280")

    path = os.path.join(OUT, fname)
    fig.savefig(path, dpi=200)
    plt.close(fig)
    return path


# ----------------------------------------------------------------------------
# 图 3：河流长廊 2x2
# ----------------------------------------------------------------------------
def draw_3d_column(ax, x, base_y, w, h, color, dx=0.17, dy=0.13, zorder=3):
    # 顶面
    top = Polygon([
        (x - w / 2, base_y + h),
        (x + w / 2, base_y + h),
        (x + w / 2 + dx, base_y + h + dy),
        (x - w / 2 + dx, base_y + h + dy),
    ], closed=True, facecolor=shade(color, 1.18), edgecolor="#1f2937",
        lw=0.8, zorder=zorder)
    ax.add_patch(top)
    # 右侧面
    right = Polygon([
        (x + w / 2, base_y),
        (x + w / 2 + dx, base_y + dy),
        (x + w / 2 + dx, base_y + h + dy),
        (x + w / 2, base_y + h),
    ], closed=True, facecolor=shade(color, 0.72), edgecolor="#1f2937",
        lw=0.8, zorder=zorder)
    ax.add_patch(right)
    # 正面
    front = Rectangle((x - w / 2, base_y), w, h,
                      facecolor=color, edgecolor="#1f2937", lw=0.9,
                      zorder=zorder + 1)
    ax.add_patch(front)


def draw_gallery_panel(ax, day_label, metric_name, unit, sections, cats,
                       values, limit, denom, decimals, reduction, note,
                       limit_ref=False):
    ax.set_xlim(0, 11.6)
    ax.set_ylim(0, 10.4)
    ax.axis("off")

    base_y = 2.75
    max_h = 4.55
    n = len(sections)
    if n == 3:
        xs = [1.75, 5.30, 8.85]
    else:
        xs = [1.15, 3.80, 6.45, 9.10]

    # 河流带
    ax.plot([0.45, 10.05], [2.28, 2.28], color="#67e8f9", lw=36,
            solid_capstyle="round", alpha=0.55, zorder=1)
    ax.plot([0.55, 9.95], [2.28, 2.28], color="#0891b2", lw=20,
            solid_capstyle="round", alpha=0.90, zorder=1)
    # 白色流向虚线
    ax.plot(np.linspace(0.85, 9.65, 60), np.full(60, 2.28),
            color="white", lw=1.8, ls=(0, (5, 5)), zorder=2)
    for xa in [2.7, 5.3, 7.9]:
        ax.annotate("", xy=(xa + 0.55, 2.28), xytext=(xa - 0.05, 2.28),
                    arrowprops=dict(arrowstyle="-|>", color="white",
                                    lw=2.4), zorder=3)

    # Ⅲ类限值虚线
    ylim_line = base_y + limit / denom * max_h
    ax.plot([0.5, 9.95], [ylim_line, ylim_line], color="#1d4ed8",
            lw=1.5, ls=(0, (6, 4)), zorder=2)
    tag = "Ⅲ类 %.1f" % limit
    if limit_ref:
        tag += "（参考）"
    ax.text(10.02, ylim_line, tag, ha="left", va="center",
            fontsize=9.3, color="#1d4ed8", zorder=6)

    # 立体柱
    for x, sec, cat, v in zip(xs, sections, cats, values):
        h = v / denom * max_h
        color = CAT_COLORS[cat]
        draw_3d_column(ax, x, base_y, 0.86, h, color)
        ax.text(x + 0.085, base_y + h + 0.30,
                ("%." + str(decimals) + "f") % v,
                ha="center", va="bottom", fontsize=11.5, fontweight="bold",
                color="#111827", zorder=8,
                bbox=dict(boxstyle="round,pad=0.16", fc="white",
                          ec="none", alpha=0.82))
        if sec == "三林塘港":
            ax.text(x, 1.62, "三林塘港", ha="center", va="center",
                    fontsize=10.2, color="#111827", zorder=8)
            ax.text(x, 1.18, "来水", ha="center", va="center",
                    fontsize=8.8, color="#6b7280", zorder=8)
        else:
            ax.text(x, 1.42, sec, ha="center", va="center",
                    fontsize=10.6, color="#111827", zorder=8)

    # 上游 -> 下游 削减率弧形箭头
    if n == 3:
        xu, xd = xs[0], xs[2]
    else:
        xu, xd = xs[1], xs[3]
    y_arc = 8.35
    arrow = FancyArrowPatch((xu, y_arc), (xd, y_arc),
                            connectionstyle="arc3,rad=0.28",
                            arrowstyle="-|>", mutation_scale=20,
                            color="#0f766e", lw=2.2, zorder=7)
    ax.add_patch(arrow)
    ax.text(0.5 * (xu + xd), y_arc + 0.82, reduction,
            ha="center", va="center", fontsize=11.5, fontweight="bold",
            color="#0f766e", zorder=9,
            bbox=dict(boxstyle="round,pad=0.32", fc="#ecfdf5",
                      ec="#0f766e", lw=1.0))

    # 灰色旁注
    if note:
        ax.text(0.5, 0.30, note, ha="left", va="center",
                fontsize=8.9, color="#6b7280", zorder=8)

    ax.set_title("%s · %s（%s）" % (day_label, metric_name, unit),
                 fontsize=13.5, fontweight="bold", pad=8)


def make_river_gallery():
    fig = plt.figure(figsize=(16, 10.0), dpi=100)
    gs = GridSpec(2, 2, figure=fig, left=0.035, right=0.985,
                  top=0.89, bottom=0.10, hspace=0.22, wspace=0.10)

    ax1 = fig.add_subplot(gs[0, 0])
    draw_gallery_panel(
        ax1, "8月2日", "总氮 TN", "mg/L", AUG2_SEC, AUG2_CAT,
        AUG2["TN"], limit=1.0, denom=2.3, decimals=2,
        reduction="上游→下游削减 48.0%", note=None, limit_ref=True)

    ax2 = fig.add_subplot(gs[0, 1])
    draw_gallery_panel(
        ax2, "8月2日", "总磷 TP", "mg/L", AUG2_SEC, AUG2_CAT,
        AUG2["TP"], limit=0.2, denom=0.30, decimals=2,
        reduction="上游→下游削减 68.0%", note=None)

    ax3 = fig.add_subplot(gs[1, 0])
    draw_gallery_panel(
        ax3, "8月5日", "总氮 TN", "mg/L", AUG5_SEC, AUG5_CAT,
        AUG5["TN"], limit=1.0, denom=2.3, decimals=2,
        reduction="上游→下游削减 59.3%",
        note="注：来水 1.84 与上游 2.09 接近，污染源尚不能锁定",
        limit_ref=True)

    ax4 = fig.add_subplot(gs[1, 1])
    draw_gallery_panel(
        ax4, "8月5日", "总磷 TP", "mg/L", AUG5_SEC, AUG5_CAT,
        AUG5["TP"], limit=0.2, denom=0.30, decimals=2,
        reduction="上游→下游削减 55.0%",
        note="注：来水 0.20 ＝ 上游 0.20")

    fig.suptitle("河流长廊：氮、磷沿程影像（流向为示意，无流速数据）",
                 fontsize=19, fontweight="bold", y=0.965)
    fig.text(0.5, 0.035,
             "柱色为报告综合水质类别；Ⅲ类限值：TN 1.0（参考，湖库口径更常用）、"
             "TP 0.2（河流）。数据源自报告表格1、表格2。",
             ha="center", va="center", fontsize=10, color="#4b5563")

    path = os.path.join(OUT, "fig-ct-river-gallery.png")
    fig.savefig(path, dpi=200)
    plt.close(fig)
    return path


# ----------------------------------------------------------------------------
# 图 4：2.5D CT 影像块主视觉
# ----------------------------------------------------------------------------
def make_block_3d():
    fig = plt.figure(figsize=(18, 9), dpi=100)
    ax = fig.add_axes([0.0, 0.0, 1.0, 1.0])
    ax.set_xlim(0, 18)
    ax.set_ylim(0, 9)
    ax.axis("off")
    fig.patch.set_facecolor("white")

    # 标题
    ax.text(9.0, 8.45, "时间 × 断面 × 深度：同汾泾数字档案 CT 影像",
            ha="center", va="center", fontsize=27, fontweight="bold",
            color="#0f3b57")
    ax.text(9.0, 7.92,
            "顶面：8月5日沿程总氮 TN 立体柱    正面：17:00 水温垂向 CT 色场    "
            "流向（示意，无流速数据）：三林塘港 → 上游 → 中游 → 下游",
            ha="center", va="center", fontsize=12.5, color="#4b6575")

    # 块体参数
    x0, x1 = 2.3, 13.3          # 正面左右
    yb, yt = 1.35, 5.55         # 正面下/上
    ox, oy = 1.7, 1.05          # 斜视角偏移

    # 右侧面
    right_face = Polygon([
        (x1, yb), (x1, yt), (x1 + ox, yt + oy), (x1 + ox, yb + oy)
    ], closed=True, facecolor="#0b5578", edgecolor="#083344", lw=1.4,
        zorder=2)
    ax.add_patch(right_face)

    # 正面水温色场（17时）
    vals17 = TEMP[2]
    z, vz = depth_grid_values(vals17, n=100)
    norm17 = matplotlib.colors.Normalize(vmin=31.8, vmax=34.0)
    ax.imshow(vz.reshape(-1, 1),
              extent=[x0, x1, yb, yt], aspect="auto",
              cmap=TEMP_CMAP, norm=norm17, zorder=3,
              interpolation="bilinear")
    ax.add_patch(Rectangle((x0, yb), x1 - x0, yt - yb, fill=False,
                           edgecolor="#082f49", lw=1.6, zorder=5))

    # 正面深度坐标与传感器链（x = 3.55）
    sx = 3.65
    ax.plot([sx, sx], [yb + 0.12, yt - 0.12], color="white", lw=1.6,
            ls=(0, (3, 3)), zorder=6)
    for d, v in zip(DEPTHS, vals17):
        yy = yt - (d / 1.6) * (yt - yb)
        ax.plot([sx], [yy], marker="o", ms=9, mfc="white",
                mec="#082f49", mew=1.5, zorder=7)
        ax.text(sx + 0.22, yy, C("%.1f m · %.1f℃" % (d, v)),
                ha="left", va="center", fontsize=10.5, color="white",
                zorder=8,
                bbox=dict(boxstyle="round,pad=0.2", fc="#082f49",
                          ec="none", alpha=0.55))
    ax.text(x0 + 0.15, yb - 0.32, "水深剖面（m，表层在上）",
            ha="left", va="center", fontsize=10.5, color="#082f49")

    # 顶面河面
    top_face = Polygon([
        (x0, yt), (x1, yt), (x1 + ox, yt + oy), (x0 + ox, yt + oy)
    ], closed=True, facecolor="#38bdf8", edgecolor="#0e7490", lw=1.6,
        alpha=0.92, zorder=4)
    ax.add_patch(top_face)
    # 顶面流向虚线箭头（沿顶面中线）
    ly0 = yt + oy * 0.52
    lx0 = x0 + ox * 0.52 + 0.3
    lx1 = x1 + ox * 0.52 - 0.3
    ax.plot([lx0, lx1], [ly0, ly0], color="white", lw=2.2,
            ls=(0, (7, 5)), zorder=6)
    for frac in [0.22, 0.5, 0.78]:
        xa = lx0 + frac * (lx1 - lx0)
        ax.annotate("", xy=(xa + 0.55, ly0), xytext=(xa - 0.05, ly0),
                    arrowprops=dict(arrowstyle="-|>", color="white",
                                    lw=2.6), zorder=7)
    # 顶面 4 断面：定位针 + TN 立体小柱
    fracs = [0.07, 0.33, 0.63, 0.90]
    sec_names = AUG5_SEC
    tn_vals = AUG5["TN"]
    tn_cats = AUG5_CAT
    pin_y = yt + 0.02
    for frac, name, v, cat in zip(fracs, sec_names, tn_vals, tn_cats):
        px = x0 + frac * (x1 - x0)
        # 定位针（前边缘小圆点 + 细虚线连到顶面柱基）
        ax.plot([px], [pin_y], marker="v", ms=11, mfc="#fde047",
                mec="#854d0e", mew=1.2, zorder=9)
        base_x = px + ox * 0.55
        base_y = yt + oy * 0.55
        ax.plot([px, base_x], [pin_y, base_y], color="#854d0e", lw=1.0,
                ls=(0, (2, 2)), zorder=8)
        # TN 立体小柱
        h = v / 2.3 * 1.22
        w = 0.52
        dx, dy = 0.20, 0.14
        col = CAT_COLORS[cat]
        ax.add_patch(Polygon([
            (base_x - w / 2, base_y + h),
            (base_x + w / 2, base_y + h),
            (base_x + w / 2 + dx, base_y + h + dy),
            (base_x - w / 2 + dx, base_y + h + dy),
        ], closed=True, facecolor=shade(col, 1.18), edgecolor="#1f2937",
            lw=0.8, zorder=9))
        ax.add_patch(Polygon([
            (base_x + w / 2, base_y),
            (base_x + w / 2 + dx, base_y + dy),
            (base_x + w / 2 + dx, base_y + h + dy),
            (base_x + w / 2, base_y + h),
        ], closed=True, facecolor=shade(col, 0.72), edgecolor="#1f2937",
            lw=0.8, zorder=9))
        ax.add_patch(Rectangle((base_x - w / 2, base_y), w, h,
                               facecolor=col, edgecolor="#1f2937",
                               lw=0.9, zorder=10))
        ax.text(base_x + dx * 0.5, base_y + h + dy + 0.10,
                "TN %.2f" % v, ha="center", va="bottom", fontsize=10,
                fontweight="bold", color="#111827", zorder=11)
        ax.text(px, yt - 0.28, name, ha="center", va="top",
                fontsize=11.5, fontweight="bold", color="white", zorder=11,
                bbox=dict(boxstyle="round,pad=0.22", fc="#0c4a6e",
                          ec="white", lw=0.8, alpha=0.92))

    # 水温色标（右侧竖排，避开底部脚注）
    cax = fig.add_axes([0.905, 0.30, 0.014, 0.38])
    sm = plt.cm.ScalarMappable(cmap=TEMP_CMAP, norm=norm17)
    sm.set_array([])
    cb = fig.colorbar(sm, cax=cax)
    cb.set_ticks([31.8, 32.0, 32.5, 33.0, 33.5, 34.0])
    cb.set_label(C("正面：17:00 水温（℃）"), fontsize=10.5)
    cb.ax.tick_params(labelsize=9)

    # 角落说明
    ax.text(17.75, 0.45,
            "数据：2026-08-01～05 课题实测；本图为数据可视化示意，非实测三维地形",
            ha="right", va="center", fontsize=9.5, color="#6b7280")
    ax.text(0.35, 0.45, "上海浦东 · 同汾泾（川杨河支流，全长 2.07 km）",
            ha="left", va="center", fontsize=10, color="#4b5563")

    path = os.path.join(OUT, "fig-ct-block3d.png")
    fig.savefig(path, dpi=200)
    plt.close(fig)
    return path


# ----------------------------------------------------------------------------
# GIF 1：双水体柱 ping-pong 动画
# ----------------------------------------------------------------------------
def interp_series(hour, table):
    out = []
    for j in range(len(DEPTHS)):
        col = [table[k][j] for k in range(len(HOURS))]
        out.append(float(np.interp(hour, HOURS, col)))
    return out


def fmt_hour(h):
    hh = int(math.floor(h))
    mm = int(round((h - hh) * 60.0))
    if mm == 60:
        hh += 1
        mm = 0
    return "%02d:%02d" % (hh, mm)


def save_normalized_gif(writer, path, duration_ms):
    """PillowWriter 已完成帧捕获；这里逐帧自适应量化并以 disposal=2
    重新封装（每帧按背景重建、不依赖增量合成），避免部分解码器对
    增量帧局部调色板处理出错，同时保证 PIL 读出帧数与捕获帧数一致。"""
    from PIL import Image
    pframes = []
    for fr in writer._frames:
        pframes.append(fr.convert("RGB").quantize(
            colors=256, method=Image.MEDIANCUT, dither=Image.NONE))
    pframes[0].save(path, save_all=True, append_images=pframes[1:],
                    duration=duration_ms, loop=0, disposal=2,
                    optimize=False)


def make_water_column_gif():
    n_frames = 48
    fig = plt.figure(figsize=(9.2, 5.6), dpi=100)
    ax_t = fig.add_axes([0.075, 0.20, 0.40, 0.62])
    ax_d = fig.add_axes([0.575, 0.20, 0.40, 0.62])
    ax_time = fig.add_axes([0.10, 0.075, 0.80, 0.075])
    fig.patch.set_facecolor("white")

    norm_t = matplotlib.colors.Normalize(vmin=31.5, vmax=34.2)
    norm_d = matplotlib.colors.Normalize(vmin=0.0, vmax=9.5)

    path = os.path.join(OUT, "ct-water-column.gif")
    writer = PillowWriter(fps=8)
    half = n_frames // 2
    with writer.saving(fig, path, 100):
        for i in range(n_frames):
            if i < half:
                # 10:00 -> 20:00，第 half-1 帧恰好 20:00
                hour = 10.0 + 10.0 * (i / float(half - 1))
            else:
                # 20:00 -> 10:00，末帧恰好 10:00，与首帧无缝循环
                hour = 20.0 - 10.0 * ((i - (half - 1)) / float(half))
            vt = interp_series(hour, TEMP)
            vd = interp_series(hour, DO)

            for ax in (ax_t, ax_d):
                ax.clear()
                ax.set_xlim(0, 1)
                ax.set_ylim(2.20, -0.55)
                ax.set_xticks([])
                ax.set_yticks([])
                for s in ax.spines.values():
                    s.set_visible(False)

            draw_ct_column(ax_t, vt, TEMP_CMAP, norm_t, 1,
                           show_gradient=False, value_fs=10, depth_fs=7.5,
                           col_x0=0.34, col_x1=0.62, label_x=0.66)
            draw_ct_column(ax_d, vd, DO_CMAP, norm_d, 2,
                           show_gradient=False, value_fs=10, depth_fs=7.5,
                           col_x0=0.34, col_x1=0.62, label_x=0.66)
            ax_t.set_title(C("水温 TEMP（℃）"), fontsize=13,
                           fontweight="bold")
            ax_d.set_title("溶解氧 DO（mg/L）", fontsize=13,
                           fontweight="bold")

            fig.texts.clear()
            fig.text(0.5, 0.945, "同汾泾中游断面 · 水体 CT 昼夜回放",
                     ha="center", va="center", fontsize=16,
                     fontweight="bold", color="#0f3b57")
            fig.text(0.5, 0.885, fmt_hour(hour), ha="center", va="center",
                     fontsize=15, color="#b45309", fontweight="bold")
            fig.text(0.985, 0.945, "帧间线性插值演示", ha="right",
                     va="center", fontsize=9.5, color="#9ca3af")

            # 时间轴
            ax_time.clear()
            ax_time.set_xlim(9.4, 20.6)
            ax_time.set_ylim(0, 1)
            ax_time.axis("off")
            ax_time.plot([10, 20], [0.55, 0.55], color="#cbd5e1", lw=3,
                         zorder=1)
            for h in HOURS:
                ax_time.plot([h], [0.55], marker="o", ms=8,
                             mfc="#64748b", mec="white", mew=1.0, zorder=2)
                ax_time.text(h, 0.12, "%d时" % h, ha="center", va="center",
                             fontsize=9, color="#475569")
            ax_time.plot([hour], [0.55], marker="o", ms=13,
                         mfc="#dc2626", mec="white", mew=1.6, zorder=3)

            writer.grab_frame()

    save_normalized_gif(writer, path, 120)
    plt.close(fig)
    return path


# ----------------------------------------------------------------------------
# GIF 2：8月5日河流长廊 TN -> TP -> CODMn 轮播
# ----------------------------------------------------------------------------
GIF2_METRICS = [
    {"key": "TN", "name": "总氮 TN", "unit": "mg/L", "limit": 1.0,
     "denom": 2.3, "decimals": 2, "ref": True,
     "values": [1.84, 2.09, 0.78, 0.85]},
    {"key": "TP", "name": "总磷 TP", "unit": "mg/L", "limit": 0.2,
     "denom": 0.30, "decimals": 2, "ref": False,
     "values": [0.20, 0.20, 0.13, 0.09]},
    {"key": "CODMn", "name": "高锰酸盐指数 CODMn", "unit": "mg/L",
     "limit": 6.0, "denom": 7.0, "decimals": 2, "ref": False,
     "values": [5.84, 6.17, 5.04, 4.63]},
]


def ease_cos(p):
    return 0.5 - 0.5 * math.cos(math.pi * p)


def build_gif2_schedule():
    """返回 42 帧的 (metric_idx_a, metric_idx_b, blend_eased, dominant_idx)。"""
    sched = []
    # TN 保持 6 帧
    for _ in range(6):
        sched.append((0, 0, 0.0, 0))
    # TN -> TP 8 帧
    for f in range(8):
        p = ease_cos(f / 7.0)
        sched.append((0, 1, p, 0 if p < 0.5 else 1))
    # TP 保持 6 帧
    for _ in range(6):
        sched.append((1, 1, 0.0, 1))
    # TP -> CODMn 8 帧
    for f in range(8):
        p = ease_cos(f / 7.0)
        sched.append((1, 2, p, 1 if p < 0.5 else 2))
    # CODMn 保持 6 帧
    for _ in range(6):
        sched.append((2, 2, 0.0, 2))
    # CODMn -> TN 8 帧（循环回开头）
    for f in range(8):
        p = ease_cos(f / 7.0)
        sched.append((2, 0, p, 2 if p < 0.5 else 0))
    return sched


def make_river_nutrients_gif():
    fig = plt.figure(figsize=(9.6, 5.6), dpi=100)
    ax = fig.add_axes([0.02, 0.06, 0.96, 0.90])
    fig.patch.set_facecolor("white")
    path = os.path.join(OUT, "ct-river-nutrients.gif")

    xs = [1.15, 3.80, 6.45, 9.10]
    base_y = 1.75
    max_h = 3.85
    sched = build_gif2_schedule()

    writer = PillowWriter(fps=10)
    with writer.saving(fig, path, 100):
        for (ia, ib, blend, dom) in sched:
            ax.clear()
            ax.set_xlim(0, 11.6)
            ax.set_ylim(0, 8.7)
            ax.axis("off")

            ma = GIF2_METRICS[ia]
            mb = GIF2_METRICS[ib]
            md = GIF2_METRICS[dom]

            # 顶部指标名
            ax.text(0.35, 8.15, md["name"], ha="left", va="center",
                    fontsize=21, fontweight="bold", color="#0f3b57")
            ax.text(0.38, 7.55, "单位：%s" % md["unit"], ha="left",
                    va="center", fontsize=12.5, color="#4b6575")
            if md["key"] == "TN":
                ax.text(11.25, 8.05, "上游→下游 -59.3%", ha="right",
                        va="center", fontsize=15, fontweight="bold",
                        color="#0f766e",
                        bbox=dict(boxstyle="round,pad=0.32", fc="#ecfdf5",
                                  ec="#0f766e", lw=1.1))

            # 河流带
            ax.plot([0.45, 10.05], [1.30, 1.30], color="#67e8f9", lw=30,
                    solid_capstyle="round", alpha=0.55, zorder=1)
            ax.plot([0.55, 9.95], [1.30, 1.30], color="#0891b2", lw=16,
                    solid_capstyle="round", alpha=0.90, zorder=1)
            ax.plot(np.linspace(0.85, 9.65, 50), np.full(50, 1.30),
                    color="white", lw=1.6, ls=(0, (5, 5)), zorder=2)
            for xa in [2.7, 5.3, 7.9]:
                ax.annotate("", xy=(xa + 0.5, 1.30),
                            xytext=(xa - 0.05, 1.30),
                            arrowprops=dict(arrowstyle="-|>", color="white",
                                            lw=2.2), zorder=3)

            # 限值线（随指标过渡）
            lim_y_a = base_y + ma["limit"] / ma["denom"] * max_h
            lim_y_b = base_y + mb["limit"] / mb["denom"] * max_h
            lim_y = (1 - blend) * lim_y_a + blend * lim_y_b
            ax.plot([0.5, 9.95], [lim_y, lim_y], color="#1d4ed8",
                    lw=1.5, ls=(0, (6, 4)), zorder=2)
            lim_txt = "Ⅲ类 %.1f" % md["limit"]
            if md["ref"]:
                lim_txt += "（参考）"
            ax.text(10.02, lim_y, lim_txt, ha="left", va="center",
                    fontsize=9.8, color="#1d4ed8", zorder=6)

            # 柱（高度按归一化比例过渡，数值线性插值）
            for k, x in enumerate(xs):
                va = ma["values"][k]
                vb = mb["values"][k]
                vv = (1 - blend) * va + blend * vb
                ha_frac_a = va / ma["denom"]
                ha_frac_b = vb / mb["denom"]
                h = ((1 - blend) * ha_frac_a + blend * ha_frac_b) * max_h
                cat = AUG5_CAT[k]
                color = CAT_COLORS[cat]
                draw_3d_column(ax, x, base_y, 0.82, h, color,
                               dx=0.16, dy=0.12)
                ax.text(x + 0.08, base_y + h + 0.26,
                        ("%." + str(md["decimals"]) + "f") % vv,
                        ha="center", va="bottom", fontsize=12,
                        fontweight="bold", color="#111827", zorder=8,
                        bbox=dict(boxstyle="round,pad=0.15", fc="white",
                                  ec="none", alpha=0.82))
                if AUG5_SEC[k] == "三林塘港":
                    ax.text(x, 0.72, "三林塘港", ha="center", va="center",
                            fontsize=10.5, color="#111827")
                    ax.text(x, 0.38, "来水", ha="center", va="center",
                            fontsize=9, color="#6b7280")
                else:
                    ax.text(x, 0.60, AUG5_SEC[k], ha="center", va="center",
                            fontsize=11, color="#111827")

            ax.text(0.35, 0.10,
                    "流向为示意，无流速数据；NH\u2083-N 本轮未测；柱色为报告综合水质类别",
                    ha="left", va="center", fontsize=9.5, color="#6b7280")

            writer.grab_frame()

    save_normalized_gif(writer, path, 100)
    plt.close(fig)
    return path


def finalize_png(path, target_w, target_h, dpi=200):
    """高质量降采样到论文建议像素，并写入 dpi 元数据。"""
    from PIL import Image
    im = Image.open(path)
    if im.size != (target_w, target_h):
        im = im.convert("RGB").resize((target_w, target_h),
                                      Image.LANCZOS)
    im.save(path, dpi=(dpi, dpi))


# ----------------------------------------------------------------------------
# main
# ----------------------------------------------------------------------------
def main():
    paths = []
    paths.append(make_frames_figure("temp"))
    paths.append(make_frames_figure("do"))
    paths.append(make_river_gallery())
    paths.append(make_block_3d())
    paths.append(make_water_column_gif())
    paths.append(make_river_nutrients_gif())

    png_targets = {
        "fig-ct-temp-frames.png": (1600, 520),
        "fig-ct-do-frames.png": (1600, 520),
        "fig-ct-river-gallery.png": (1600, 1000),
        "fig-ct-block3d.png": (1800, 900),
    }
    for name, size in png_targets.items():
        finalize_png(os.path.join(OUT, name), size[0], size[1])

    for p in paths:
        print("WROTE", p, os.path.getsize(p))


if __name__ == "__main__":
    main()
