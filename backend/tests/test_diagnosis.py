# -*- coding: utf-8 -*-
"""小河 CT 档案数据完整性 + 诊断引擎测试（青创赛新增）。"""
from app.core import archive_data as A
from app.core.diagnosis import (
    archive_diagnosis,
    compute_archive_stats,
    diagnose_values,
)


# ---------------------------------------------------------------------------
# 档案数据完整性（数据必须与报告原文一一对应）
# ---------------------------------------------------------------------------
def test_ph_profiles_shape():
    assert len(A.PH_PROFILES) == 8
    for row in A.PH_PROFILES:
        assert len(row["values"]) == 4
        assert all(6.0 <= v <= 9.0 for v in row["values"])
        assert row["site"] in ("上游", "中游", "下游")


def test_diurnal_curves_shape():
    assert A.DIURNAL_TIMES == [10, 15, 17, 20]
    for curve in (A.DO_CURVE, A.TEMP_CURVE):
        assert len(curve) == 4  # 4 个深度
        for series in curve:
            assert len(series["values"]) == 4


def test_chem_rounds_match_report():
    r1, r2 = A.CHEM_ROUNDS
    assert [s["name"] for s in r1["sites"]] == ["上游", "中游", "下游"]
    assert [s["name"] for s in r2["sites"]] == ["三林塘港", "上游", "中游", "下游"]
    up2 = r2["sites"][1]
    assert up2["values"] == {"tp": 0.20, "tn": 2.09, "nh3n": None, "codmn": 6.17}
    assert up2["reported_grade"] == 6
    # 8/5 未测氨氮
    assert all(s["values"]["nh3n"] is None for s in r2["sites"])


def test_timeline_four_sessions():
    assert len(A.TIMELINE) == 4
    assert {t["date"] for t in A.TIMELINE} == {
        "2026-08-01", "2026-08-02", "2026-08-03", "2026-08-05"}


# ---------------------------------------------------------------------------
# 关键统计量（答辩数字必须能被复算）
# ---------------------------------------------------------------------------
def test_do_and_temp_stats():
    st = compute_archive_stats()
    assert st["do"]["surface_max"] == 9.14
    assert st["do"]["surface_min"] == 0.25
    assert st["do"]["surface_swing"] == 8.89
    assert st["do"]["night_column_20h"] == [0.25, 0.17, 0.14, 0.13]
    assert st["temp"]["max_gradient"] == 2.2
    assert st["temp"]["night_uniform_20h"] == [32.1, 32.1, 32.1, 32.1]
    assert st["ph"]["min"] == 6.96
    assert st["ph"]["max"] == 8.42
    assert st["ph"]["drop_0805_mid_surface_to_bottom"] == 1.36


def test_transect_reduction_rates():
    st = compute_archive_stats()
    r2 = st["transect"]["r2"]
    # 8/5 上游 -> 下游：TP 0.20->0.09 削减 55.0%；TN 2.09->0.85 削减 59.3%
    assert r2["tp"]["first_to_last_reduction_pct"] == 55.0
    assert r2["tn"]["first_to_last_reduction_pct"] == 59.3
    r1 = st["transect"]["r1"]
    assert r1["tp"]["first_to_last_reduction_pct"] == 68.0  # 0.25 -> 0.08


def test_inflow_compare():
    st = compute_archive_stats()
    cmp_ = st["inflow_compare_0805"]
    assert cmp_["tn"]["inflow"] == 1.84
    assert cmp_["tn"]["upstream"] == 2.09
    assert cmp_["tn"]["upstream_higher_vs_inflow_pct"] == 13.6


# ---------------------------------------------------------------------------
# 诊断卡
# ---------------------------------------------------------------------------
def test_archive_findings_six_cards_with_evidence():
    findings = archive_diagnosis()
    ids = [f["id"] for f in findings]
    assert ids == [
        "night_hypoxia", "thermal_mixing", "bottom_acid",
        "self_purification", "eutrophication_risk", "source_unresolved",
    ]
    for f in findings:
        assert f["conclusion"]
        assert f["evidence"], f"{f['id']} 必须带证据"
        assert f["basis"], f"{f['id']} 必须带依据/出处"


# ---------------------------------------------------------------------------
# What-if 诊断
# ---------------------------------------------------------------------------
def test_diagnose_upstream_0805_is_poor():
    out = diagnose_values({"tp": 0.20, "tn": 2.09, "codmn": 6.17})
    g = out["grade"]
    assert g["overall_grade"] == 6
    assert "tn" in g["deciding_factors"] or "tn" in g["worst_factors"]
    ids = [f["id"] for f in out["findings"]]
    assert "overall" in ids
    assert "indicator_tn" in ids


def test_diagnose_downstream_clean_no_warning_cards():
    out = diagnose_values({"tp": 0.08, "tn": 0.90, "nh3n": 0.28, "codmn": 4.14})
    assert out["grade"]["overall_grade"] == 3
    # Ⅲ 类不产生 indicator_* 警告卡
    assert not [f for f in out["findings"] if f["id"].startswith("indicator_")]


def test_diagnose_ph_boundary():
    out = diagnose_values({"ph": 5.2, "tn": 0.8})
    assert out["grade"]["overall_grade"] == 6
    assert any(f["id"] == "boundary_ph" for f in out["findings"])


def test_diagnose_empty():
    out = diagnose_values({})
    assert out["grade"]["error"] == "no_data"
    assert out["findings"] == []
