# -*- coding: utf-8 -*-
"""把 2026-12-31「CT 动态影像」增强内容合并进最新版课题报告。

输入：assets/river-report-20261009-latest.docx（Wilbur 回传的最新报告）
输出：docs/report-20261227/给小河照个CT-课题报告-20261231-CT影像增强版.docx

与 20261227 APP 增强版的区别：
- 删除与报告图 3/图 4 重复的网页折线截图作为主图，替换为「水体 CT 切片」
  四关键帧拼图（水温/溶解氧）、2.5D 河流长廊氮磷影像、CT 概念主视觉；
- 图编号顺延为图 7–图 15；
- 明确说明应用内为可播放/可交互动画，论文用关键帧拼图表达。
"""
import os
from docx import Document
from docx.shared import Pt, Inches, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml.ns import qn
from docx.oxml import OxmlElement

ROOT = "/root/.openclaw/workspace/projects/water-quality-decoding"
SRC = os.path.join(ROOT, "assets", "river-report-20261009-latest.docx")
FIG = os.path.join(ROOT, "docs", "report-20261227", "figures")
OUTDIR = os.path.join(ROOT, "docs", "report-20261227")
OUT = os.path.join(OUTDIR, "给小河照个CT-课题报告-20261231-CT影像增强版.docx")

os.makedirs(OUTDIR, exist_ok=True)
doc = Document(SRC)


def style_run(run, name="宋体", size=12, bold=False, color=None):
    run.font.name = name
    rpr = run._element.get_or_add_rPr()
    rfonts = rpr.find(qn("w:rFonts"))
    if rfonts is None:
        rfonts = OxmlElement("w:rFonts")
        rpr.append(rfonts)
    rfonts.set(qn("w:eastAsia"), name)
    rfonts.set(qn("w:ascii"), name)
    rfonts.set(qn("w:hAnsi"), name)
    run.font.size = Pt(size)
    run.bold = bold
    if color:
        run.font.color.rgb = RGBColor(*color)


def set_first_line_indent_chars(p, chars=200):
    pPr = p._p.get_or_add_pPr()
    ind = pPr.find(qn("w:ind"))
    if ind is None:
        ind = OxmlElement("w:ind")
        pPr.append(ind)
    ind.set(qn("w:firstLineChars"), str(chars))
    ind.set(qn("w:firstLine"), "480")


def find_para(pred):
    for p in doc.paragraphs:
        if pred(p.text.strip()):
            return p
    raise RuntimeError("anchor paragraph not found")


anchor = find_para(lambda t: t.replace(" ", "") == "结论和展望")
limit_anchor = find_para(lambda t: t.startswith("在整理课题资料的过程中也意识到"))
func_para = find_para(lambda t: "整个程序的主要功能包括" in t)


class Inserter:
    """所有新段落依次插入到同一个锚点之前，保持调用顺序。"""
    def __init__(self, a):
        self.a = a

    def body(self, text, indent=True):
        p = self.a.insert_paragraph_before()
        if indent:
            set_first_line_indent_chars(p)
        r = p.add_run(text)
        style_run(r, "宋体", 12)
        p.paragraph_format.line_spacing = 1.5
        p.paragraph_format.space_after = Pt(4)
        return p

    def heading(self, text):
        p = self.a.insert_paragraph_before()
        p.paragraph_format.space_before = Pt(10)
        p.paragraph_format.space_after = Pt(4)
        r = p.add_run(text)
        style_run(r, "黑体", 13, bold=True, color=(0x0B, 0x3D, 0x66))
        return p

    def caption(self, text):
        p = self.a.insert_paragraph_before()
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        p.paragraph_format.space_before = Pt(2)
        p.paragraph_format.space_after = Pt(8)
        r = p.add_run(text)
        style_run(r, "宋体", 10.5)
        return p

    def image(self, name, width=6.3):
        path = os.path.join(FIG, name)
        if not os.path.exists(path):
            raise RuntimeError("missing figure: " + path)
        p = self.a.insert_paragraph_before()
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        p.paragraph_format.space_before = Pt(6)
        run = p.add_run()
        run.add_picture(path, width=Inches(width))
        return p


ins = Inserter(anchor)

