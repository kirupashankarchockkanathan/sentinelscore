import { useEffect, useState } from "react";
import { API_URL } from "./config";

const psiColor = (v) =>
  v > 0.25 ? "bg-red-500/70" : v > 0.1 ? "bg-amber-500/60" : "bg-emerald-500/25";

export default function Monitor() {
  const [drift, setDrift] = useState(null);
  const [fair, setFair] = useState(null);
  const [live, setLive] = useState(null);
  const [error, setError] = useState(null);

  useEffect(() => {
    const get = (p) =>
      fetch(`${API_URL}${p}`).then((r) => {
        if (!r.ok) throw new Error(`${p}: HTTP ${r.status}`);
        return r.json();
      });
    Promise.all([get("/v1/reports/drift"), get("/v1/reports/fairness"), get("/v1/monitoring/summary")])
      .then(([d, f, s]) => { setDrift(d); setFair(f); setLive(s); })
      .catch((e) => setError(e.message));
  }, []);

  if (error) return <p className="mt-8 text-red-400">{error}</p>;
  if (!drift) return <p className="mt-8 text-slate-500">Loading monitoring reports… (API may be waking)</p>;

  const months = [...new Set(drift.map((r) => r.month))].sort((a, b) => a - b);
  const byFeature = {};
  drift.forEach((r) => { (byFeature[r.feature] ??= {})[r.month] = r.psi; });
  const top = Object.entries(byFeature)
    .sort((a, b) => Math.max(...Object.values(b[1])) - Math.max(...Object.values(a[1])))
    .slice(0, 10);

  const cards = [
    ["Live scored events", live.events ?? "—"],
    ["Live review rate", live.review_rate != null ? `${(live.review_rate * 100).toFixed(1)}%` : "—"],
    ["Latency p50", live.latency_p50_ms != null ? `${live.latency_p50_ms} ms` : "—"],
    ["Latency p95", live.latency_p95_ms != null ? `${live.latency_p95_ms} ms` : "—"],
  ];

  return (
    <section className="mt-8 space-y-6">
      <div className="grid gap-4 md:grid-cols-4">
        {cards.map(([k, v]) => (
          <div key={k} className="rounded-xl border border-slate-800 p-4">
            <p className="text-xs text-slate-500">{k}</p>
            <p className="mt-1 text-2xl font-semibold">{v}</p>
          </div>
        ))}
      </div>

      <div className="rounded-xl border border-slate-800 p-4">
        <h2 className="text-xl font-semibold">Month-over-month PSI drift (top 10 features)</h2>
        <p className="text-xs text-slate-500">Green &lt; 0.10 stable · amber 0.10–0.25 moderate · red &gt; 0.25 major shift</p>
        <div className="mt-3 overflow-x-auto">
          <table className="w-full text-sm">
            <thead>
              <tr className="text-slate-400">
                <th className="p-2 text-left font-normal">feature</th>
                {months.map((m) => <th key={m} className="p-2 font-normal">M{m - 1}→M{m}</th>)}
              </tr>
            </thead>
            <tbody>
              {top.map(([f, vals]) => (
                <tr key={f}>
                  <td className="p-2 font-mono text-xs">{f}</td>
                  {months.map((m) => (
                    <td key={m} className={`p-2 text-center font-mono text-xs ${psiColor(vals[m])}`}>
                      {vals[m].toFixed(2)}
                    </td>
                  ))}
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </div>

      <div className="grid gap-4 md:grid-cols-3">
        {Object.entries(fair).map(([attr, r]) => {
          const maxFpr = Math.max(...r.groups.map((g) => g.fpr));
          return (
            <div key={attr} className="rounded-xl border border-slate-800 p-4">
              <div className="flex items-center justify-between">
                <h3 className="font-semibold capitalize">{attr} — FPR parity</h3>
                <span className={`rounded-full px-2 py-0.5 text-xs font-semibold ${
                  r.verdict === "PASS" ? "bg-emerald-500/20 text-emerald-300" : "bg-red-500/20 text-red-300"}`}>
                  {r.parity_ratio.toFixed(2)} {r.verdict}
                </span>
              </div>
              <div className="mt-3 space-y-2">
                {r.groups.map((g) => (
                  <div key={g.group} className="flex items-center gap-2 text-xs">
                    <span className="w-12 font-mono">{g.group}</span>
                    <div className="h-2 flex-1 rounded bg-slate-900">
                      <div className="h-2 rounded bg-indigo-500" style={{ width: `${(g.fpr / maxFpr) * 100}%` }} />
                    </div>
                    <span className="w-14 text-right font-mono">{(g.fpr * 100).toFixed(1)}%</span>
                  </div>
                ))}
              </div>
              <p className="mt-2 text-xs text-slate-500">Honest applicants wrongly flagged, per group. 4/5ths rule: parity ≥ 0.80.</p>
            </div>
          );
        })}
      </div>
    </section>
  );
}
