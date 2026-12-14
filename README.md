# SentinelScore

**Temporal bank-account fraud scoring with exact TreeSHAP explanations, drift/fairness monitoring and a feature-outage stress test — deployed end to end on a $0 stack.**

🌐 **Live dashboard:** https://sentinelscore.vercel.app  
⚙️ **Live API:** https://sentinelscore-api.onrender.com/health ([OpenAPI docs](https://sentinelscore-api.onrender.com/docs))  
✅ CI: pytest quality gate + Docker build with an automated **RAM gate (< 250 MiB)** on every push

> ⏱️ The API runs on Render's free tier and sleeps after 15 min idle — the first request can take ~50 s while it wakes.  
> 🛡️ Some ad-blockers block cross-site `/health` calls (`ERR_BLOCKED_BY_CLIENT`); if the status box is amber but scoring works, that is why.

---

## Results (out-of-time test: months 6–7, never seen in training or threshold tuning)

Operating point: **Recall at 5% FPR** — the bank flags at most ~5 in 100 legitimate applicants. The threshold is chosen on **month 5** and then **frozen**.

| Model | Recall @ threshold | FPR | Precision | ROC-AUC | PR-AUC |
|---|---|---|---|---|---|
| Logistic Regression (baseline) | 0.495 | 4.97% | 12.4% | 0.875 | 0.157 |
| **LightGBM (deployed)** | **0.571** | 5.78% ⚠️ | 12.3% | **0.891** | **0.187** |

- Data: Feedzai **BAF Base** (NeurIPS 2022) — 1,000,000 applications, 1.10% fraud. Full dataset used; exact row counts logged to MLflow.
- Split: train months 0–4 (**675,666** rows) · calibrate month 5 (**119,323**) · test months 6–7 (**205,011**). No random k-fold across time.
- Fraud prevalence rises over time (1.00% → 1.18% → 1.40%), so a random split would leak the future and overstate performance.

## Serving benchmarks (measured)

| Metric | Value |
|---|---|
| Container RAM after 21 scoring requests (CI-measured) | **85.6 MiB** (Render limit: 512 MB) |
| Server-side scoring latency incl. top-5 TreeSHAP, live p50 / p95 | **12.8 ms / 75 ms** (0.1 vCPU free tier) |
| Local scoring latency incl. TreeSHAP | 12.7 ms avg |
| LightGBM training time (675k rows) | 5.1 s |
| Test suite | 11 pytest checks (schema, determinism, SHAP additivity, outage behaviour, latency, report allow-list) |

## Documented failure modes (the interesting part)

**1. Threshold drift.** The LightGBM threshold set to exactly 5.00% FPR on month 5 produced **5.78% FPR** on months 6–7 — a policy breach caused by distribution drift. PSI shows why: `velocity_4w` has month-over-month PSI of **0.5–3.9** (> 0.25 = major shift), and month 7 is a "drift storm" (`velocity_4w` 3.39, `velocity_24h` 0.33, `credit_risk_score` 0.28, `zip_count_4w` 0.28). Mitigation: alert on PSI > 0.25 and re-calibrate the threshold on the newest labelled month.

**2. Upstream feature outages** (feature group set to null, frozen threshold, months 6–7):

| Feed down | Recall | FPR | What happens |
|---|---|---|---|
| none (baseline) | 57.1% | 5.8% | normal |
| velocity | 81.7% | **21.4%** | **loud failure**: review queue ×4, precision collapses |
| velocity + device | 86.0% | **33.4%** | 1 in 3 honest applicants flagged |
| address | **48.9%** | 4.6% | **silent failure**: −8.2 pts recall while FPR looks fine |

Mitigation already in the API: strict Pydantic v2 schema (`strict=True`, `extra="forbid"`) **fails closed** on nulls/typos instead of scoring garbage; live review-rate and PSI are monitored.

**3. Fairness (FPR parity, 4/5ths rule).** At the frozen threshold, honest applicants aged **50+** are flagged at **13.5%** vs **2.0%** for under-30s (parity **0.15 — FAIL**); income parity 0.35 — FAIL. The model also catches more fraud in the 50+ group (72% vs 35% recall). The audit detects and quantifies the bias; mitigation (reweighting, proxy removal, group thresholds) is a risk/compliance decision and is listed as future work.