# ---------- 对原 APP 功能清单做一句补充 ----------
r = func_para.add_run(
    "2026 年 12 月又新增“小河 CT 数字档案”、可解释“诊断官”、What-if 水质诊断模拟实验室，"
    "并于 12 月 31 日把档案中的昼夜与沿程结果升级为可播放的“CT 动态影像馆”，详见下文。"
)
style_run(r, "宋体", 12)

# ---------- 新增章节 ----------
ins.heading("应用程序深化：小河 CT 数字档案、CT 动态影像馆与可解释诊断官（2026 年 12 月更新）")
ins.body(
    "在准备上海市青少年科技创新大赛的过程中，我们在“水质解码器”应用原有报告解码、众包地图、"
    "知识问答、报告自动抽取和订阅预警等功能的基础上，进一步把本课题 8 月 1 日至 5 日获得的全部"
    "现场与实验室数据进行结构化整理和可视化重建，完成“小河 CT 数字档案”、可解释“诊断官”、"
    "What-if 水质诊断模拟实验室和“CT 动态影像馆”。新增模块不改变课题原始数据：所有影像与图表均"
    "依据报告中的表格和 Word 原生图表数据 1:1 重建；水质类别与机理诊断全部由确定性规则和 "
    "GB 3838-2002 限值计算完成，大模型只负责把结构化结论改写为通俗表达，不参与任何判定，"
    "保证结果可复现、可审计。"
)

ins.heading("1. 小河 CT 数字档案与 CT 动态影像馆：把课题数据变成可交互的“体检影像”")
ins.body(
    "数字档案按“时间—断面—深度”三个维度组织数据。为避免应用部分只是把报告里的曲线图换一种工具"
    "重复绘制，我们在 2026 年 12 月 31 日把核心结果重构为两类动态影像，形成“概念影像—时间线—"
    "垂向切片—剖面—沿程长廊”的完整数字档案表达。（1）CT 概念影像（图 7）以 2.5D 块体把河段平面、"
    "水深剖面与各断面氮柱组合为“时间×断面×深度”的整体影像；（2）四场监测“破案时间线”（图 8）"
    "对应报告表 2 的采样与现场监测安排；（3）“水体 CT 切片剧场”（图 9、图 10）把报告图 3、图 4 "
    "同一批数据重构为随时间播放的彩色水体切片：柱体颜色表示水温或溶解氧高低，四个实测深度布置"
    "传感器读数，并用虚线标出梯度最大的水层；应用中可播放、暂停、拖动时间轴或直接点选 10、15、"
    "17、20 时四个实测时刻，帧间与深度间的线性插值仅用于呈现连续过程，页面明确标注“非逐时连续"
    "监测”，论文则以四个关键帧拼图呈现；（4）pH 垂向剖面图（图 11）完整录入报告表 3 的 8 行测定"
    "结果，以不同颜色区分日期、实线与虚线区分中游和上、下游；（5）沿程化学指标交互图（图 12）"
    "可在 8 月 2 日（3 个断面）与 8 月 5 日（4 个断面，含新增来水三林塘港）两轮数据之间切换，"
    "并可切换总磷、总氮、氨氮和高锰酸盐指数，图中叠加 GB 3838-2002 不同类别限值虚线。"
)
ins.body(
    "新增的“河流长廊剧场”（图 13）是另一类动态影像：把两轮沿程氮、磷结果做成 2.5D 立体柱，"
    "沿“来水三林塘港—上游—中游—下游”的河流方向依次排列，柱高随指标数值生长、柱色对应报告综合"
    "水质类别，指标在总氮、总磷和高锰酸盐指数之间自动轮播，并直接标注“上游→下游”的削减率以及"
    "来水与上游的对比。需要说明的是，课题缺少流速、水位等水动力数据，因此河流形态与流向仅为示意，"
    "动画不对流速做任何编码；溶解氧只有中游断面的垂向昼夜数据，在“水体 CT 切片剧场”中呈现，"
    "不虚构上游、下游的溶解氧沿程数据。与报告图 3、图 4、表格 1、表格 2 同源的精确折线图和柱状图"
    "仍完整保留在网页折叠面板中，供答辩核对与审计。"
)

