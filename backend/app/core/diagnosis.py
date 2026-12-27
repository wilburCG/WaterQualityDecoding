# -*- coding: utf-8 -*-
"""可解释水质诊断引擎（确定性规则，零 LLM 参与判定）。

两层能力：

1. ``archive_diagnosis()`` —— 基于同汾泾课题档案数据（昼夜曲线、pH 剖面、
   两轮化学指标）计算证据并生成"机理诊断卡"。每条结论都带：
   证据数据（含出处）、依据（国标/报告/文献）、行动建议。

2. ``diagnose_values(values)`` —— What-if 模拟器使用：对任意指标子集先跑
   GB 3838 评价引擎（``grading.grade_section``），再对异常指标生成规则化
   解释与建议。大模型只允许把这些结构化结论翻译成人话，不得自行下判定。
"""
from __future__ import annotations

from typing import Any, Dict, List, Optional

from app.core import archive_data as A
from app.core.grading import GRADE_LABELS, grade_section


def _pct(new: float, old: float) -> Optional[float]:
    if old in (None, 0):
        return None
    return round((old - new) / old * 100, 1)


def _curve_series(curve: List[Dict[str, Any]], depth_index: int) -> List[float]:
    return list(curve[depth_index]["values"])


def compute_archive_stats() -> Dict[str, Any]:
    """从档案原始序列计算关键统计量（诊断卡与前端数字芯片共用）。"""
    do_surface = _curve_series(A.DO_CURVE, 0)
    do_bottom = _curve_series(A.DO_CURVE, 3)
    t_surface = _curve_series(A.TEMP_CURVE, 0)
    t_bottom = _curve_series(A.TEMP_CURVE, 3)

    do_surf_max = max(do_surface)
    do_surf_min = min(do_surface)
    i_max = do_surface.index(do_surf_max)
    i_min = do_surface.index(do_surf_min)
    # 夜间 20:00（最后一个时刻）整柱 DO
    night_do = [s["values"][-1] for s in A.DO_CURVE]
    # 表底温差（逐时刻）
    gradients = [round(t_surface[i] - t_bottom[i], 2) for i in range(len(A.DIURNAL_TIMES))]

    all_ph = [v for row in A.PH_PROFILES for v in row["values"]]
    ph_min = min(all_ph)
    ph_max = max(all_ph)
    # 8/5 中游剖面（分层最明显的一场）
    profile_0805_mid = next(r for r in A.PH_PROFILES
                            if r["date"] == "2026-08-05" and r["site"] == "中游")
    ph_drop_0805_mid = round(profile_0805_mid["values"][0] - profile_0805_mid["values"][-1], 2)

    # 沿程削减率（按轮次，上游 -> 中游 -> 下游）
    transect: Dict[str, Any] = {}
    for rnd in A.CHEM_ROUNDS:
        sites = {s["name"]: s for s in rnd["sites"]}
        chain_names = ["上游", "中游", "下游"]
        chain = [sites[n] for n in chain_names if n in sites]
        rstat: Dict[str, Any] = {}
        for code in ("tp", "tn", "nh3n", "codmn"):
            vals = [(s["name"], s["values"].get(code)) for s in chain]
            vals = [(n, v) for n, v in vals if v is not None]
            if len(vals) >= 2:
                first_n, first_v = vals[0]
                last_n, last_v = vals[-1]
                rstat[code] = {
                    "chain": [{"site": n, "value": v} for n, v in vals],
                    "first_to_last_reduction_pct": _pct(last_v, first_v),
                }
        transect[rnd["id"]] = rstat

    # 8/5 上游 vs 新增来水三林塘港
    r2 = next(r for r in A.CHEM_ROUNDS if r["id"] == "r2")
    s_in = next(s for s in r2["sites"] if s["name"] == "三林塘港")
    s_up = next(s for s in r2["sites"] if s["name"] == "上游")
    inflow_compare = {}
    for code in ("tp", "tn", "codmn"):
        v_in, v_up = s_in["values"][code], s_up["values"][code]
        inflow_compare[code] = {
            "inflow": v_in, "upstream": v_up,
            "upstream_higher_vs_inflow_pct": (
                round((v_up - v_in) / v_in * 100, 1) if v_in else None),
        }

    return {
        "times": A.DIURNAL_TIMES,
        "do": {
            "surface": do_surface, "bottom": do_bottom,
            "surface_max": do_surf_max, "surface_max_at": A.DIURNAL_TIMES[i_max],
            "surface_min": do_surf_min, "surface_min_at": A.DIURNAL_TIMES[i_min],
            "surface_swing": round(do_surf_max - do_surf_min, 2),
            "night_column_20h": night_do,
            "bottom_max": max(do_bottom),
        },
        "temp": {
            "surface": t_surface, "bottom": t_bottom,
            "surface_bottom_gradient": gradients,
            "max_gradient": max(gradients),
            "max_gradient_at": A.DIURNAL_TIMES[gradients.index(max(gradients))],
            "night_uniform_20h": [s["values"][-1] for s in A.TEMP_CURVE],
        },
        "ph": {
            "min": ph_min, "max": ph_max,
            "drop_0805_mid_surface_to_bottom": ph_drop_0805_mid,
            "profile_0805_mid": profile_0805_mid["values"],
        },
        "transect": transect,
        "inflow_compare_0805": inflow_compare,
    }


