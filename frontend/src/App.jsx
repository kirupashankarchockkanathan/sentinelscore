import { useEffect, useState } from "react";
import { API_URL } from "./config";
import Scorer from "./Scorer";
import Monitor from "./Monitor";
import Outage from "./Outage";

const TABS = [["scorer", "Risk Scorer"], ["monitor", "Drift & Fairness"], ["outage", "Outage Stress Test"]];

export default function App() {
  const [health, setHealth] = useState(null);
  const [error, setError] = useState(null);
  const [tab, setTab] = useState("scorer");

  useEffect(() => {
    fetch(`${API_URL}/health`)
      .then((r) => r.json())
      .then(setHealth)
      .catch((e) => setError(String(e)));
  }, []);

  return (
    <main className="min-h-screen bg-slate-950 text-slate-100 p-8">
      <h1 className="text-3xl font-bold">SentinelScore</h1>
      <p className="text-slate-400 mt-1">
        Temporal fraud scoring · TreeSHAP explanations · drift &amp; fairness monitoring
      </p>
      <div className="mt-6 inline-block rounded-xl border border-slate-800 p-4">
        {error && <span className="text-amber-300">Health check failed or blocked ({error}). If scoring below works, a browser ad-blocker is likely blocking /health.</span>}
        {!error && !health && (
          <span className="text-amber-300">Waking the API (free-tier cold start can take ~50 s)…</span>
        )}
        {health && (
          <span className="text-emerald-400">API {health.status} · model {health.threshold_version}</span>
        )}
      </div>
      <nav className="mt-6 flex gap-2">
        {TABS.map(([id, label]) => (
          <button key={id} onClick={() => setTab(id)}
            className={`rounded-lg px-4 py-2 text-sm ${tab === id ? "bg-indigo-600" : "bg-slate-800 hover:bg-slate-700"}`}>
            {label}
          </button>
        ))}
      </nav>
      {tab === "scorer" && <Scorer />}
      {tab === "monitor" && <Monitor />}
      {tab === "outage" && <Outage />}
    </main>
  );
}
