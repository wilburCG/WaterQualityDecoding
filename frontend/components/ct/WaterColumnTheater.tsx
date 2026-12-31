"use client";

/* 小河 CT 数字档案 · 动态影像馆（一）
 * 垂向「水体 CT 切片」：时间 × 深度。
 * 数据与报告图 3/图 4 同源（4 时刻 × 4 深度），但以连续色场切片 + 动画表达，
 * 而不是重复折线图。帧间插值仅用于可视化，界面明确标注，不冒充连续监测。
 */

import { useEffect, useMemo, useRef, useState } from "react";

type CurveSeries = { depth: string; depth_m: number; values: number[] };

const KEY_TIMES = [10, 15, 17, 20];
const DEPTHS = [0.1, 0.5, 1.0, 1.5];
const MAX_DEPTH = 1.6;
const FULL_SWEEP_MS = 16000;

type RGB = [number, number, number];
type Scale = { min: number; max: number; stops: [number, RGB][] };

const TEMP_SCALE: Scale = {
  min: 31.5, max: 34.2,
  stops: [
    [31.5, [30, 96, 145]],
    [32.1, [42, 147, 213]],
    [32.7, [116, 192, 252]],
    [33.3, [255, 212, 59]],
    [33.8, [247, 103, 7]],
    [34.2, [217, 72, 15]],
  ],
};

const DO_SCALE: Scale = {
  min: 0, max: 9.5,
  stops: [
    [0, [185, 28, 28]],
    [1, [234, 88, 12]],
    [2.5, [245, 159, 0]],
    [4.5, [18, 184, 134]],
    [7, [25, 113, 194]],
    [9.5, [11, 61, 102]],
  ],
};

function lerp(a: number, b: number, f: number) {
  return a + (b - a) * f;
}

function scaleColor(scale: Scale, v: number): string {
  const x = Math.max(scale.min, Math.min(scale.max, v));
  const stops = scale.stops;
  for (let i = 0; i < stops.length - 1; i++) {
    const [v0, c0] = stops[i];
    const [v1, c1] = stops[i + 1];
    if (x >= v0 && x <= v1) {
      const f = v1 === v0 ? 0 : (x - v0) / (v1 - v0);
      const r = Math.round(lerp(c0[0], c1[0], f));
      const g = Math.round(lerp(c0[1], c1[1], f));
      const b = Math.round(lerp(c0[2], c1[2], f));
      return `rgb(${r},${g},${b})`;
    }
  }
  const c = x <= scale.min ? stops[0][1] : stops[stops.length - 1][1];
  return `rgb(${c[0]},${c[1]},${c[2]})`;
}

function gradientCss(scale: Scale): string {
  const parts = scale.stops.map(([v, c]) => {
    const pct = (((v - scale.min) / (scale.max - scale.min)) * 100).toFixed(1);
    return `rgb(${c[0]},${c[1]},${c[2]}) ${pct}%`;
  });
  return `linear-gradient(90deg, ${parts.join(",")})`;
}

/* pos: 0..3 的连续关键帧位置；matrix[depthIndex][keyIndex] */
function interpolateFrame(matrix: number[][], pos: number): number[] {
  const i = Math.max(0, Math.min(KEY_TIMES.length - 2, Math.floor(pos)));
  const f = pos - i;
  return matrix.map((row) => lerp(row[i], row[i + 1], f));
}

function hourAt(pos: number): number {
  const i = Math.max(0, Math.min(KEY_TIMES.length - 2, Math.floor(pos)));
  const f = pos - i;
  return lerp(KEY_TIMES[i], KEY_TIMES[i + 1], f);
}

function interpDepth(depthValues: number[], depth: number): number {
  if (depth <= DEPTHS[0]) return depthValues[0];
  if (depth >= DEPTHS[DEPTHS.length - 1]) return depthValues[depthValues.length - 1];
  for (let i = 0; i < DEPTHS.length - 1; i++) {
    if (depth >= DEPTHS[i] && depth <= DEPTHS[i + 1]) {
      const f = (depth - DEPTHS[i]) / (DEPTHS[i + 1] - DEPTHS[i]);
      return lerp(depthValues[i], depthValues[i + 1], f);
    }
  }
  return depthValues[0];
}