def archive_diagnosis() -> List[Dict[str, Any]]:
    """基于课题档案数据的机理诊断卡（确定性规则）。"""
    st = compute_archive_stats()
    findings: List[Dict[str, Any]] = []

    # 1) 昼夜缺氧 + 夜间整柱混合
    do = st["do"]
    night_do_txt = " / ".join(str(v) for v in do["night_column_20h"])
    findings.append({
        "id": "night_hypoxia",
        "severity": "critical",
        "icon": "🌙",
        "title": "日落之后溶解氧崩塌，夜间整柱接近缺氧",
        "conclusion": (
            f"表层溶解氧从 {do['surface_max_at']} 时的 {do['surface_max']} mg/L 降至 "
            f"{do['surface_min_at']} 时的 {do['surface_min']} mg/L，昼夜极差约 "
            f"{do['surface_swing']} mg/L；20 时四个深度仅 {night_do_txt} mg/L，"
            "整个水柱在日落后处于低氧/厌氧边缘。底层（1.5 m）全天最高仅 "
            f"{do['bottom_max']} mg/L，长期处于低氧状态。"
        ),
        "evidence": [
            {"label": "表层 DO 峰值", "value": f"{do['surface_max']} mg/L（{do['surface_max_at']}:00）",
             "source": "报告图3"},
            {"label": "表层 DO 夜间值", "value": f"{do['surface_min']} mg/L（{do['surface_min_at']}:00）",
             "source": "报告图3"},
            {"label": "20:00 各深度 DO", "value": f"{do['night_column_20h']} mg/L",
             "source": "报告图3"},
        ],
        "basis": [
            "报告“溶解氧”小节：白天光合作用产氧使表层 DO 升高，日落后迅速下降；底层无法接受光照，溶解氧很低、处于厌氧环境。",
            "蒋丹哲. 河流中溶解氧的影响因素及在水质评价中的改进应用[J]. 地下水, 2024.",
        ],
        "advice": [
            "夏季清晨是 DO 最低时段，现场监测应优先覆盖清晨与日落后，避免只在白天采样而低估缺氧风险。",
            "可在上下游增设简易 DO 连续监测（便携仪/在线探头），验证缺氧是偶发还是周期性。",
        ],
    })

    # 2) 热分层与夜间破坏
    tp = st["temp"]
    findings.append({
        "id": "thermal_mixing",
        "severity": "warning",
        "icon": "🌡️",
        "title": "白天水温分层、夜间均温混合——“浑浊密码”的物理开关",
        "conclusion": (
            f"白天表层与 1.5 m 底层温差在 {tp['max_gradient_at']} 时达到 "
            f"{tp['max_gradient']}℃（报告表述为最大约 2℃），形成稳定的水温分层；"
            f"20 时四个深度水温均为 {tp['night_uniform_20h'][0]}℃，分层消失、"
            "上下水体充分混合。夜间混合使底层悬浮物与污染物随水上浮，是河水"
            "看起来突然变浑浊的重要机理。"
        ),
        "evidence": [
            {"label": "逐时刻表底温差", "value": f"{tp['surface_bottom_gradient']} ℃（10/15/17/20 时）",
             "source": "报告图4"},
            {"label": "20:00 各深度水温", "value": f"{tp['night_uniform_20h']} ℃",
             "source": "报告图4"},
        ],
        "basis": [
            "报告“水温”小节：白天地表水升温形成分层，夜间上下层水温接近、分层被破坏并混合，下层水上浮时携带底层悬浮物和污染物。",
            "刘壮, 魏峣, 陈强, 等. 釜溪河自贡城区段季节性低氧成因研究[J]. 中国环境监测, 2024.",
        ],
        "advice": [
            "解释浑浊现象时应同时记录采样时间（白天/夜间/清晨）与天气，否则同一点位不同时刻的观感差异难以比较。",
            "后续可增加流速、水位等水动力测量（报告已列为不足），定量评估混合强度。",
        ],
    })

    # 3) 底层酸化 / 厌氧分解
    ph = st["ph"]
    findings.append({
        "id": "bottom_acid",
        "severity": "warning",
        "icon": "🧪",
        "title": "pH 随水深降低，底层有机质厌氧分解产酸",
        "conclusion": (
            f"全部 pH 测定范围 {ph['min']}–{ph['max']}，均在 GB 3838 的 6–9 区间内；"
            f"但垂向上普遍呈现表层高、底层低：8 月 5 日中游从表层 {ph['profile_0805_mid'][0]} "
            f"降至 1.5 m 的 {ph['profile_0805_mid'][-1]}（落差 {ph['drop_0805_mid_surface_to_bottom']}），"
            f"全样本最低值 {ph['min']} 出现在 8 月 3 日中游 1.5 m 深处。"
            "这与底层弱光、厌氧、有机质分解产生酸类物质的机理吻合。"
        ),
        "evidence": [
            {"label": "pH 全样本范围", "value": f"{ph['min']} – {ph['max']}（国标 6–9）",
             "source": "报告表3"},
            {"label": "8/5 中游垂向 pH", "value": f"{ph['profile_0805_mid']}",
             "source": "报告表3"},
        ],
        "basis": [
            "报告“pH”小节：表层光合作用消耗 CO₂ 使 pH 偏高；水深增加、光合减弱、底层缺氧，有机质厌氧分解产生酸类物质使 pH 降低。",
            "刘雪晴, 郭劲松, 方芳. 深水热分层水库 pH 垂向分布及驱动机制[J]. 环境化学, 2023.",
        ],
        "advice": [
            "目前 pH 垂向数据较完整，但化学指标（TP/TN/CODmn）尚未分层采样，是报告自述的主要不足，可作为下一届课题的切入点。",
        ],
    })

    # 4) 沿程自净
    r2t = st["transect"]["r2"]
    r1t = st["transect"]["r1"]

    def _red(rstat: Dict[str, Any], code: str) -> Optional[float]:
        return rstat.get(code, {}).get("first_to_last_reduction_pct")

    findings.append({
        "id": "self_purification",
        "severity": "good",
        "icon": "💧",
        "title": "上游差、下游稳：约 2 公里河段表现出明显自净能力",
        "conclusion": (
            "8 月 5 日一轮中，上游到下游总磷下降约 "
            f"{_red(r2t, 'tp')}%、总氮下降约 {_red(r2t, 'tn')}%、高锰酸盐指数下降约 "
            f"{_red(r2t, 'codmn')}%；8 月 2 日一轮总磷下降约 {_red(r1t, 'tp')}%、"
            f"总氮下降约 {_red(r1t, 'tn')}%。下游在两次采样中均稳定为 Ⅲ 类，"
            "与报告“河流自净清除氮磷与有机物”的结论一致。"
        ),
        "evidence": [
            {"label": "8/5 沿程 TP", "value": "0.20 → 0.13 → 0.09 mg/L", "source": "报告表格2"},
            {"label": "8/5 沿程 TN", "value": "2.09 → 0.78 → 0.85 mg/L", "source": "报告表格2"},
            {"label": "8/2 沿程 TP", "value": "0.25 → 0.16 → 0.08 mg/L", "source": "报告表格1"},
        ],
        "basis": [
            "报告“小结”第 3 条：上游水质在 Ⅳ–劣Ⅴ 间波动，下游监测期间一直稳定 Ⅲ 类，说明河流通过自净能力清除主要污染物质。",
        ],
        "advice": [
            "两轮采样间隔仅 3 天且均在夏季高温期，自净速率的稳定性还需不同季节、更多场次验证。",
            "中下游虽暂时稳定，建议按报告建议每季度跟踪监测 1 次，防止反弹。",
        ],
    })

    # 5) 富营养化风险
    findings.append({
        "id": "eutrophication_risk",
        "severity": "warning",
        "icon": "🦠",
        "title": "氮磷偏高 + 高温光照：藻类滋生与发绿异味的启发式风险提示",
        "conclusion": (
            "上游两轮总磷为 0.25 / 0.20 mg/L、总氮为 1.73 / 2.09 mg/L，叠加夏季高温"
            "强光照，具备藻类快速繁殖的营养条件；报告记录了河水发绿、异味以及水样"
            "暴晒后长藻的观察实验。藻类死亡残体累积、腐烂耗氧，又会加剧底层缺氧，"
            "与前述昼夜 DO 崩塌形成相互强化的循环。"
        ),
        "evidence": [
            {"label": "上游 TP（两轮）", "value": "0.25 / 0.20 mg/L", "source": "报告表格1、2"},
            {"label": "上游 TN（两轮）", "value": "1.73 / 2.09 mg/L", "source": "报告表格1、2"},
            {"label": "现场现象", "value": "发绿、异味；暴晒水样长藻实验", "source": "报告科普展示模型章节"},
        ],
        "basis": [
            "报告“小结”第 2 条：总磷、总氮是水体营养指标，含量高容易滋生藻类；藻类死亡后残体累积腐烂，水体发臭。",
            "本卡为基于营养盐水平与现场现象的启发式风险提示，不是藻类生物量或水华预测模型。",
        ],
        "advice": [
            "上游河段建议排查沿岸生活污水、地表径流与底泥释放来源，并利用植被缓冲带、生态浮岛与水生植物吸收氮磷（报告治理建议）。",
            "可增加叶绿素 a / 透明度指标，把“发绿”从感官描述升级为可量化指标。",
        ],
    })

    # 6) 上游来源未锁定
    ic = st["inflow_compare_0805"]
    findings.append({
        "id": "source_unresolved",
        "severity": "info",
        "icon": "🔎",
        "title": "新增来水断面：尚不能证明上游污染来自三林塘港",
        "conclusion": (
            f"8 月 5 日同步监测中，三林塘港（上游来水）TN {ic['tn']['inflow']}、"
            f"TP {ic['tp']['inflow']}、CODMn {ic['codmn']['inflow']} mg/L；同汾泾上游断面为 "
            f"{ic['tn']['upstream']} / {ic['tp']['upstream']} / {ic['codmn']['upstream']} mg/L，"
            "TN 与 CODMn 反而略高于来水。现有一次同步数据无法区分污染来自来水输入、"
            "本河段沿岸排放还是底泥内源释放。"
        ),
        "evidence": [
            {"label": "TN：来水 vs 上游", "value": f"{ic['tn']['inflow']} vs {ic['tn']['upstream']} mg/L",
             "source": "报告表格2"},
            {"label": "CODMn：来水 vs 上游", "value": f"{ic['codmn']['inflow']} vs {ic['codmn']['upstream']} mg/L",
             "source": "报告表格2"},
        ],
        "basis": ["报告“结论和展望”不足第 4 条：现有证据无法证实上游水质差与上游来水存在关联。"],
        "advice": [
            "在来水闸口与上游断面开展雨天/晴天、汛期/非汛期同步加密监测，并排查沿线排口，才具备溯源判断条件。",
        ],
    })

    return findings


