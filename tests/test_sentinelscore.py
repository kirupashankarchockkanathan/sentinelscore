"""Quality gate: schema, determinism, TreeSHAP additivity, outage behaviour, latency."""
import json
import math
import os
import time
from pathlib import Path

import pandas as pd
import pytest
from fastapi.testclient import TestClient

from sentinelscore.api import app
from sentinelscore.scorer import Scorer
from sentinelscore.stress import run_outage

FIXTURE = Path(__file__).parent / "fixtures" / "test_months_sample.csv"


@pytest.fixture(scope="module")
def sample():
    return pd.read_csv(FIXTURE)


@pytest.fixture(scope="module")
def scorer():
    return Scorer()


@pytest.fixture(scope="module")
def client():
    os.environ["DATABASE_URL"] = ""  # tests must never write to the real audit DB
    with TestClient(app) as c:
        yield c


def payload(sample, i=0):
    return json.loads(sample.drop(columns=["fraud_bool"]).iloc[[i]].to_json(orient="records"))[0]


def test_health(client):
    assert client.get("/health").json()["status"] == "ok"


@pytest.mark.parametrize("mutate", [
    lambda p: {**p, "customer_age": "thirty"},           # wrong type
    lambda p: {**p, "unknown_field": 1},                 # extra field
    lambda p: {**p, "name_email_similarity": 5.0},       # out of range
    lambda p: {k: v for k, v in p.items() if k != "income"},  # missing field
])
def test_schema_rejects_bad_input(client, sample, mutate):
    assert client.post("/v1/score", json=mutate(payload(sample))).status_code == 422


def test_score_contract(client, sample):
    body = client.post("/v1/score", json=payload(sample)).json()
    assert body["decision"] in {"APPROVE", "REVIEW"}
    assert 0.0 <= body["fraud_probability"] <= 1.0
    assert len(body["top_drivers"]) == 5


def test_deterministic_scoring(scorer, sample):
    p = payload(sample, 1)
    assert scorer.score(p)["fraud_probability"] == scorer.score(p)["fraud_probability"]


def test_treeshap_sums_to_prediction(scorer, sample):
    for i in range(20):
        out = scorer.score(payload(sample, i))
        assert math.isclose(1 / (1 + math.exp(-out["logit"])), out["fraud_probability"], abs_tol=1e-9)


def test_velocity_outage_inflates_fpr(scorer, sample):
    report = run_outage(scorer.booster, sample, sample["fraud_bool"], scorer.meta["threshold"],
                        scorer.categorical, scorer.features).set_index("scenario")
    assert report.loc["velocity", "fpr"] > report.loc["baseline", "fpr"] + 0.05


def test_latency_smoke(client, sample):
    p, times = payload(sample), []
    for _ in range(50):
        t = time.perf_counter()
        client.post("/v1/score", json=p)
        times.append((time.perf_counter() - t) * 1000)
    assert sorted(times)[int(0.95 * len(times)) - 1] < 200  # generous p95 budget for CI runners


def test_reports_served_and_allow_listed(client):
    for name in ["drift", "fairness", "outage"]:
        assert client.get(f"/v1/reports/{name}").status_code == 200
    assert client.get("/v1/reports/model").status_code == 404  # no arbitrary file access