ins.image("fig-print-block.png", 6.5)
ins.caption("图 7  “时间×断面×深度”同汾泾数字档案 CT 概念影像（数据可视化示意，非实测三维地形）")
ins.image("fig-timeline.png", 6.3)
ins.caption("图 8  “小河 CT 数字档案”中的四场监测时间线（应用截图，数据源自报告表 2）")
ins.image("fig-print-temp.png", 5.7)
ins.caption("图 9  水体 CT 切片·水温四时刻关键帧（应用内为可播放动画；数据源自报告图 4）")
ins.image("fig-print-do.png", 5.7)
ins.caption("图 10  水体 CT 切片·溶解氧四时刻关键帧，可见 20 时整柱趋近缺氧（应用内为可播放动画；数据源自报告图 3）")
ins.image("fig-ph.png", 6.3)
ins.caption("图 11  pH 随水深变化剖面交互图（数据源自报告表 3）")
ins.image("fig-chem.png", 6.3)
ins.caption("图 12  沿程总氮柱状图与 GB 3838-2002 限值线（8 月 5 日，应用截图）")
ins.image("fig-print-river.png", 5.9)
ins.caption("图 13  河流长廊影像：8 月 2 日与 8 月 5 日总氮、总磷沿程关键帧（应用内为可轮播 2.5D 动画）")

ins.body(
    "从影像与重建后的图表可以直接读出课题的关键证据：表层溶解氧从 17 时的 9.14 mg/L 降至 20 时的 "
    "0.25 mg/L，昼夜极差约 8.89 mg/L，20 时四个深度的溶解氧仅为 0.25、0.17、0.14、0.13 mg/L，"
    "在切片动画中表现为整柱由蓝绿转为红色的“缺氧影像”；水温在 17 时表底温差最大为 2.2℃，切片呈现"
    "清晰的“上暖下凉”分层色带，而 20 时四个深度均为 32.1℃，色带完全均一，说明夜间分层消失、上下"
    "水体充分混合；pH 范围为 6.96～8.42，均在国标 6～9 区间内，但 8 月 5 日中游从表层 8.42 降至 "
    "1.5 m 深处的 7.06，垂向差异明显。沿程方向上，8 月 5 日总氮从上游 2.09 mg/L 降至下游 "
    "0.85 mg/L（削减约 59.3%），总磷从 0.20 降至 0.09 mg/L（削减 55.0%）；8 月 2 日总氮、总磷"
    "上游到下游分别削减约 48.0% 和 68.0%，在河流长廊中可以直观看到立体柱逐段降低。交互页面使答辩"
    "时可以按照“概念影像—时间线—垂向切片—深度剖面—沿程长廊”的顺序逐层下钻，就像医生查看 CT 切片"
    "一样查看小河的“体检影像”；配套的动画 GIF 可直接插入答辩 PPT 循环播放。"
)

ins.heading("2. 可解释“诊断官”与 What-if 模拟实验室")
ins.body(
    "在水质评价引擎（回答“几类水”）之外，我们新增了确定性诊断规则层，把报告“结果和讨论”中的"
    "机理分析固化为六张“数据证据—机理结论—依据出处—行动建议”诊断卡（图 14），分别是：日落之后"
    "溶解氧崩塌与夜间整柱缺氧、白天热分层与夜间均温混合、底层 pH 降低指示厌氧分解产酸、沿程氮磷"
    "下降反映河流自净能力、氮磷偏高叠加高温光照的富营养化风险提示，以及新增来水断面尚不能锁定"
    "上游污染源。每张卡片都列出参与计算的原始数值、对应的报告图表或参考文献（文献 [1]～[3]），"
    "并给出后续监测或治理建议。其中富营养化部分明确标注为“基于营养盐水平与现场现象的启发式风险"
    "提示，不是藻类生物量或水华预测模型”，避免对数据做过度解读。"
)
ins.image("fig-diagFirstRow.png", 6.3)
ins.caption("图 14  可解释“诊断官”诊断卡示例：数据证据、依据出处与建议三段式结构")
ins.body(
    "What-if 模拟实验室（图 15）允许在网页中修改任意一项指标，系统立即调用 GB 3838 规则引擎重新"
    "计算水质类别，并由诊断规则生成对应的解释卡片。页面内置“8/5 上游（劣Ⅴ）”“8/2 上游（Ⅴ）”"
    "“8/5 下游（Ⅲ）”三组真实数据预设，答辩时可现场演示“如果上游总氮从 2.09 mg/L 降到 "
    "1.0 mg/L，水质类别和诊断结论会怎样变化”。该模块的判定过程没有大模型参与，从机制上避免了"
    "通用 AI 问答可能出现的数值错误和“幻觉”。"
)
ins.image("fig-whatif-crop.png", 5.4)
ins.caption("图 15  What-if 模拟实验室对 8 月 5 日上游真实数据的实时诊断（应用截图）")
ins.body(
    "为保证规则正确，我们为档案数据和诊断引擎新增了 12 项自动化单元测试，覆盖数据转录完整性、"
    "关键统计量复算（如溶解氧昼夜极差 8.89、最大表底温差 2.2℃、沿程削减率、来水与上游对比）、"
    "诊断卡结构以及 What-if 典型场景；应用全部 50 项自动化测试均通过。评价引擎此前已使用课题"
    "报告 7 行化学数据完成回测，水质类别与定类因子与报告逐行一致。"
)

