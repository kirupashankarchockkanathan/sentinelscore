"""FastAPI inference service for SentinelScore."""
import json
import os
import time
from contextlib import asynccontextmanager
from pathlib import Path

from dotenv import load_dotenv
from fastapi import BackgroundTasks, FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware

from sentinelscore.audit import AuditLog
from sentinelscore.schemas import Application, ScoreResponse
from sentinelscore.scorer import Scorer

state: dict = {}
REPORTS = {"drift": "drift_report.json", "fairness": "fairness_report.json",
           "outage": "outage_report.json"}  # allow-list: never serve arbitrary files


@asynccontextmanager
async def lifespan(app: FastAPI):
    load_dotenv()
    state["scorer"] = Scorer()  # load model ONCE at startup
    state["audit"] = AuditLog()
    yield
    state["audit"].close()


app = FastAPI(title="SentinelScore", version="0.1.0", lifespan=lifespan)
app.add_middleware(
    CORSMiddleware,
    allow_origins=os.getenv("CORS_ORIGINS", "*").split(","),  # tighten to the Vercel URL later
    allow_methods=["GET", "POST"],
    allow_headers=["Content-Type"],
)


@app.get("/health")
def health():
    s = state.get("scorer")
    return {"status": "ok" if s else "loading",
            "threshold_version": s.meta["threshold_version"] if s else None}


@app.post("/v1/score", response_model=ScoreResponse)
def score(application: Application, background: BackgroundTasks):
    t0 = time.perf_counter()
    out = state["scorer"].score(application.model_dump())
    out["latency_ms"] = round((time.perf_counter() - t0) * 1000, 2)
    background.add_task(state["audit"].record, out)  # runs AFTER the response is sent
    return out


@app.get("/v1/monitoring/summary")
def monitoring_summary():
    try:
        return state["audit"].summary()
    except Exception:
        return {"audit_enabled": True, "error": "audit store unavailable"}


@app.get("/v1/reports/{name}")
def report(name: str):
    if name not in REPORTS:
        raise HTTPException(status_code=404, detail="unknown report")
    return json.loads((Path("artifacts") / REPORTS[name]).read_text())
