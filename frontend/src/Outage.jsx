import { useEffect, useState } from "react";
import { API_URL } from "./config";

const pct = (v) => `${(v * 100).toFixed(1)}%`;
const pts = (v) => `${v > 0 ? "+" : ""}${(v * 100).toFixed(1)} pts`;

function Bar({ label, value, color }) {
  return (
    <div className="flex items-center gap-2 text-xs">
      <span className="w-12 text-slate-400">{label}</span>
      <div className="h-2 flex-1 rounded bg-slate-900">
        <div className={`h-2 rounded ${color}`} style={{ width: `${value * 100}%` }} />
      </div>
      <span className="w-14 text-right font-mono">{pct(value)}</span>
    </div>
  );
}

export default function Outage() {
  const [rows, setRows] = useState(null);
  const [error, setError] = useState(null);

  useEffect(() => {
    fetch(`${API_URL}/v1/reports/outage`)
      .then((r) => { if (!r.ok) throw new Error(`HTTP ${r.status}`); return r.json(); })
      .then(setRows)
      .catch((e) => setError(e.message));
  }, []);

  if (error) return <p className="mt-8 text-red-400">{error}</p>;
  if (!rows) return <p className="mt-8 text-slate-500">Loading stress-test report…</p>;

  const get = (n) => rows.find((r) => r.scenario === n);
  const base = get("baseline"), vel = get("velocity"), both = get("velocity+device"), addr = get("address");

  return (
    <section className="mt-8 space-y-6">
      <div className="rounded-xl border border-slate-800 p-4">
        <h2 className="text-xl font-semibold">Upstream feature-outage stress test</h2>
        <p className="text-xs text-slate-500">
          Each feature group set to null on out-of-time months 6–7; threshold stays frozen at the month-5 value.
        </p>
        <div className="mt-4 space-y-4">
          {rows.map((r) => (
            <div key={r.scenario} className="rounded-lg bg-slate-900/50 p-3">
              <div className="mb-2 flex justify-between text-sm">
                <span className="font-mono">
                  {r.scenario}
                  {r.dropped > 0 && <span className="text-slate-500"> ({r.dropped} features dropped)</span>}
                </span>
                {r.dropped > 0 && (
                  <span className="text-xs text-slate-400">recall {pts(r.recall_delta)} · FPR {pts(r.fpr_delta)}</span>
                )}
              </div>
              <Bar label="Recall" value={r.recall} color="bg-emerald-500" />
              <Bar label="FPR" value={r.fpr} color="bg-red-500" />
            </div>
          ))}
        </div>
      </div>

      <div className="grid gap-4 md:grid-cols-2">
        <div className="rounded-xl border border-red-900 p-4">
          <h3 className="font-semibold text-red-300">Loud failure — review-queue flood</h3>
          <p className="mt-2 text-sm text-slate-300">
            Velocity feed down: FPR {pct(base.fpr)} → {pct(vel.fpr)}; velocity + device down: {pct(both.fpr)}.
            Recall rises only because nearly everyone gets flagged — not a real improvement.
          </p>
        </div>
        <div className="rounded-xl border border-amber-900 p-4">
          <h3 className="font-semibold text-amber-300">Silent failure — missed fraud</h3>
          <p className="mt-2 text-sm text-slate-300">
            Address feed down: recall {pts(addr.recall_delta)} while FPR stays at {pct(addr.fpr)} — invisible to
            FPR-only monitoring. Mitigations: strict schema fails closed on nulls; alert on live review-rate and PSI.
          </p>
        </div>
      </div>
    </section>
  );
}
