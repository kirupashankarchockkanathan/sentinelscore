import { useEffect, useState } from "react";
import { API_URL } from "./config";
import Scorer from "./Scorer";

export default function App() {
  const [health, setHealth] = useState(null);
  const [error, setError] = useState(null);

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
        {error && <span className="text-red-400">API unreachable: {error}</span>}
        {!error && !health && (
          <span className="text-amber-300">Waking the API (free-tier cold start can take ~50 s)…</span>
        )}
        {health && (
          <span className="text-emerald-400">
            API {health.status} · model {health.threshold_version}
          </span>
        )}
      </div>
      <Scorer />
    </main>
  );
}
