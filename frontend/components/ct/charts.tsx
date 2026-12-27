"use client";

/* 小河 CT 数字档案 —— 零依赖手写 SVG 图表。
 * 数据全部来自 /api/v1/cases/tongfenjing/archive（转录自课题报告图3/图4/表3/表格1-2）。
 */

import { useId } from "react";

const DEPTH_COLORS = ["#0b3d66", "#1971c2", "#12939a", "#94a3b8"];
const GRADE_HEX: Record<number, string> = {
  1: "#2563eb", 2: "#0891b2", 3: "#16a34a", 4: "#ca8a04", 5: "#ea580c", 6: "#dc2626",
};

function niceTicks(min: number, max: number, count = 4): number[] {
  if (min === max) return [min];
  const step0 = (max - min) / count;
  const mag = Math.pow(10, Math.floor(Math.log10(step0)));
  const norm = step0 / mag;
  const step = (norm >= 5 ? 10 : norm >= 2 ? 5 : norm >= 1 ? 2 : 1) * mag;
  const start = Math.floor(min / step) * step;
  const ticks: number[] = [];
  for (let v = start; v <= max + step * 0.5; v += step) ticks.push(Number(v.toFixed(6)));
  return ticks;
}

/* ---------------- 昼夜多折线（x 为连续时刻） ---------------- */
export function DiurnalChart({
  title, unit, times, series, annotateSurface = false,
}: {
  title: string;
  unit: string;
  times: number[];
  series: { depth: string; values: number[] }[];
  annotateSurface?: boolean;
}) {
  const W = 720, H = 300, PL = 46, PR = 18, PT = 18, PB = 38;
  const iw = W - PL - PR, ih = H - PT - PB;
  const all = series.flatMap((s) => s.values);
  const yMin = Math.min(...all), yMax = Math.max(...all);
  const yPad = (yMax - yMin) * 0.18 || 1;
  const d0 = yMin - yPad, d1 = yMax + yPad;
  const x0 = 9, x1 = 21;
  const sx = (x: number) => PL + ((x - x0) / (x1 - x0)) * iw;
  const sy = (y: number) => PT + ih - ((y - d0) / (d1 - d0)) * ih;
  const yTicks = niceTicks(d0, d1, 4);
  const gid = useId().replace(/[:]/g, "");

  const surface = series[0]?.values ?? [];
  const iMax = surface.indexOf(Math.max(...surface));
  const iMin = surface.indexOf(Math.min(...surface));

  return (
    <figure className="rounded-2xl border border-slate-200 bg-white p-4">
      <div className="mb-2 flex flex-wrap items-baseline justify-between gap-2">
        <h4 className="text-sm font-semibold text-slate-800">{title}</h4>
        <span className="text-xs text-slate-400">单位：{unit}（时刻：时）</span>
      </div>
      <div className="mb-1 flex flex-wrap gap-x-4 gap-y-1">
        {series.map((s, i) => (
          <span key={s.depth} className="inline-flex items-center gap-1.5 text-xs text-slate-600">
            <span className="inline-block h-0.5 w-4 rounded" style={{ background: DEPTH_COLORS[i] }} />
            {s.depth}
          </span>
        ))}
      </div>
      <svg viewBox={`0 0 ${W} ${H}`} className="h-auto w-full" role="img" aria-label={title}>
        <defs>
          <linearGradient id={`night-${gid}`} x1="0" x2="1">
            <stop offset="0%" stopColor="#334155" stopOpacity="0.05" />
            <stop offset="100%" stopColor="#334155" stopOpacity="0.14" />
          </linearGradient>
        </defs>
        {/* 日落后阴影带（18:30-21:00） */}
        <rect x={sx(18.5)} y={PT} width={sx(21) - sx(18.5)} height={ih} fill={`url(#night-${gid})`} />
        <text x={sx(19.75)} y={PT + 12} textAnchor="middle" className="fill-slate-500" fontSize="10">
          日落后
        </text>
        {/* 网格 + Y 轴刻度 */}
        {yTicks.map((t) => (
          <g key={t}>
            <line x1={PL} x2={W - PR} y1={sy(t)} y2={sy(t)} stroke="#e2e8f0" strokeWidth="1" />
            <text x={PL - 6} y={sy(t) + 3.5} textAnchor="end" fontSize="10" className="fill-slate-400">
              {t}
            </text>
          </g>
        ))}
        {/* X 轴 */}
        <line x1={PL} x2={W - PR} y1={PT + ih} y2={PT + ih} stroke="#94a3b8" />
        {times.map((t) => (
          <text key={t} x={sx(t)} y={PT + ih + 16} textAnchor="middle" fontSize="10" className="fill-slate-500">
            {t}:00
          </text>
        ))}
        {/* 折线 */}
        {series.map((s, si) => {
          const pts = s.values.map((v, i) => `${sx(times[i])},${sy(v)}`).join(" ");
          return (
            <g key={s.depth}>
              <polyline points={pts} fill="none" stroke={DEPTH_COLORS[si]} strokeWidth={si === 0 ? 2.6 : 1.6}
                strokeDasharray={si === 0 ? undefined : "5 3"} strokeLinejoin="round" />
              {s.values.map((v, i) => (
                <circle key={i} cx={sx(times[i])} cy={sy(v)} r={si === 0 ? 3.4 : 2.6}
                  fill="#fff" stroke={DEPTH_COLORS[si]} strokeWidth="1.8" />
              ))}
            </g>
          );
        })}
        {/* 表层极值标注 */}
        {annotateSurface && iMax >= 0 && (
          <text x={sx(times[iMax])} y={sy(surface[iMax]) - 8} textAnchor="middle" fontSize="10.5"
            fontWeight="700" className="fill-[#0b3d66]">
            峰值 {surface[iMax]}
          </text>
        )}
        {annotateSurface && iMin >= 0 && (
          <text x={sx(times[iMin])} y={sy(surface[iMin]) + 16} textAnchor="middle" fontSize="10.5"
            fontWeight="700" className="fill-[#b91c1c]">
            {surface[iMin]}（夜间）
          </text>
        )}
      </svg>
    </figure>
  );
}