# ---------------------------------------------------------------------------
# What-if：任意指标 -> GB3838 评价 + 规则化诊断
# ---------------------------------------------------------------------------
INDICATOR_GUIDE: Dict[str, Dict[str, Any]] = {
    "ph": {
        "problem": "pH 超出 GB 3838 的 6–9 范围，属于边界指标异常，提示水体可能受到酸性/碱性污染或强烈生物活动影响。",
        "advice": ["复核仪器校准与采样容器污染；结合 DO、藻类与周边排口排查原因。"],
    },
    "do": {
        "problem": "溶解氧偏低：低于 Ⅴ 类下限 2 mg/L 时水体处于严重缺氧状态，有机物厌氧分解并释放异味气体，水生生物难以生存。",
        "advice": ["优先在清晨/夜间复测（DO 日变化大）；排查有机污染与底泥释放；必要时采取曝气/生态修复。"],
    },
    "codmn": {
        "problem": "高锰酸盐指数偏高，反映水中可被氧化的有机物/还原性污染物较多，通常与生活污水、径流携入的腐殖质和藻类残体有关。",
        "advice": ["排查沿岸排口与雨后径流；与氨氮、TP/TN 联合判断污染来源。"],
    },
    "nh3n": {
        "problem": "氨氮偏高，提示新近的含氮污染输入（生活污水、尿液、垃圾渗滤液、农业径流等），高浓度氨氮对鱼类有毒性并加速耗氧。",
        "advice": ["排查近期是否有污水直排/溢流；加密监测并追溯排口。"],
    },
    "tp": {
        "problem": "总磷偏高（河流 Ⅲ 类限值 0.2 mg/L）：磷是富营养化的关键限制因子，持续偏高易诱发藻类繁殖、发绿与缺氧。",
        "advice": ["排查含磷洗涤剂污水、地表径流与底泥释放；沿岸建设植被缓冲带。"],
    },
    "tn": {
        "problem": "总氮偏高：报告按 TN 对该断面定类；需注意 GB 3838 总氮限值主要针对湖库，河流评价口径应与其他河流指标并列说明。",
        "advice": ["排查生活污水与农业径流；若评价对象为河流，建议同时以氨氮等河流指标作为判定依据。"],
    },
}


