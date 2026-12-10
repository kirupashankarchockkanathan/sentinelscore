"""FastAPI inference service for SentinelScore."""
import time
from contextlib import asynccontextmanager

from fastapi import FastAPI

from sentinelscore.schemas import Application, ScoreResponse
from sentinelscore.scorer import Scorer

state: dict = {}


@asynccontextmanager
async def lifespan(app: FastAPI):
    state["scorer"] = Scorer()  # load model ONCE at startup, never per request
    yield


app = FastAPI(title="SentinelScore", version="0.1.0", lifespan=lifespan)


@app.get("/health")
def health():
    s = state.get("scorer")
    return {"status": "ok" if s else "loading",
            "threshold_version": s.meta["threshold_version"] if s else None}


@app.post("/v1/score", response_model=ScoreResponse)
def score(application: Application):
    t0 = time.perf_counter()
    out = state["scorer"].score(application.model_dump())
    out["latency_ms"] = round((time.perf_counter() - t0) * 1000, 2)
    return out