**4. Production bug found and fixed.** The first audit write after idle was silently dropped. Render logs showed `psycopg.OperationalError: SSL connection has been closed unexpectedly`: Neon's serverless Postgres scales to zero and kills idle connections, but the pool handed out the stale one. Fix: pool-level connection validation (`check=ConnectionPool.check_connection`, like SQLAlchemy's `pool_pre_ping`). Verified by letting the DB sleep and confirming the event count went 21 → 22. Users never saw an error because audit writes run in a background task and are failure-tolerant.

## Architecture

```mermaid
flowchart LR
  A[BAF Base CSV<br/>1M rows] --> B[Temporal split<br/>M0-4 / M5 / M6-7]
  B --> C[LightGBM + LR baseline]
  C --> D[MLflow tracking<br/>model.txt + threshold.json]
  D --> E[FastAPI on Render<br/>Docker · Pydantic v2 strict]
  E -->|pred_contrib=True| F[Top-5 exact TreeSHAP]
  E -->|background task| G[(Neon Postgres<br/>anonymised audit log)]
  E --> H[React + Vite + Tailwind<br/>on Vercel]
  B --> I[PSI drift · FPR parity · outage stress test]
  I --> E
```

**Key design decisions**
- **No `shap` library** — LightGBM's native `pred_contrib=True` gives exact TreeSHAP and keeps the container at 85.6 MiB.
- **Model + threshold + feature list are one versioned bundle** (`threshold_version`), so the API can never serve a model with a mismatched threshold.
- **Audit writes never block or fail a score** — background task, try/except, tiny connection pool, `prepare_threshold=None` for Neon's PgBouncer pooler.
- **CORS restricted** to the dashboard origin; report endpoint is allow-listed (no arbitrary file reads).
- **Only anonymised fields are stored** (score, decision, version, latency, top feature) — no applicant inputs.

## API

| Endpoint | Purpose |
|---|---|
| `GET /health` | liveness + active `threshold_version` |
| `POST /v1/score` | fraud probability, APPROVE/REVIEW decision, latency, top-5 TreeSHAP drivers |
| `GET /v1/monitoring/summary` | live event count, review rate, latency p50/p95 from Neon |
| `GET /v1/reports/{drift,fairness,outage}` | offline monitoring reports for the dashboard |

## Reproduce locally

```bash
py -3.12 -m venv .venv && source .venv/Scripts/activate   # Windows Git Bash
pip install -r requirements.txt && pip install -e .
# download Base.csv from Kaggle (sgpjesus/bank-account-fraud-dataset-neurips-2022) into data/raw/
python scripts/train_baseline.py
python scripts/train_lgbm.py            # logs to MLflow, writes artifacts/
python scripts/outage_stress_test.py
python scripts/drift_report.py
python scripts/fairness_report.py
pytest -v
uvicorn sentinelscore.api:app --reload  # API on :8000
cd frontend && npm install && npm run dev   # dashboard on :5173
```

## Stack ($0, no credit card)
Python 3.12 · LightGBM · scikit-learn · FastAPI · Pydantic v2 · MLflow (local SQLite — DagsHub sign-ups were closed) · Neon Postgres · Docker · Render · GitHub Actions · React · Vite · Tailwind · Vercel

## Limitations & next steps
- Threshold re-calibration is manual; automate it on PSI alerts.
- Fairness mitigation not yet applied (see failure mode 3).
- Docker image is 636 MB on disk (RAM is fine); a multi-stage build could shrink it.
- MLflow runs are local; a hosted tracking server would make experiments shareable.

## Dataset & licence
Jesus, S. et al. *Turning the Tables: Biased, Imbalanced, Dynamic Tabular Datasets for ML Evaluation.* NeurIPS 2022 Datasets & Benchmarks. BAF data © Feedzai, CC BY-NC-SA 4.0. This project is for non-commercial educational use.