def serialize_grade(result) -> Dict[str, Any]:
    return {
        "overall_grade": result.overall_grade,
        "overall_label": result.overall_label,
        "deciding_factors": result.deciding_factors,
        "worst_factors": result.worst_factors,
        "unknown_indicators": result.unknown_indicators,
        "boundary_non_compliant": result.non_compliant_boundary,
        "error": result.error,
        "items": {
            code: {
                "code": code,
                "name": it.name,
                "value": it.value,
                "unit": it.unit,
                "grade": it.grade,
                "compliant": it.compliant,
                "limit_value": it.limit_value,
                "exceed_ratio": it.exceed_ratio,
            }
            for code, it in result.items.items()
        },
    }


def diagnose_values(values: Dict[str, float]) -> Dict[str, Any]:
    """对用户输入的任意指标集合给出评价 + 规则诊断（What-if 模拟器）。"""
    clean = {k: float(v) for k, v in values.items()
             if v is not None and v != "" and _is_number(v)}
    grade_result = grade_section(clean)
    grade = serialize_grade(grade_result)

    findings: List[Dict[str, Any]] = []
    if grade_result.error == "no_data":
        return {"grade": grade, "findings": []}

    # 边界指标（pH）
    for code in grade_result.non_compliant_boundary:
        guide = INDICATOR_GUIDE.get(code, {})
        findings.append({
            "id": f"boundary_{code}", "severity": "critical", "icon": "⚠️",
            "title": f"{code.upper()} 超出国标边界",
            "conclusion": guide.get("problem", "该指标超出 GB 3838 边界要求。"),
            "evidence": [{"label": "输入值", "value": f"{clean.get(code)}", "source": "What-if 输入"}],
            "basis": ["GB 3838-2002《地表水环境质量标准》pH 6–9。"],
            "advice": guide.get("advice", []),
        })

    # 超标/较差指标（Ⅳ 类及以下才出诊断卡，避免 Ⅰ-Ⅲ 类刷屏）
    for code, item in grade_result.items.items():
        if item.grade is None or item.grade < 4:
            continue
        guide = INDICATOR_GUIDE.get(code, {})
        limit_txt = f"{item.limit_value} {item.unit}".strip()
        ratio_txt = ""
        if item.exceed_ratio:
            ratio_txt = f"，为 Ⅴ 类限值的 {item.exceed_ratio:.2f} 倍"
        findings.append({
            "id": f"indicator_{code}",
            "severity": "critical" if item.grade == 6 else "warning",
            "icon": "🔬",
            "title": f"{item.name}（{code.upper()}）：{GRADE_LABELS.get(item.grade, '')} 类水平",
            "conclusion": (
                f"输入值 {item.value} {item.unit}，对应 {GRADE_LABELS.get(item.grade, '')} 类"
                f"（参考限值 {limit_txt}{ratio_txt}）。{guide.get('problem', '')}"
            ),
            "evidence": [{
                "label": "输入 / 限值",
                "value": f"{item.value} {item.unit} / {limit_txt}",
                "source": "GB 3838-2002 河流标准",
            }],
            "basis": ["判定由确定性规则引擎生成，大模型不参与判定。"],
            "advice": guide.get("advice", []),
        })

    # 总结卡
    if grade_result.overall_grade is not None:
        g = grade_result.overall_grade
        if g <= 3:
            sev, icon, headline = "good", "✅", f"综合评价：{GRADE_LABELS[g]} 类（达到 Ⅲ 类管理目标）"
            conclusion = "在当前输入指标下，断面综合类别为 " + GRADE_LABELS[g] + " 类；注意这仅代表所输入指标与瞬时状态。"
        elif g <= 5:
            sev, icon, headline = "warning", "⚠️", f"综合评价：{GRADE_LABELS[g]} 类（未达 Ⅲ 类管理目标）"
            factors = "、".join(grade_result.deciding_factors or grade_result.worst_factors)
            conclusion = f"最差指标决定综合类别为 {GRADE_LABELS[g]} 类，定类/最差因子：{factors}。"
        elif grade_result.non_compliant_boundary:
            sev, icon, headline = "critical", "🚨", "综合评价：劣 Ⅴ 类（边界指标异常）"
            conclusion = "pH 等边界指标突破 GB 3838 的 6–9 要求，需要优先复核仪器校准、采样污染与周边排放。"
        else:
            sev, icon, headline = "critical", "🚨", "综合评价：劣 Ⅴ 类（指标超过 Ⅴ 类限值）"
            conclusion = "至少一项指标超过 Ⅴ 类限值，水体污染风险高，需要结合现场复核、加密监测与溯源排查。"
        findings.insert(0, {
            "id": "overall", "severity": sev, "icon": icon, "title": headline,
            "conclusion": conclusion,
            "evidence": [{"label": "评价指标数", "value": f"{len(grade_result.items)} 项",
                          "source": "What-if 输入"}],
            "basis": ["GB 3838-2002 河流标准；综合类别取各指标最差档（一票否决）。"],
            "advice": [],
        })

    return {"grade": grade, "findings": findings}


def _is_number(v: Any) -> bool:
    try:
        float(v)
        return True
    except (TypeError, ValueError):
        return False
