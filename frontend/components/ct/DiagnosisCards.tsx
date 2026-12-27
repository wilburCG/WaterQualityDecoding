"use client";

/* 诊断卡渲染：证据 / 依据出处 / 建议 三段式（P1 可解释诊断官）。 */

export type Finding = {
  id: string;
  severity: "critical" | "warning" | "good" | "info";
  icon?: string;
  title: string;
  conclusion: string;
  evidence?: { label: string; value: string; source?: string }[];
  basis?: string[];
  advice?: string[];
};

const STYLE: Record<Finding["severity"], { ring: string; badge: string; label: string; dot: string }> = {
  critical: { ring: "border-red-200", badge: "bg-red-50 text-red-700 border-red-200", label: "重点风险", dot: "#dc2626" },
  warning: { ring: "border-amber-200", badge: "bg-amber-50 text-amber-800 border-amber-200", label: "机理提示", dot: "#d97706" },
  good: { ring: "border-emerald-200", badge: "bg-emerald-50 text-emerald-700 border-emerald-200", label: "积极发现", dot: "#059669" },
  info: { ring: "border-sky-200", badge: "bg-sky-50 text-sky-700 border-sky-200", label: "待续研究", dot: "#0284c7" },
};

export default function DiagnosisCards({ findings }: { findings: Finding[] }) {
  return (
    <div className="grid gap-4 lg:grid-cols-2">
      {findings.map((f) => {
        const s = STYLE[f.severity] ?? STYLE.info;
        return (
          <article key={f.id} className={`flex flex-col rounded-2xl border bg-white p-5 shadow-sm ${s.ring}`}>
            <div className="flex items-start gap-3">
              <span className="mt-1.5 h-2.5 w-2.5 shrink-0 rounded-full" style={{ background: s.dot }} />
              <div>
                <span className={`inline-block rounded-full border px-2 py-0.5 text-[10.5px] font-semibold ${s.badge}`}>
                  {s.label}
                </span>
                <h3 className="mt-1.5 text-[15px] font-bold leading-6 text-slate-800">{f.title}</h3>
              </div>
            </div>
            <p className="mt-2 text-[13px] leading-7 text-slate-600">{f.conclusion}</p>

            {f.evidence && f.evidence.length > 0 && (
              <div className="mt-3 rounded-xl bg-slate-50 p-3">
                <p className="text-[11px] font-bold tracking-wider text-slate-400">数据证据</p>
                <ul className="mt-1.5 space-y-1">
                  {f.evidence.map((e, i) => (
                    <li key={i} className="flex flex-wrap items-baseline gap-x-2 text-[12.5px]">
                      <span className="text-slate-500">{e.label}</span>
                      <span className="font-semibold text-slate-800">{e.value}</span>
                      {e.source && <span className="rounded bg-white px-1.5 py-px text-[10.5px] text-brand">{e.source}</span>}
                    </li>
                  ))}
                </ul>
              </div>
            )}

            {f.basis && f.basis.length > 0 && (
              <div className="mt-3">
                <p className="text-[11px] font-bold tracking-wider text-slate-400">依据与出处</p>
                <ul className="mt-1 list-disc space-y-1 pl-4 text-[12px] leading-6 text-slate-500">
                  {f.basis.map((b, i) => <li key={i}>{b}</li>)}
                </ul>
              </div>
            )}

            {f.advice && f.advice.length > 0 && (
              <div className="mt-3 border-t border-dashed border-slate-200 pt-3">
                <p className="text-[11px] font-bold tracking-wider text-slate-400">行动 / 研究建议</p>
                <ul className="mt-1 list-disc space-y-1 pl-4 text-[12px] leading-6 text-slate-600">
                  {f.advice.map((a, i) => <li key={i}>{a}</li>)}
                </ul>
              </div>
            )}
          </article>
        );
      })}
    </div>
  );
}
