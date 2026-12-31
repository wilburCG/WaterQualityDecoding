"use client";

/* 小河 CT 数字档案 · 动态影像馆（二）
 * 2.5D「河流长廊」：断面 × 指标。
 * 来水三林塘港 → 上游 → 中游 → 下游，立体柱高度/颜色编码当前指标，
 * 可在 TN / TP / NH3-N / CODMn 间自动轮播或手动切换。
 * 流向仅为示意（课题缺少流速水位数据，不做速度编码）。
 */

import { useEffect, useMemo, useRef, useState } from "react";

export type IndicatorDef = {
  code: string;
  name: string;
  unit: string;
  limits: { grade: number; value: number; label: string }[];
};

type ChemSite = {
  name: string;
  is_inflow?: boolean;
  tag?: string | null;
  values: Record<string, number | null>;
  reported_grade: number;
};

type ChemRound = {
  id: string;
  date: string;
  title: string;
  source: string;
  sites: ChemSite[];
};

const GRADE_HEX: Record<number, string> = {
  1: "#2563eb", 2: "#0891b2", 3: "#16a34a", 4: "#ca8a04", 5: "#ea580c", 6: "#dc2626",
};

const VB_W = 760;
const VB_H = 340;
const BASE_Y = 246;
const MIN_H = 26;
const MAX_H = 150;