/* ---------------- pH 深度剖面 ---------------- */
type PhRow = { date: string; site: string; values: number[]; note?: string };

export function DepthProfileChart({ rows, depths }: { rows: PhRow[]; depths: number[] }) {
  const W = 720, H = 320, PL = 46, PR = 18, PT = 16, PB = 40;
  const iw = W - PL - PR, ih = H - PT - PB;
  const xMin = 6.8, xMax = 8.6;
  const yMaxD = 1.6;
  const sx = (v: number) => PL + ((v - xMin) / (xMax - xMin)) * iw;
  const sy = (d: number) => PT + (d / yMaxD) * ih;
  const xTicks = niceTicks(xMin, xMax, 5);
  const dateColor: Record<string, string> = {
    "2026-08-01": "#868e96",
    "2026-08-02": "#1971c2",
    "2026-08-03": "#7048e8",
    "2026-08-05": "#e8590c",
  };

  return (
    <figure className="rounded-2xl border border-slate-200 bg-white p-4">
      <div className="mb-2 flex flex-wrap items-baseline justify-between gap-2">
        <h4 className="text-sm font-semibold text-slate-800">pH 随水深变化剖面（报告表 3）</h4>
        <span className="text-xs text-slate-400">虚线=上游/下游，实线=中游</span>
      </div>
      <svg viewBox={`0 0 ${W} ${H}`} className="h-auto w-full" role="img" aria-label="pH 深度剖面">
        {xTicks.map((t) => (
          <g key={t}>
            <line x1={sx(t)} x2={sx(t)} y1={PT} y2={PT + ih} stroke="#eef2f7" />
            <text x={sx(t)} y={PT + ih + 16} textAnchor="middle" fontSize="10" className="fill-slate-400">{t}</text>
          </g>
        ))}
        {depths.map((d) => (
          <g key={d}>
            <line x1={PL} x2={W - PR} y1={sy(d)} y2={sy(d)} stroke="#e2e8f0" />
            <text x={PL - 6} y={sy(d) + 3.5} textAnchor="end" fontSize="10" className="fill-slate-500">
              {d.toFixed(1)}m
            </text>
          </g>
        ))}
        <line x1={PL} x2={PL} y1={PT} y2={PT + ih} stroke="#94a3b8" />
        <line x1={PL} x2={W - PR} y1={PT + ih} y2={PT + ih} stroke="#94a3b8" />
        <text x={PL + iw / 2} y={H - 6} textAnchor="middle" fontSize="10.5" className="fill-slate-500">pH</text>
        {rows.map((r, ri) => {
          const color = dateColor[r.date] ?? "#0b3d66";
          const dash = r.site === "中游" ? undefined : "6 3";
          const pts = r.values.map((v, i) => `${sx(v)},${sy(depths[i])}`).join(" ");
          return (
            <g key={ri}>
              <polyline points={pts} fill="none" stroke={color} strokeWidth="1.8" strokeDasharray={dash} />
              {r.values.map((v, i) => (
                <circle key={i} cx={sx(v)} cy={sy(depths[i])} r="2.4" fill="#fff" stroke={color} strokeWidth="1.5" />
              ))}
            </g>
          );
        })}
      </svg>
      <ul className="mt-1 flex flex-wrap gap-x-3 gap-y-1">
        {rows.map((r, i) => (
          <li key={i} className="inline-flex items-center gap-1.5 text-[11px] text-slate-600">
            <span className="inline-block h-0.5 w-4 rounded"
              style={{ background: dateColor[r.date] ?? "#0b3d66" }} />
            {r.date.slice(5).replace("-", "/")} {r.site}{r.note ? " *" : ""}
          </li>
        ))}
      </ul>
    </figure>
  );
}

