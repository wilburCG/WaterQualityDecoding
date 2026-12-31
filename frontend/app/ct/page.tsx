"use client";

import { useEffect, useMemo, useState } from "react";
import Link from "next/link";
import { DiurnalChart, DepthProfileChart, PhSummaryChart, TransectChart } from "@/components/ct/charts";
import WaterColumnTheater from "@/components/ct/WaterColumnTheater";
import RiverCorridor from "@/components/ct/RiverCorridor";
import DiagnosisCards, { Finding } from "@/components/ct/DiagnosisCards";
import WhatIfLab from "@/components/ct/WhatIfLab";

/* ---------- 类型（与 /api/v1/cases/tongfenjing/archive 对应） ---------- */
type TimelineItem = { date: string; weekday: string; time: string; kind: string; title: string; detail: string; source: string };
type PhRow = { date: string; site: string; values: number[]; note?: string };
type CurveSeries = { depth: string; depth_m: number; values: number[] };
type ChemSite = { name: string; is_inflow?: boolean; tag?: string | null; values: Record<string, number | null>; reported_grade: number; reported_factor?: string | null };
type ChemRound = { id: string; date: string; title: string; source: string; sites: ChemSite[] };
type Note = { title: string; text: string };
type Source = { item: string; source: string };
type Archive = {
  meta: { river: string; river_length_km: number; tributary_of: string; authors: string; report_version: string; field_data_points_claim: string; disclaimer: string };
  timeline: TimelineItem[];
  depths: number[];
  ph_profiles: PhRow[];
  diurnal: { times: number[]; do: CurveSeries[]; temp: CurveSeries[] };
  chem_rounds: ChemRound[];
  limitations: Note[];
  calibration_notes: Note[];
  sources: Source[];
  findings: Finding[];
  stats: { do: { surface_swing: number }; temp: { max_gradient: number }; ph: { min: number; max: number } };
};

const CHEM_INDICATORS = [
  { code: "tp", name: "总磷 TP", unit: "mg/L", limits: [
    { grade: 3, value: 0.2, label: "Ⅲ" }, { grade: 4, value: 0.3, label: "Ⅳ" }, { grade: 5, value: 0.4, label: "Ⅴ" }] },
  { code: "tn", name: "总氮 TN", unit: "mg/L", limits: [
    { grade: 3, value: 1.0, label: "Ⅲ" }, { grade: 4, value: 1.5, label: "Ⅳ" }, { grade: 5, value: 2.0, label: "Ⅴ" }] },
  { code: "nh3n", name: "氨氮 NH₃-N", unit: "mg/L", limits: [
    { grade: 3, value: 1.0, label: "Ⅲ" }, { grade: 4, value: 1.5, label: "Ⅳ" }, { grade: 5, value: 2.0, label: "Ⅴ" }] },
  { code: "codmn", name: "高锰酸盐指数", unit: "mg/L", limits: [
    { grade: 3, value: 6, label: "Ⅲ" }, { grade: 4, value: 10, label: "Ⅳ" }, { grade: 5, value: 15, label: "Ⅴ" }] },
];