export default function RiverCorridor({
  rounds,
  indicators,
}: {
  rounds: ChemRound[];
  indicators: IndicatorDef[];
}) {
  const initialRound = rounds.find((r) => r.id === "r2") ?? rounds[0];
  const [roundId, setRoundId] = useState(initialRound?.id ?? "");
  const round = useMemo(
    () => rounds.find((r) => r.id === roundId) ?? rounds[0],
    [rounds, roundId],
  );

  const availableCodes = useMemo(
    () => indicators
      .filter((ind) => round?.sites.some((s) => s.values[ind.code] !== null && s.values[ind.code] !== undefined))
      .map((i) => i.code),
    [indicators, round],
  );

  const [code, setCode] = useState("tn");
  const [auto, setAuto] = useState(true);

  /* 切换轮次后，若当前指标该轮未测（如 8/5 的氨氮），回退到首个可测指标 */
  useEffect(() => {
    if (availableCodes.length && !availableCodes.includes(code)) {
      setCode(availableCodes[0]);
    }
  }, [availableCodes, code]);

  const indicator = indicators.find((i) => i.code === code) ?? indicators[0];

  const targets = useMemo(
    () => (round ? round.sites.map((s) => Number(s.values[indicator.code] ?? 0)) : []),
    [round, indicator],
  );
  const targetsRef = useRef<number[]>(targets);
  targetsRef.current = targets;
  const [disp, setDisp] = useState<number[]>(targets);

  /* 柱高/数值平滑补间 */
  useEffect(() => {
    let raf = 0;
    const loop = () => {
      const t = targetsRef.current;
      setDisp((prev) => {
        if (prev.length !== t.length) return t;
        let changed = false;
        const next = prev.map((v, i) => {
          const nv = v + (t[i] - v) * 0.14;
          if (Math.abs(nv - v) > 0.002) {
            changed = true;
            return nv;
          }
          return t[i];
        });
        return changed ? next : prev;
      });
      raf = requestAnimationFrame(loop);
    };
    raf = requestAnimationFrame(loop);
    return () => cancelAnimationFrame(raf);
  }, []);

  /* 自动轮播指标 */
  useEffect(() => {
    if (!auto || availableCodes.length < 2) return;
    const timer = setInterval(() => {
      setCode((c) => {
        const idx = availableCodes.indexOf(c);
        return availableCodes[(idx + 1) % availableCodes.length];
      });
    }, 2800);
    return () => clearInterval(timer);
  }, [auto, availableCodes]);

  if (!round) return null;

  const presentMax = Math.max(...targets, 0.0001);
  const limit3 = indicator.limits.find((l) => l.grade === 3);
  const limitMax = indicator.limits.length ? Math.max(...indicator.limits.map((l) => l.value)) : 0;
  const yMax = Math.max(presentMax, limitMax) * 1.22;
  const hOf = (v: number) => MIN_H + (Math.max(0, v) / yMax) * (MAX_H - MIN_H);
  const yOf = (v: number) => BASE_Y - hOf(v);

  const n = round.sites.length;
  const xOf = (i: number) => (n === 1 ? VB_W / 2 : 92 + (i * (VB_W - 184)) / (n - 1));

  const upIdx = round.sites.findIndex((s) => s.name === "上游");
  const downIdx = round.sites.findIndex((s) => s.name === "下游");
  const upV = upIdx >= 0 ? round.sites[upIdx].values[code] : null;
  const downV = downIdx >= 0 ? round.sites[downIdx].values[code] : null;
  const reduction = (upV !== null && downV !== null && upV > 0)
    ? ((upV - downV) / upV) * 100
    : null;

  const inflowIdx = round.sites.findIndex((s) => s.is_inflow);
  const inflowV = inflowIdx >= 0 ? round.sites[inflowIdx].values[code] : null;

  return (
    <figure className="rounded-2xl border border-slate-200 bg-white p-4 sm:p-5">
      <style>{`
        @keyframes rcor-flow { to { stroke-dashoffset: -120; } }
        .rcor-flow-line { animation: rcor-flow 1.6s linear infinite; }
        @media (prefers-reduced-motion: reduce) { .rcor-flow-line { animation: none !important; } }
      `}</style>

      <div className="flex flex-wrap items-baseline justify-between gap-2">
        <h4 className="text-[15px] font-bold text-slate-800">
          🏞️ 河流长廊剧场：氮 · 磷 · 有机物沿程变化（{round.date}）
        </h4>
        <span className="rounded-full bg-[#0b3d66]/8 px-2.5 py-0.5 text-[10.5px] font-semibold text-[#0b3d66]">
          2.5D 沿程影像 · 自动轮播
        </span>
      </div>

      {/* 控制条 */}
      <div className="mt-3 flex flex-wrap items-center gap-2">
        <div className="flex overflow-hidden rounded-lg border border-slate-200">
          {rounds.map((r) => (
            <button key={r.id} type="button" onClick={() => setRoundId(r.id)}
              className={`px-3 py-1.5 text-xs font-semibold transition ${r.id === roundId ? "bg-[#0e6b8a] text-white" : "bg-white text-slate-600 hover:bg-slate-50"}`}>
              {r.date.slice(5).replace("-", "/")}
              {r.id === "r2" ? " · 4 断面" : " · 3 断面"}
            </button>
          ))}
        </div>
        <div className="flex flex-wrap gap-1">
          {availableCodes.map((c) => {
            const ind = indicators.find((x) => x.code === c);
            if (!ind) return null;
            return (
              <button key={c} type="button"
                onClick={() => { setCode(c); setAuto(false); }}
                className={`rounded-lg px-2.5 py-1.5 text-[11.5px] font-semibold transition ${!auto && code === c ? "bg-[#0b3d66] text-white" : "bg-slate-100 text-slate-600 hover:bg-slate-200"}`}>
                {ind.name}
              </button>
            );
          })}
        </div>
        <button type="button" onClick={() => setAuto((a) => !a)}
          className={`ml-auto rounded-lg px-3 py-1.5 text-xs font-bold transition ${auto ? "bg-[#12939a] text-white hover:bg-[#0e7d83]" : "border border-slate-300 bg-white text-slate-600 hover:bg-slate-50"}`}>
          {auto ? "⏸ 暂停轮播" : "▶ 自动轮播"}
        </button>
      </div>

      {/* 场景 */}
      <svg viewBox={`0 0 ${VB_W} ${VB_H}`} className="mt-2 h-auto w-full rounded-xl bg-gradient-to-b from-[#eef7fb] to-[#f7fbfd]"
        role="img" aria-label={`${round.date} ${indicator.name} 沿程断面立体柱`}>
        <defs>
          <linearGradient id="rcor-river" x1="0" y1="0" x2="0" y2="1">
            <stop offset="0%" stopColor="#1597a5" />
            <stop offset="100%" stopColor="#0b5c75" />
          </linearGradient>
          <marker id="rcor-arrow" markerWidth="9" markerHeight="9" refX="7" refY="4.5" orient="auto">
            <path d="M0,0 L9,4.5 L0,9 Z" fill="#0b3d66" />
          </marker>
          <marker id="rcor-arrow-white" markerWidth="9" markerHeight="9" refX="7" refY="4.5" orient="auto">
            <path d="M0,0 L9,4.5 L0,9 Z" fill="#ffffff" />
          </marker>
        </defs>

        {/* 河面 + 前侧水深面（2.5D 块体） */}
        <path d="M20,222 C180,200 320,250 460,236 C580,224 660,214 740,226 L740,276 C660,264 580,274 460,286 C320,300 180,250 20,272 Z"
          fill="url(#rcor-river)" />
        <path d="M20,272 C180,250 320,300 460,286 C580,274 660,264 740,276 L740,306 C660,294 580,304 460,316 C320,330 180,280 20,302 Z"
          fill="#08334f" />
        {/* 流向虚线 */}
        <path className="rcor-flow-line"
          d="M32,247 C180,225 320,275 460,261 C580,249 660,239 724,251"
          fill="none" stroke="#ffffff" strokeWidth="2.6" strokeDasharray="3 15" strokeLinecap="round"
          opacity="0.85" markerEnd="url(#rcor-arrow-white)" />
        {/* Ⅲ 类限值线（标签放断面间隙中央，白底防与柱体重叠） */}
        {limit3 && (() => {
          const ly = yOf(limit3.value);
          const lv = indicator.code === "codmn" ? String(limit3.value) : limit3.value.toFixed(1);
          const label = `GB Ⅲ 类线 ${indicator.code === "tn" ? "TN " : ""}${lv} ${indicator.unit}`;
          const w = label.length * 6.6 + 18;
          const lx = 380 - w / 2;
          return (
            <g>
              <line x1="56" x2="704" y1={ly} y2={ly}
                stroke="#16a34a" strokeWidth="1.5" strokeDasharray="7 5" opacity="0.8" />
              <rect x={lx} y={ly - 19} width={w} height="16" rx="8" fill="#ffffff" opacity="0.92" />
              <text x="380" y={ly - 7.5} textAnchor="middle" fontSize="10.5" fontWeight="800" fill="#15803d">
                {label}
              </text>
            </g>
          );
        })()}

        {/* 削减率弧线 */}
        {reduction !== null && upIdx >= 0 && downIdx >= 0 && (
          <g>
            {(() => {
              const x1 = xOf(upIdx);
              const x2 = xOf(downIdx);
              const t1 = yOf(Number(round.sites[upIdx].values[code] ?? 0));
              const t2 = yOf(Number(round.sites[downIdx].values[code] ?? 0));
              const yArc = Math.min(t1, t2) - 30;
              const midX = (x1 + x2) / 2;
              return (
                <g>
                  <path d={`M${x1 + 20},${t1 - 2} Q${midX},${yArc - 22} ${x2 - 20},${t2 - 2}`}
                    fill="none" stroke="#0b3d66" strokeWidth="1.8" strokeDasharray="5 4"
                    markerEnd="url(#rcor-arrow)" />
                  <rect x={midX - 62} y={yArc - 20} width="124" height="20" rx="10" fill="#0b3d66" />
                  <text x={midX} y={yArc - 6} textAnchor="middle" fontSize="11.5" fontWeight="800" fill="#ffffff">
                    上游→下游 −{reduction.toFixed(1)}%
                  </text>
                </g>
              );
            })()}
          </g>
        )}

        {/* 断面立体柱 */}
        {round.sites.map((s, i) => {
          const raw = s.values[code];
          const v = disp[i] ?? 0;
          const cx = xOf(i);
          const h = hOf(v);
          const top = BASE_Y - h;
          const color = GRADE_HEX[s.reported_grade] ?? "#0e6b8a";
          return (
            <g key={s.name}>
              {/* 柱顶数值：始终显示真实实测值；补间只用于柱体几何，不编造中间数字 */}
              <text x={cx} y={top - 24} textAnchor="middle" fontSize="15" fontWeight="900" fill="#0f172a"
                style={{ fontVariantNumeric: "tabular-nums" }}>
                {raw === null || raw === undefined ? "未测" : Number(raw).toFixed(2)}
              </text>
              <text x={cx} y={top - 11} textAnchor="middle" fontSize="9.5" fill="#94a3b8">{indicator.unit}</text>
              {/* 2.5D 柱体：侧面 → 正面 → 顶面 */}
              <polygon points={`${cx + 22},${top + 7} ${cx + 32},${top - 1} ${cx + 32},${BASE_Y - 1} ${cx + 22},${BASE_Y + 7}`}
                fill="#000000" opacity="0.18" />
              <rect x={cx - 22} y={top} width="44" height={h} rx="4" fill={color} opacity="0.92" />
              <polygon points={`${cx - 22},${top} ${cx - 12},${top - 8} ${cx + 32},${top - 8} ${cx + 22},${top}`}
                fill="#ffffff" opacity="0.30" />
              {/* 断面名（落在前侧水深面） */}
              <text x={cx} y={292} textAnchor="middle" fontSize="12.5" fontWeight="800" fill="#ffffff">{s.name}</text>
              {s.tag && (
                <text x={cx} y={307} textAnchor="middle" fontSize="9.5" fontWeight="700" fill="#ffd8a8">{s.tag}</text>
              )}
            </g>
          );
        })}

      </svg>

      {/* 自动生成的解读条 */}
      <div className="mt-2 flex flex-wrap gap-2 text-[11.5px]">
        {reduction !== null && (
          <span className="rounded-full bg-emerald-50 px-3 py-1 font-semibold text-emerald-800">
            {indicator.name}：上游 {upV?.toFixed(2)} → 下游 {downV?.toFixed(2)} {indicator.unit}，削减 {reduction.toFixed(1)}%
          </span>
        )}
        {inflowV !== null && upV !== null && (
          <span className="rounded-full bg-slate-100 px-3 py-1 font-semibold text-slate-600">
            来水{round.sites[inflowIdx].name} {inflowV.toFixed(2)} 与上游 {upV.toFixed(2)} 接近——现有数据尚不能锁定上游污染源
          </span>
        )}
        {roundId === "r2" && code !== "nh3n" && (
          <span className="rounded-full bg-amber-50 px-3 py-1 font-semibold text-amber-800">
            8/5 氨氮未采样；8/2 氨氮为 0.47/0.18/0.28 mg/L
          </span>
        )}
        <span className="rounded-full bg-[#e6f7f7] px-3 py-1 font-semibold text-[#0b5c66]">
          溶解氧 O₂ 只有中游垂向昼夜数据，请在上方「水体 CT 切片剧场」切换到 🫧 查看
        </span>
        <span className="rounded-full bg-slate-100 px-3 py-1 font-semibold text-slate-500">
          河体与流向为示意：课题缺少流速、水位等水动力数据，未对流速做编码
        </span>
      </div>

      <p className="mt-2 text-[10.5px] leading-5 text-slate-400">
        柱色为该断面报告综合水质类别（绿＝Ⅲ，黄＝Ⅳ，橙＝Ⅴ，红＝劣Ⅴ）；柱高按当前指标数值线性缩放，
        虚线为 GB 3838-2002 参考限值（总氮限值主要适用于湖库，河流评价口径见页面下方说明）。
        数据源自报告表格 1、表格 2。
      </p>
    </figure>
  );
}