/* ---------------- 沿程化学指标柱状图（带国标限值线） ---------------- */
type ChemSite = {
  name: string; is_inflow?: boolean; tag?: string | null;
  values: Record<string, number | null>; reported_grade: number;
};
type ChemRound = { id: string; title: string; source: string; sites: ChemSite[] };

export function TransectChart({
  round, indicator, unit, limits,
}: {
  round: ChemRound;
  indicator: string;
  unit: string;
  limits: { grade: number; value: number; label: string }[];
}) {
  const W = 720, H = 320, PL = 46, PR = 18, PT = 20, PB = 46;
  const iw = W - PL - PR, ih = H - PT - PB;
  const vals = round.sites.map((s) => s.values[indicator]);
  const present = vals.filter((v): v is number => v !== null && v !== undefined);
  const limitMax = limits.length ? Math.max(...limits.map((l) => l.value)) : 0;
  const yMax = Math.max(...present, limitMax) * 1.22 || 1;
  const sy = (v: number) => PT + ih - (v / yMax) * ih;
  const yTicks = niceTicks(0, yMax, 4);
  const band = iw / round.sites.length;
  const barW = Math.min(58, band * 0.52);

  return (
    <figure className="rounded-2xl border border-slate-200 bg-white p-4">
      <div className="mb-2 flex flex-wrap items-baseline justify-between gap-2">
        <h4 className="text-sm font-semibold text-slate-800">{round.title}</h4>
        <span className="text-xs text-slate-400">{round.source} · 单位 {unit}</span>
      </div>
      <svg viewBox={`0 0 ${W} ${H}`} className="h-auto w-full" role="img" aria-label={`${round.title} ${indicator}`}>
        {yTicks.map((t) => (
          <g key={t}>
            <line x1={PL} x2={W - PR} y1={sy(t)} y2={sy(t)} stroke="#e2e8f0" />
            <text x={PL - 6} y={sy(t) + 3.5} textAnchor="end" fontSize="10" className="fill-slate-400">{t}</text>
          </g>
        ))}
        {/* 国标限值参考线 */}
        {limits.map((l) => (
          <g key={l.grade}>
            <line x1={PL} x2={W - PR} y1={sy(l.value)} y2={sy(l.value)}
              stroke={GRADE_HEX[l.grade]} strokeWidth="1.4" strokeDasharray="7 4" opacity="0.75" />
            <text x={W - PR - 2} y={sy(l.value) - 3} textAnchor="end" fontSize="10" fontWeight="700"
              fill={GRADE_HEX[l.grade]}>
              {l.label} {l.value}
            </text>
          </g>
        ))}
        <line x1={PL} x2={W - PR} y1={PT + ih} y2={PT + ih} stroke="#94a3b8" />
        {round.sites.map((s, i) => {
          const cx = PL + band * i + band / 2;
          const v = s.values[indicator];
          if (v === null || v === undefined) {
            return (
              <g key={s.name}>
                <text x={cx} y={PT + ih - 10} textAnchor="middle" fontSize="10.5" className="fill-slate-400">未测</text>
                <text x={cx} y={PT + ih + 16} textAnchor="middle" fontSize="11" className="fill-slate-600">{s.name}</text>
                {s.tag && <text x={cx} y={PT + ih + 30} textAnchor="middle" fontSize="9" className="fill-[#e8590c]">{s.tag}</text>}
              </g>
            );
          }
          const h = (v / yMax) * ih;
          return (
            <g key={s.name}>
              <rect x={cx - barW / 2} y={sy(v)} width={barW} height={h} rx="5"
                fill={GRADE_HEX[s.reported_grade] ?? "#0e6b8a"} opacity="0.88" />
              <text x={cx} y={sy(v) - 6} textAnchor="middle" fontSize="11.5" fontWeight="700" className="fill-slate-700">
                {v}
              </text>
              <text x={cx} y={PT + ih + 16} textAnchor="middle" fontSize="11" className="fill-slate-700">{s.name}</text>
              {s.tag && <text x={cx} y={PT + ih + 30} textAnchor="middle" fontSize="9" className="fill-[#e8590c]">{s.tag}</text>}
            </g>
          );
        })}
      </svg>
      <p className="mt-1 text-[11px] leading-5 text-slate-400">
        柱体颜色为该断面报告综合水质类别（绿=Ⅲ，黄=Ⅳ，橙=Ⅴ，红=劣Ⅴ）；虚线为 GB 3838-2002 河流标准对应类别限值。
      </p>
    </figure>
  );
}