export default function RiverCTPage() {
  const [d, setD] = useState<Archive | null>(null);
  const [err, setErr] = useState<string | null>(null);
  const [roundId, setRoundId] = useState("r2");
  const [indCode, setIndCode] = useState("tn");

  useEffect(() => {
    fetch("/api/v1/cases/tongfenjing/archive")
      .then((r) => {
        if (!r.ok) throw new Error(`archive ${r.status}`);
        return r.json();
      })
      .then(setD)
      .catch((e) => setErr(e.message));
  }, []);

  const round = useMemo(() => d?.chem_rounds.find((r) => r.id === roundId) ?? d?.chem_rounds[0], [d, roundId]);
  const indicator = CHEM_INDICATORS.find((i) => i.code === indCode) ?? CHEM_INDICATORS[0];

  if (err) return <p className="py-20 text-center text-sm text-red-500">档案加载失败：{err}</p>;
  if (!d || !round) return <p className="py-20 text-center text-sm text-slate-400">正在打开小河的 CT 档案…</p>;

  return (
    <div className="space-y-10">
      {/* ---------- Hero ---------- */}
      <header className="overflow-hidden rounded-3xl bg-gradient-to-br from-[#0b3d66] via-[#0e6b8a] to-[#12939a] p-7 text-white sm:p-10">
        <p className="text-[11px] font-semibold tracking-[0.3em] text-white/70">RIVER CT ARCHIVE · 青创赛数字档案</p>
        <h1 className="mt-3 text-2xl font-bold leading-snug sm:text-3xl">
          给小河照个「CT」：同汾泾浑浊密码数字档案
        </h1>
        <p className="mt-3 max-w-3xl text-[13.5px] leading-7 text-white/85">
          {d.meta.river}是{d.meta.tributary_of}的支流，全长 {d.meta.river_length_km} km。
          本页把课题在 2026 年 8 月 1–5 日获得的 <b>{d.meta.field_data_points_claim}</b>、
          pH 垂向剖面、水温和溶解氧昼夜曲线、两轮化学指标完整数字化，
          按「时间 × 断面 × 深度」三个维度还原小河的体检影像；所有数字均可追溯至课题报告图表。
        </p>
        <div className="mt-5 flex flex-wrap gap-2 text-[11.5px]">
          <span className="rounded-full bg-white/15 px-3 py-1">作者：{d.meta.authors}</span>
          <span className="rounded-full bg-white/15 px-3 py-1">数据版本：{d.meta.report_version}</span>
          <Link href="/cases/tongfenjing" className="rounded-full bg-white px-3 py-1 font-semibold text-[#0b3d66]">
            查看常规案例页 →
          </Link>
        </div>
      </header>

      {/* ---------- 时间线 ---------- */}
      <section>
        <h2 className="text-lg font-bold text-slate-800"> 五天四场监测：破案时间线</h2>
        <p className="mt-1 text-xs text-slate-400">来源：报告表 2（样品采集及现场监测时间表）</p>
        <ol className="mt-5 space-y-0 border-l-2 border-brand/25 pl-6">
          {d.timeline.map((t) => (
            <li key={t.date + t.title} className="relative pb-6 last:pb-0">
              <span className={`absolute -left-[31px] top-1 flex h-5 w-5 items-center justify-center rounded-full border-2 border-white text-[9px] font-bold text-white shadow ${t.kind === "lab" ? "bg-[#d9480f]" : "bg-brand"}`}>
                {t.kind === "lab" ? "验" : "测"}
              </span>
              <div className="flex flex-wrap items-center gap-2">
                <span className="text-sm font-bold text-slate-800">{t.date}（{t.weekday}）{t.time}</span>
                <span className={`rounded-full px-2 py-0.5 text-[10.5px] font-semibold ${t.kind === "lab" ? "bg-orange-50 text-[#d9480f]" : "bg-brand-light text-brand"}`}>
                  {t.kind === "lab" ? "采样 + 实验室分析" : "现场监测"}
                </span>
                <span className="text-[10.5px] text-slate-400">{t.source}</span>
              </div>
              <p className="mt-1 text-[13px] font-medium text-slate-700">{t.title}</p>
              <p className="mt-0.5 text-[12.5px] leading-6 text-slate-500">{t.detail}</p>
            </li>
          ))}
        </ol>
      </section>

      {/* ---------- CT 动态影像馆（动画主表达） ---------- */}
      <section id="ct-theater" className="space-y-4 scroll-mt-20">
        <h2 className="text-lg font-bold text-slate-800">🎬 CT 动态影像馆：让实测数据「动」起来</h2>
        <p className="text-[13px] leading-7 text-slate-600">
          像医生拖动 CT 胶片一样，我们把课题的三维数据做成两个可播放的影像：
          「水体切片剧场」按时间播放水温与溶解氧在不同深度的连续色场，直观看清白天热分层、
          夜间混合与溶解氧崩塌；「河流长廊剧场」让氮、磷和有机物指标沿来水→上游→中游→下游
          立体生长并自动轮播，读出河流自净削减。动画帧间为线性插值演示，所有原始数值均可在
          下方折叠的精确图表与报告原图中核对。
        </p>
        <WaterColumnTheater times={d.diurnal.times} tempSeries={d.diurnal.temp} doSeries={d.diurnal.do} />
        <RiverCorridor rounds={d.chem_rounds} indicators={CHEM_INDICATORS} />
      </section>

      {/* ---------- 昼夜曲线（精确审计视图） ---------- */}
      <section className="space-y-4">
        <h2 className="text-lg font-bold text-slate-800"> 浑浊密码之一：昼夜分层与混合（精确数据视图）</h2>
        <p className="text-[13px] leading-7 text-slate-600">
          报告图 3、图 4 原始图表数据 1:1 重建（10/15/17/20 时四个时刻 × 四个深度，并非逐时连续监测）。
          白天表层升温、光合作用产氧，DO 与水温出现明显垂向分层；日落后 DO 迅速崩塌、20 时全柱水温均一，
          分层破坏、上下混合，底层悬浮物与污染物随水上浮——这就是夜间河水变浑浊的物理机制。
        </p>
        <details className="group rounded-2xl border border-slate-200 bg-slate-50/60 p-4 [&_summary]:cursor-pointer">
          <summary className="text-[13px] font-bold text-[#0b3d66]">
            📈 展开与报告图 3、图 4 同源的精确折线图（数据核对 / 审计用）
          </summary>
          <div className="mt-3 grid gap-4 xl:grid-cols-2">
            <DiurnalChart title="溶解氧 DO 昼夜变化（报告图 3）" unit="mg/L"
              times={d.diurnal.times} series={d.diurnal.do} annotateSurface />
            <DiurnalChart title="水温昼夜分层变化（报告图 4）" unit="℃"
              times={d.diurnal.times} series={d.diurnal.temp} />
          </div>
        </details>
        <div className="grid gap-3 sm:grid-cols-2 lg:grid-cols-4">
          {[
            { k: "DO 表层昼夜极差", v: `${d.stats.do.surface_swing} mg/L`, sub: "9.14 → 0.25（报告图3）" },
            { k: "白天最大表底温差", v: `${d.stats.temp.max_gradient} ℃`, sub: "17 时 34.0 vs 31.8（报告图4）" },
            { k: "20 时全柱水温", v: "32.1 ℃", sub: "四个深度完全一致＝混合" },
            { k: "pH 实测范围", v: `${d.stats.ph.min}–${d.stats.ph.max}`, sub: "均在国标 6–9 区间（报告表3）" },
          ].map((c) => (
            <div key={c.k} className="rounded-2xl border border-slate-200 bg-white p-4">
              <p className="text-[11.5px] text-slate-400">{c.k}</p>
              <p className="mt-1 text-xl font-bold text-[#0e6b8a]">{c.v}</p>
              <p className="mt-0.5 text-[11px] text-slate-400">{c.sub}</p>
            </div>
          ))}
        </div>
        <DepthProfileChart rows={d.ph_profiles} depths={d.depths} />
        <PhSummaryChart rows={d.ph_profiles} depths={d.depths} />
      </section>

      {/* ---------- 沿程化学（精确审计视图；动画主表达见上方河流长廊剧场） ---------- */}
      <section className="space-y-4">
        <h2 className="text-lg font-bold text-slate-800"> 浑浊密码之二：氮磷沿程变化与河流自净（精确数据视图）</h2>
        <p className="text-[13px] leading-7 text-slate-600">
          氮、磷与有机物沿程变化的动态影像已在上方「🎬 河流长廊剧场」中自动播放；
          下方保留可切换轮次与指标的精确柱状图，叠加 GB 3838-2002 限值虚线，供答辩核对与审计。
        </p>
        <details className="group rounded-2xl border border-slate-200 bg-slate-50/60 p-4 [&_summary]:cursor-pointer">
          <summary className="text-[13px] font-bold text-[#0b3d66]">
            📊 展开精确柱状图与 GB 3838 限值线（自选轮次 / 指标）
          </summary>
          <div className="mt-3 space-y-3">
            <div className="flex flex-wrap gap-2">
              {d.chem_rounds.map((r) => (
                <button key={r.id} type="button" onClick={() => setRoundId(r.id)}
                  className={`rounded-full px-4 py-1.5 text-[12.5px] font-semibold transition ${roundId === r.id ? "bg-brand text-white" : "border border-slate-200 bg-white text-slate-600 hover:border-brand/40"}`}>
                  {r.date} {r.id === "r2" ? "（4 断面）" : "（3 断面）"}
                </button>
              ))}
            </div>
            <div className="flex flex-wrap gap-2">
              {CHEM_INDICATORS.map((i) => (
                <button key={i.code} type="button" onClick={() => setIndCode(i.code)}
                  className={`rounded-lg px-3 py-1.5 text-xs font-medium transition ${indCode === i.code ? "bg-[#0b3d66] text-white" : "bg-slate-100 text-slate-600 hover:bg-slate-200"}`}>
                  {i.name}
                </button>
              ))}
            </div>
            <TransectChart round={round} indicator={indicator.code} unit={indicator.unit} limits={indicator.limits} />
          </div>
        </details>
      </section>

      {/* ---------- 诊断官 ---------- */}
      <section className="space-y-4">
        <div>
          <h2 className="text-lg font-bold text-slate-800"> 可解释「AI 诊断官」：六条证据化诊断</h2>
          <p className="mt-1 max-w-4xl text-[13px] leading-7 text-slate-600">
            以下诊断由确定性规则从档案数据计算生成（非大模型自由发挥），每条结论附数据证据、报告/文献出处与建议；
            大模型在产品中只负责把结构化结论翻译为通俗语言。
          </p>
        </div>
        <DiagnosisCards findings={d.findings} />
      </section>

      {/* ---------- What-if ---------- */}
      <WhatIfLab />

      {/* ---------- 局限 + 口径 ---------- */}
      <section className="grid gap-5 lg:grid-cols-2">
        <div className="rounded-2xl border border-slate-200 bg-white p-6">
          <h2 className="text-base font-bold text-slate-800"> 研究局限与下一步（报告自述）</h2>
          <ul className="mt-3 space-y-3">
            {d.limitations.map((n, i) => (
              <li key={n.title} className="flex gap-3">
                <span className="flex h-6 w-6 shrink-0 items-center justify-center rounded-full bg-slate-100 text-[11px] font-bold text-slate-500">{i + 1}</span>
                <div>
                  <p className="text-[13.5px] font-semibold text-slate-700">{n.title}</p>
                  <p className="mt-0.5 text-[12.5px] leading-6 text-slate-500">{n.text}</p>
                </div>
              </li>
            ))}
          </ul>
        </div>
        <div className="space-y-5">
          <div className="rounded-2xl border border-amber-200 bg-amber-50/60 p-6">
            <h2 className="text-base font-bold text-slate-800"> 口径修正与标准适用说明</h2>
            <div className="mt-3 space-y-3">
              {d.calibration_notes.map((n) => (
                <div key={n.title}>
                  <p className="text-[13px] font-semibold text-amber-900">{n.title}</p>
                  <p className="mt-0.5 text-[12.5px] leading-6 text-slate-600">{n.text}</p>
                </div>
              ))}
            </div>
          </div>
          <div className="rounded-2xl border border-slate-200 bg-white p-6">
            <h2 className="text-base font-bold text-slate-800"> 数据与出处索引</h2>
            <ul className="mt-3 divide-y divide-slate-100">
              {d.sources.map((s) => (
                <li key={s.item} className="flex items-center justify-between gap-3 py-2 text-[12.5px]">
                  <span className="text-slate-600">{s.item}</span>
                  <span className="shrink-0 rounded bg-brand-light px-2 py-0.5 text-[11px] font-semibold text-brand">{s.source}</span>
                </li>
              ))}
            </ul>
            <p className="mt-4 rounded-xl bg-slate-50 p-3 text-[11.5px] leading-6 text-slate-400">{d.meta.disclaimer}</p>
          </div>
        </div>
      </section>
    </div>
  );
}
