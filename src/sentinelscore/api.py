"""FastAPI inference service for SentinelScore."""
import time
from contextlib import asynccontextmanager

from dotenv import load_dotenv
from fastapi import BackgroundTasks, FastAPI

from sentinelscore.audit import AuditLog
from sentinelscore.schemas import Application, ScoreResponse
from sentinelscore.scorer import Scorer

state: dict = {}


@asynccontextmanager
async def lifespan(app: FastAPI):
    load_dotenv()
    state["scorer"] = Scorer()  # load model ONCE at startup
    state["audit"] = AuditLog()
    yield
    state["audit"].close()


app = FastAPI(title="SentinelScore", version="0.1.0", lifespan=lifespan)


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
