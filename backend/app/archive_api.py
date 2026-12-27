# -*- coding: utf-8 -*-
"""小河 CT 数字档案 + 可解释诊断官 API（青创赛冲刺新增）。"""
from typing import Dict

from fastapi import APIRouter
from pydantic import BaseModel, Field

from app.core import archive_data as A
from app.core.diagnosis import archive_diagnosis, compute_archive_stats, diagnose_values

router = APIRouter(prefix="/api/v1")


class DiagnoseRequest(BaseModel):
    values: Dict[str, float] = Field(default_factory=dict)


@router.get("/cases/tongfenjing/archive")
def tongfenjing_archive():
    return {
        "meta": A.ARCHIVE_META,
        "timeline": A.TIMELINE,
        "depths": A.DEPTHS,
        "ph_profiles": A.PH_PROFILES,
        "diurnal": {
            "times": A.DIURNAL_TIMES,
            "do": A.DO_CURVE,
            "temp": A.TEMP_CURVE,
        },
        "chem_rounds": A.CHEM_ROUNDS,
        "limitations": A.LIMITATIONS,
        "calibration_notes": A.CALIBRATION_NOTES,
        "sources": A.SOURCES,
        "stats": compute_archive_stats(),
        "findings": archive_diagnosis(),
    }


@router.post("/diagnose")
def diagnose(req: DiagnoseRequest):
    """What-if 模拟器：国标评价 + 确定性诊断规则（无 LLM 判定）。"""
    return diagnose_values(req.values)