type MetricKey = "temp" | "do";

export default function WaterColumnTheater({
  times,
  tempSeries,
  doSeries,
}: {
  times: number[];
  tempSeries: CurveSeries[];
  doSeries: CurveSeries[];
}) {
  const [metric, setMetric] = useState<MetricKey>("temp");
  const [pos, setPos] = useState(0);
  const [playing, setPlaying] = useState(true);
  const posRef = useRef(0);
  const rafRef = useRef<number | null>(null);
  const lastTsRef = useRef<number | null>(null);

  const matrix = useMemo(() => {
    const src = metric === "temp" ? tempSeries : doSeries;
    return DEPTHS.map((d) => {
      const hit = src.find((s) => Math.abs(s.depth_m - d) < 0.01);
      return hit ? hit.values : [0, 0, 0, 0];
    });
  }, [metric, tempSeries, doSeries]);

  const scale = metric === "temp" ? TEMP_SCALE : DO_SCALE;
  const digits = metric === "temp" ? 1 : 2;
  const unit = metric === "temp" ? "℃" : "mg/L";

  useEffect(() => {
    const reduce = typeof window !== "undefined"
      && window.matchMedia?.("(prefers-reduced-motion: reduce)").matches;
    if (reduce) setPlaying(false);
  }, []);

  useEffect(() => {
    if (!playing) {
      if (rafRef.current !== null) cancelAnimationFrame(rafRef.current);
      lastTsRef.current = null;
      return;
    }
    const tick = (ts: number) => {
      if (lastTsRef.current === null) lastTsRef.current = ts;
      const dt = ts - lastTsRef.current;
      lastTsRef.current = ts;
      let next = posRef.current + (dt / FULL_SWEEP_MS) * (KEY_TIMES.length - 1);
      if (next >= KEY_TIMES.length - 1) next = next % (KEY_TIMES.length - 1);
      posRef.current = next;
      setPos(next);
      rafRef.current = requestAnimationFrame(tick);
    };
    rafRef.current = requestAnimationFrame(tick);
    return () => {
      if (rafRef.current !== null) cancelAnimationFrame(rafRef.current);
      lastTsRef.current = null;
    };
  }, [playing]);

  const seek = (p: number) => {
    posRef.current = p;
    setPos(p);
  };

  const frameValues = useMemo(() => interpolateFrame(matrix, pos), [matrix, pos]);
  const hour = hourAt(pos);
  const hh = Math.floor(hour);
  const mm = Math.round((hour - hh) * 60);
  const timeLabel = `${String(hh).padStart(2, "0")}:${String(mm).padStart(2, "0")}`;
  const isNight = hour >= 18.6;
  const nightFactor = Math.max(0, Math.min(1, (hour - 17) / 3));

  /* 当前帧相邻深度间梯度最大的层 */
  const maxGrad = useMemo(() => {
    let best = { pair: 0, mag: -1, mid: 0.3 };
    for (let i = 0; i < DEPTHS.length - 1; i++) {
      const mag = Math.abs(frameValues[i] - frameValues[i + 1]);
      if (mag > best.mag) {
        best = { pair: i, mag, mid: (DEPTHS[i] + DEPTHS[i + 1]) / 2 };
      }
    }
    return best;
  }, [frameValues]);

  const spread = Math.max(...frameValues) - Math.min(...frameValues);
  const mixFactor = metric === "temp"
    ? Math.max(0, Math.min(1, 1 - spread / 2.2))
    : nightFactor;

  const interpretation = metric === "temp"
    ? (hour < 13.5
      ? "上午表层先受热，水体开始出现垂向温差。"
      : hour < 16
        ? "午后太阳辐射最强，表层与底层温差逐渐拉大。"
        : hour < 18.6
          ? "17 时热分层最强：表层 34.0℃、底层 31.8℃，表底温差 2.2℃。"
          : "日落后表层快速降温；20 时四个深度均为 32.1℃，分层消失、上下水体混合，底层悬浮物易随水上浮。")
    : (hour < 13.5
      ? "上午光合作用逐步增强，表层溶解氧快速上升，底层仍偏低。"
      : hour < 16
        ? "午后产氧旺盛，表层 DO 持续升高，垂向差异显著。"
        : hour < 18.6
          ? "17 时表层 DO 达 9.14 mg/L，而 1.5 m 底层仅 1.29 mg/L。"
          : "日落后光合作用停止、呼吸与耗氧持续，20 时全柱 DO 仅 0.13–0.25 mg/L，整柱接近缺氧。");

  /* 柱体几何 */
  const COL_X = 132;
  const COL_W = 168;
  const TOP = 84;
  const BOTTOM = 404;
  const heightOf = (d: number) => TOP + (d / MAX_DEPTH) * (BOTTOM - TOP);
  const strips = 56;

  const particles = useMemo(
    () => Array.from({ length: 16 }, (_, i) => ({
      x: COL_X + 14 + ((i * 37) % (COL_W - 28)),
      dur: 3.2 + ((i * 13) % 26) / 10,
      delay: -((i * 7) % 40) / 10,
      r: 1.6 + ((i * 5) % 3) * 0.7,
    })),
    [],
  );

  return (
    <figure className="rounded-2xl border border-slate-200 bg-white p-4 sm:p-5">
      <style>{`
        @keyframes wct-rise {
          0% { transform: translateY(0); opacity: 0; }
          12% { opacity: .85; }
          88% { opacity: .55; }
          100% { transform: translateY(-300px); opacity: 0; }
        }
        @keyframes wct-flow-x {
          to { stroke-dashoffset: -240; }
        }
        .wct-particle { animation-name: wct-rise; animation-timing-function: linear; animation-iteration-count: infinite; }
        @media (prefers-reduced-motion: reduce) { .wct-particle { animation: none !important; } }
      `}</style>

      <div className="flex flex-wrap items-baseline justify-between gap-2">
        <h4 className="text-[15px] font-bold text-slate-800">
          🎬 水体 CT 切片剧场：{metric === "temp" ? "水温" : "溶解氧"} × 深度 × 时间
        </h4>
        <span className="rounded-full bg-amber-50 px-2.5 py-0.5 text-[10.5px] font-semibold text-amber-700">
          4 个实测时刻 · 帧间线性插值演示
        </span>
      </div>

      {/* 控制条 */}
      <div className="mt-3 flex flex-wrap items-center gap-2">
        <div className="flex overflow-hidden rounded-lg border border-slate-200">
          {([["temp", "🌡️ 水温"], ["do", "🫧 溶解氧 O₂"]] as [MetricKey, string][]).map(([k, label]) => (
            <button key={k} type="button" onClick={() => setMetric(k)}
              className={`px-3 py-1.5 text-xs font-semibold transition ${metric === k ? "bg-[#0b3d66] text-white" : "bg-white text-slate-600 hover:bg-slate-50"}`}>
              {label}
            </button>
          ))}
        </div>
        <button type="button" onClick={() => setPlaying((p) => !p)}
          className="rounded-lg bg-[#12939a] px-4 py-1.5 text-xs font-bold text-white shadow-sm transition hover:bg-[#0e7d83]">
          {playing ? "⏸ 暂停" : "▶ 播放"}
        </button>
        <div className="flex items-center gap-1">
          {times.map((t, i) => (
            <button key={t} type="button" onClick={() => { setPlaying(false); seek(i); }}
              className={`rounded-full px-2.5 py-1 text-[11px] font-semibold transition ${Math.abs(pos - i) < 0.5 ? "bg-[#0b3d66] text-white" : "bg-slate-100 text-slate-500 hover:bg-slate-200"}`}>
              {t}:00
            </button>
          ))}
        </div>
        <input type="range" min={0} max={3} step={0.001} value={pos}
          onChange={(e) => { setPlaying(false); seek(Number(e.target.value)); }}
          className="min-w-[140px] flex-1 accent-[#12939a]" aria-label="时间轴" />
      </div>

      <div className="mt-3 grid gap-4 lg:grid-cols-[minmax(0,1fr)_270px]">
        {/* 切片场景 */}
        <svg viewBox="0 0 520 452" className="h-auto w-full rounded-xl bg-gradient-to-b from-[#eaf6fb] via-[#f4fafc] to-white"
          role="img" aria-label={`${metric === "temp" ? "水温" : "溶解氧"}水体深度切片，当前 ${timeLabel}`}>
          <defs>
            <clipPath id="wct-column-clip">
              <rect x={COL_X} y={TOP} width={COL_W} height={BOTTOM - TOP} rx="16" />
            </clipPath>
          </defs>

          {/* 天空中的太阳 / 月亮 */}
          {isNight ? (
            <g>
              <circle cx="452" cy="46" r="15" fill="#f1f5f9" stroke="#cbd5e1" strokeWidth="2" />
              <circle cx="458" cy="42" r="13" fill="#eaf6fb" />
              <text x="42" y="52" fontSize="26" fontWeight="800" fill="#0b3d66">{timeLabel}</text>
              <text x="42" y="70" fontSize="11" fill="#64748b">日落后 · 混合期</text>
            </g>
          ) : (
            <g>
              <circle cx="452" cy="46" r="16" fill="#ffd43b" opacity="0.9" />
              {[0, 45, 90, 135, 180, 225, 270, 315].map((a) => (
                <line key={a} x1="452" y1="22" x2="452" y2="16" stroke="#f59f00" strokeWidth="2.4" strokeLinecap="round"
                  transform={`rotate(${a} 452 46)`} />
              ))}
              <text x="42" y="52" fontSize="26" fontWeight="800" fill="#0b3d66">{timeLabel}</text>
              <text x="42" y="70" fontSize="11" fill="#64748b">白天 · 分层期</text>
            </g>
          )}

          {/* 深度轴 */}
          <line x1={COL_X - 14} y1={TOP} x2={COL_X - 14} y2={BOTTOM} stroke="#94a3b8" strokeWidth="1.4" />
          {DEPTHS.map((d) => (
            <g key={d}>
              <line x1={COL_X - 19} x2={COL_X - 9} y1={heightOf(d)} y2={heightOf(d)} stroke="#94a3b8" strokeWidth="1.4" />
              <text x={COL_X - 24} y={heightOf(d) + 4} textAnchor="end" fontSize="11" fontWeight="600" fill="#475569">
                {d.toFixed(1)}m
              </text>
            </g>
          ))}

          {/* 水体色场（分段插值） */}
          <g clipPath="url(#wct-column-clip)">
            {Array.from({ length: strips }, (_, i) => {
              const d0 = (i / strips) * MAX_DEPTH;
              const d1 = ((i + 1) / strips) * MAX_DEPTH;
              const v = interpDepth(frameValues, (d0 + d1) / 2);
              return (
                <rect key={i} x={COL_X} y={heightOf(d0)} width={COL_W}
                  height={heightOf(d1) - heightOf(d0) + 0.6} fill={scaleColor(scale, v)} />
              );
            })}
            {/* 混合颗粒 */}
            {particles.map((p, i) => (
              <circle key={i} className="wct-particle" cx={p.x} cy={BOTTOM - 8} r={p.r}
                fill="#ffffff" opacity={0.5 * (0.25 + mixFactor * 0.75)}
                style={{ animationDuration: `${p.dur / (0.5 + mixFactor)}s`, animationDelay: `${p.delay}s` }} />
            ))}
          </g>

          {/* 柱体边框 + 水面 */}
          <rect x={COL_X} y={TOP} width={COL_W} height={BOTTOM - TOP} rx="16"
            fill="none" stroke="#0b3d66" strokeOpacity="0.35" strokeWidth="1.6" />
          <path d={`M${COL_X + 4} ${TOP + 4} q 10 -6 20 0 t 20 0 t 20 0 t 20 0 t 20 0 t 20 0 t 20 0 t 20 0`}
            fill="none" stroke="#ffffff" strokeWidth="2" opacity="0.8" />

          {/* 梯度最大层虚线 */}
          {maxGrad.mag > 0.12 && (
            <g>
              <line x1={COL_X + 4} x2={COL_X + COL_W - 4} y1={heightOf(maxGrad.mid)} y2={heightOf(maxGrad.mid)}
                stroke="#ffffff" strokeWidth="1.6" strokeDasharray="6 4" opacity="0.95" />
              <text x={COL_X + COL_W / 2} y={heightOf(maxGrad.mid) - 5} textAnchor="middle" fontSize="10" fontWeight="700"
                fill="#0b3d66" stroke="#ffffff" strokeWidth="3" paintOrder="stroke">
                {metric === "temp" ? "温跃层（梯度最大）" : "氧梯度最大层"}
              </text>
            </g>
          )}

          {/* 传感器点 + 数值 */}
          {DEPTHS.map((d, i) => {
            const y = heightOf(d);
            const v = frameValues[i];
            return (
              <g key={d}>
                <circle cx={COL_X + COL_W / 2} cy={y} r="6.5" fill="#ffffff" stroke="#0b3d66" strokeWidth="2.2" />
                <circle cx={COL_X + COL_W / 2} cy={y} r="2.4" fill={scaleColor(scale, v)} />
                <text x={COL_X + COL_W + 12} y={y - 2} fontSize="13" fontWeight="800" fill="#0f172a">
                  {v.toFixed(digits)}
                </text>
                <text x={COL_X + COL_W + 12} y={y + 12} fontSize="9.5" fill="#94a3b8">{unit}</text>
              </g>
            );
          })}

          {/* 混合标记（置于 1.0m 与 1.5m 传感器之间，避免遮挡测点） */}
          {mixFactor > 0.55 && (
            <g>
              <rect x={COL_X + 24} y={BOTTOM - 74} width={COL_W - 48} height="22" rx="11"
                fill="#0b3d66" opacity="0.85" />
              <text x={COL_X + COL_W / 2} y={BOTTOM - 59} textAnchor="middle" fontSize="11.5" fontWeight="700" fill="#ffffff">
                ↕ 上下混合
              </text>
            </g>
          )}

          {/* 底部深度注释 */}
          <text x={COL_X + COL_W / 2} y={BOTTOM + 20} textAnchor="middle" fontSize="10.5" fill="#64748b">
            中游断面 · 水深约 1.6 m（深度轴放大显示）
          </text>
        </svg>

        {/* 侧栏读数与解释 */}
        <aside className="flex flex-col gap-3">
          <div className="rounded-xl bg-slate-50 p-3.5">
            <p className="text-[11px] font-semibold uppercase tracking-wider text-slate-400">当前帧（插值）</p>
            <p className="mt-0.5 text-2xl font-black text-[#0b3d66]">{timeLabel}</p>
            <div className="mt-2 space-y-1.5">
              {DEPTHS.map((d, i) => (
                <div key={d} className="flex items-center justify-between text-[12.5px]">
                  <span className="flex items-center gap-1.5 text-slate-500">
                    <span className="inline-block h-2.5 w-2.5 rounded-full" style={{ background: scaleColor(scale, frameValues[i]) }} />
                    {d.toFixed(1)} m
                  </span>
                  <span className="font-bold tabular-nums text-slate-800">
                    {frameValues[i].toFixed(digits)} <span className="text-[10px] font-normal text-slate-400">{unit}</span>
                  </span>
                </div>
              ))}
            </div>
          </div>

          <div className="rounded-xl border border-[#12939a]/25 bg-[#e6f7f7]/70 p-3.5">
            <p className="text-[12.5px] font-semibold leading-6 text-[#0b5c66]">{interpretation}</p>
          </div>

          <div className="rounded-xl border border-slate-200 p-3.5">
            <p className="mb-1.5 text-[11px] font-semibold text-slate-500">
              {metric === "temp" ? "水温色标（℃）" : "溶解氧色标（mg/L）"}
            </p>
            <div className="h-3 w-full rounded-full" style={{ background: gradientCss(scale) }} />
            <div className="mt-1 flex justify-between text-[10px] tabular-nums text-slate-400">
              <span>{scale.min}</span>
              <span>{(scale.min + scale.max) / 2}</span>
              <span>{scale.max}</span>
            </div>
          </div>

          <p className="text-[10.5px] leading-5 text-slate-400">
            说明：原始数据仅 10/15/17/20 时四个时刻，动画在相邻时刻与相邻实测深度之间做线性插值，
            用于呈现「分层—混合」的连续过程，不代表逐时连续监测；精确数值以报告图 3、图 4 及下方折线为准。
          </p>
        </aside>
      </div>
    </figure>
  );
}
