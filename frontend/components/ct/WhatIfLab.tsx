"use client";

import { useEffect, useState } from "react";
import DiagnosisCards, { Finding } from "./DiagnosisCards";

type Grade = {
  overall_grade: number | null;
  overall_label: string | null;
  deciding_factors: string[];
  worst_factors: string[];
  error: string | null;
};
type Resp = { grade: Grade; findings: Finding[] };

const FIELDS: { code: string; label: string; unit: string; hint: string }[] = [
  { code: "ph", label: "pH", unit: "", hint: "6–9" },
  { code: "do", label: "溶解氧 DO", unit: "mg/L", hint: "≥5 为Ⅲ类" },
  { code: "codmn", label: "高锰酸盐指数", unit: "mg/L", hint: "≤6 为Ⅲ类" },
  { code: "nh3n", label: "氨氮 NH₃-N", unit: "mg/L", hint: "≤1 为Ⅲ类" },
  { code: "tp", label: "总磷 TP", unit: "mg/L", hint: "河流≤0.2 为Ⅲ类" },
  { code: "tn", label: "总氮 TN", unit: "mg/L", hint: "湖库口径，仅供参考" },
];

const PRESETS: { name: string; values: Record<string, string> }[] = [
  { name: "8/5 上游（劣Ⅴ）", values: { tp: "0.20", tn: "2.09", codmn: "6.17" } },
  { name: "8/2 上游（Ⅴ）", values: { tp: "0.25", tn: "1.73", nh3n: "0.47", codmn: "4.61" } },
  { name: "8/5 下游（Ⅲ）", values: { tp: "0.09", tn: "0.85", codmn: "4.63" } },
];

const GRADE_BG: Record<number, string> = {
  1: "#2563eb", 2: "#0891b2", 3: "#16a34a", 4: "#ca8a04", 5: "#ea580c", 6: "#dc2626",
};

export default function WhatIfLab() {
  const [vals, setVals] = useState<Record<string, string>>({ tp: "0.20", tn: "2.09", codmn: "6.17" });
  const [resp, setResp] = useState<Resp | null>(null);
  const [loading, setLoading] = useState(false);
  const [err, setErr] = useState<string | null>(null);

  const runDiagnosis = async (input: Record<string, string>) => {
    setLoading(true);
    setErr(null);
    try {
      const values: Record<string, number> = {};
      for (const f of FIELDS) {
        const raw = input[f.code]?.trim();
        if (raw) {
          const n = Number(raw);
          if (Number.isFinite(n)) values[f.code] = n;
        }
      }
      const res = await fetch("/api/v1/diagnose", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ values }),
      });
      if (!res.ok) throw new Error(`服务异常 ${res.status}`);
      setResp(await res.json());
    } catch (e) {
      setErr(e instanceof Error ? e.message : "诊断失败");
    } finally {
      setLoading(false);
    }
  };

  const submit = () => runDiagnosis(vals);

  // 答辩/报告演示直链：/ct?demo=1 自动用 8/5 上游真实数据跑一次诊断
  useEffect(() => {
    if (typeof window !== "undefined" && new URLSearchParams(window.location.search).get("demo") === "1") {
      runDiagnosis({ tp: "0.20", tn: "2.09", codmn: "6.17" });
    }
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);

  return (
    <div id="whatif" className="scroll-mt-20 rounded-3xl border border-brand/20 bg-gradient-to-b from-brand-light/40 to-white p-5 sm:p-7">
      <div className="flex flex-wrap items-center gap-2">
        <h2 className="text-lg font-bold text-slate-800"> What-if 水质诊断模拟实验室</h2>
        <span className="rounded-full bg-brand px-2.5 py-0.5 text-[11px] font-semibold text-white">
          规则引擎实时判定 · AI 不参与下结论
        </span>
      </div>
      <p className="mt-2 text-[13px] leading-6 text-slate-600">
        修改任一指标（也可直接套用真实采样预设），系统立即依据 GB 3838-2002 重算水质类别，
        并由确定性诊断规则生成证据化解释。答辩现场可用来演示"如果上游治理后 TN 下降，结论会怎样变化"。
      </p>

      <div className="mt-4 flex flex-wrap gap-2">
        {PRESETS.map((p) => (
          <button key={p.name} type="button" onClick={() => setVals(p.values)}
            className="rounded-full border border-brand/30 bg-white px-3 py-1.5 text-xs font-medium text-brand transition hover:bg-brand hover:text-white">
            {p.name}
          </button>
        ))}
      </div>

      <div className="mt-4 grid gap-3 sm:grid-cols-2 lg:grid-cols-3">
        {FIELDS.map((f) => (
          <label key={f.code} className="block rounded-xl border border-slate-200 bg-white px-3 py-2">
            <span className="flex items-baseline justify-between">
              <span className="text-[12.5px] font-semibold text-slate-700">{f.label}</span>
              <span className="text-[10.5px] text-slate-400">{f.hint}</span>
            </span>
            <span className="mt-1 flex items-center gap-1">
              <input
                inputMode="decimal"
                value={vals[f.code] ?? ""}
                onChange={(e) => setVals((v) => ({ ...v, [f.code]: e.target.value }))}
                placeholder="留空=不评"
                className="w-full rounded-lg border border-slate-200 px-2.5 py-1.5 text-sm outline-none focus:border-brand"
              />
              {f.unit && <span className="shrink-0 text-xs text-slate-400">{f.unit}</span>}
            </span>
          </label>
        ))}
      </div>

      <div className="mt-4 flex items-center gap-3">
        <button type="button" onClick={submit} disabled={loading}
          className="rounded-xl bg-brand px-6 py-2.5 text-sm font-bold text-white shadow-sm transition hover:opacity-90 disabled:opacity-50">
          {loading ? "诊断计算中…" : "开始诊断"}
        </button>
        {err && <span className="text-sm text-red-600">{err}</span>}
      </div>

      {resp && (
        <div className="mt-6 space-y-4">
          {resp.grade.overall_label && (
            <div className="flex flex-wrap items-center gap-3 rounded-2xl bg-white p-4 shadow-sm">
              <span className="rounded-xl px-4 py-2 text-lg font-bold text-white"
                style={{ background: GRADE_BG[resp.grade.overall_grade ?? 0] ?? "#475569" }}>
                {resp.grade.overall_label} 类
              </span>
              <div className="text-[13px] text-slate-600">
                {resp.grade.deciding_factors.length > 0 ? (
                  <>定类因子：<b className="text-slate-800">{resp.grade.deciding_factors.join("、").toUpperCase()}</b></>
                ) : resp.grade.worst_factors.length > 0 ? (
                  <>最差指标：<b className="text-slate-800">{resp.grade.worst_factors.join("、").toUpperCase()}</b>（Ⅲ 类及以上按报告惯例不记定类因子）</>
                ) : (
                  <>边界指标异常或输入不足</>
                )}
              </div>
            </div>
          )}
          <DiagnosisCards findings={resp.findings} />
        </div>
      )}
    </div>
  );
}
