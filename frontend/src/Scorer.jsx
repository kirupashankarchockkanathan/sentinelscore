import { useState } from "react";
import { API_URL } from "./config";
import samples from "./samples.json";

export default function Scorer() {
  const [text, setText] = useState(JSON.stringify(samples[0].payload, null, 2));
  const [result, setResult] = useState(null);
  const [error, setError] = useState(null);
  const [loading, setLoading] = useState(false);

  function pick(i) {
    setText(JSON.stringify(samples[i].payload, null, 2));
    setResult(null);
    setError(null);
  }

  async function score() {
    setLoading(true); setError(null); setResult(null);
    try {
      const res = await fetch(`${API_URL}/v1/score`, {
        method: "POST", headers: { "Content-Type": "application/json" }, body: text,
      });
      const body = await res.json();
      if (res.status === 422) {
        throw new Error("Rejected by strict schema → " +
          body.detail.map((d) => `${d.loc.at(-1)}: ${d.msg}`).join("; "));
      }
      if (!res.ok) throw new Error(`HTTP ${res.status}`);
      setResult(body);
    } catch (e) { setError(e.message); } finally { setLoading(false); }
  }

  const maxAbs = result ? Math.max(...result.top_drivers.map((d) => Math.abs(d.contribution))) : 1;

  return (
    <section className="mt-8 grid gap-6 md:grid-cols-2">
      <div className="rounded-xl border border-slate-800 p-4">
        <h2 className="text-xl font-semibold">Application Risk Scorer</h2>
        <div className="mt-3 flex flex-wrap gap-2">
          {samples.map((s, i) => (
            <button key={s.label} onClick={() => pick(i)}
              className="rounded-lg bg-slate-800 px-3 py-1 text-sm hover:bg-slate-700">{s.label}</button>
          ))}
        </div>
        <textarea value={text} onChange={(e) => setText(e.target.value)} spellCheck={false}
          className="mt-3 h-72 w-full rounded-lg bg-slate-900 p-3 font-mono text-xs text-slate-300" />
        <button onClick={score} disabled={loading}
          className="mt-3 rounded-lg bg-indigo-600 px-4 py-2 font-medium hover:bg-indigo-500 disabled:opacity-50">
          {loading ? "Scoring… (first call may take ~50 s while the API wakes)" : "Score application"}
        </button>
      </div>

      <div className="rounded-xl border border-slate-800 p-4">
        <h2 className="text-xl font-semibold">Decision &amp; TreeSHAP drivers</h2>
        {error && <p className="mt-3 text-red-400">{error}</p>}
        {!result && !error && <p className="mt-3 text-slate-500">Pick a sample and click Score.</p>}
        {result && (
          <>
            <div className="mt-3 flex items-center gap-4">
              <span className="text-4xl font-bold">{(result.fraud_probability * 100).toFixed(2)}%</span>
              <span className={`rounded-full px-3 py-1 text-sm font-semibold ${
                result.decision === "REVIEW" ? "bg-red-500/20 text-red-300" : "bg-emerald-500/20 text-emerald-300"}`}>
                {result.decision}
              </span>
            </div>
            <p className="mt-1 text-xs text-slate-500">
              threshold {result.threshold_version} · server latency {result.latency_ms} ms
            </p>
            <div className="mt-5 space-y-2">
              {result.top_drivers.map((d) => (
                <div key={d.feature} className="flex items-center gap-3 text-sm">
                  <span className="w-56 truncate font-mono text-xs text-slate-300">{d.feature}</span>
                  <div className="h-3 flex-1 rounded bg-slate-900">
                    <div className={`h-3 rounded ${d.contribution > 0 ? "bg-red-500" : "bg-emerald-500"}`}
                      style={{ width: `${(Math.abs(d.contribution) / maxAbs) * 100}%` }} />
                  </div>
                  <span className="w-16 text-right font-mono text-xs">
                    {d.contribution > 0 ? "+" : ""}{d.contribution.toFixed(3)}
                  </span>
                </div>
              ))}
            </div>
            <p className="mt-3 text-xs text-slate-500">
              Red pushes toward fraud, green away (log-odds, exact TreeSHAP via LightGBM pred_contrib).
            </p>
          </>
        )}
      </div>
    </section>
  );
}