ins.heading("3. 科学性与规范性设计")
ins.body(
    "（1）口径修正与标准适用。针对早期展板“总磷平均超标 1.1 倍、总氮平均超标 1.9 倍”可能被理解"
    "为“超出限值 1.1/1.9 倍”的歧义，报告 2026-10-09 版已修正为“总磷平均超标 0.1 倍、总氮平均"
    "超标 0.9 倍”，即实测均值约为限值的 1.1 倍和 1.9 倍，超出部分分别约为限值的 10% 和 90%；"
    "应用在“口径修正与标准适用说明”专区完整保留这一研究迭代过程。同时说明 GB 3838-2002 中总氮"
    "限值主要针对湖泊、水库，河流综合评价以 pH、溶解氧、高锰酸盐指数、氨氮、总磷等河流指标为准；"
    "总磷河流 Ⅲ 类限值为 0.2 mg/L（湖库为 0.05 mg/L），同一数值在不同水体类型下类别不同。应用对"
    "“报告原判定（按总氮定类）”和“规则引擎按河流限值给出的参考判定”并列展示，不混用两套口径。"
)
ins.body(
    "（2）研究局限与科学诚信。应用设置“研究局限与下一步”专区，完整呈现报告自述的四项不足：采样"
    "仅代表瞬时水质状况、缺乏流速水位等水动力数据、未开展化学指标垂向采样、上游污染源与来水的"
    "关联尚未锁定。动态影像同样遵守这些边界：插值帧明确标注为可视化演示，河流形态为示意，不虚构"
    "未测断面与未测指标。系统内用于功能演示的官方对照数据均明确标注为演示数据；众包数据执行先审"
    "后发，并显著标注“公民科学分享，非官方监测结论”；涉及未成年人的报告原件不进入公开代码仓库。"
)
ins.body(
    "（3）可追溯与可持续。应用代码在 GitHub 开源（github.com/wilburCG/WaterQualityDecoding），"
    "知识问答采用检索增强生成（RAG）并强制标注出处，检测报告上传解析采用“机器识别 + 人工核对”"
    "流程。至此，本课题形成“课题报告—科普展示模型—数字工具—公众参与”的完整成果链。"
)

# ---------- 在“结论和展望”的创新点列表追加第 4 点 ----------
p4 = limit_anchor.insert_paragraph_before()
set_first_line_indent_chars(p4)
p4.paragraph_format.line_spacing = 1.5
r4 = p4.add_run(
    "4、自主开发的“水质解码器”应用新增“小河 CT 数字档案”、CT 动态影像馆与可解释诊断引擎：将课题"
    "“时间—断面—深度”多维实测数据转化为可播放、可交互、可溯源的 CT 切片与河流长廊影像；水质类别"
    "与机理诊断全部由国标规则和确定性规则生成并配套自动化测试，大模型仅承担通俗表达，知识问答"
    "强制标注出处，形成“规则判定可复现、AI 表达可理解”的可信 AI 应用范式，并通过众包地图与订阅"
    "预警支持公众持续参与家门口小微水体的保护与监督。"
)
style_run(r4, "宋体", 12)

doc.save(OUT)
print("SAVED", OUT)
print("paragraphs:", len(doc.paragraphs))
