"""Anonymized scoring audit log in Neon PostgreSQL. Failure-tolerant by design."""
import logging
import os

from psycopg_pool import ConnectionPool

log = logging.getLogger("sentinelscore.audit")
DDL = """CREATE TABLE IF NOT EXISTS scoring_events (
    id BIGSERIAL PRIMARY KEY,
    created_at TIMESTAMPTZ NOT NULL DEFAULT now(),
    threshold_version TEXT NOT NULL,
    fraud_probability DOUBLE PRECISION NOT NULL,
    decision TEXT NOT NULL,
    latency_ms DOUBLE PRECISION NOT NULL,
    top_feature TEXT)"""
INSERT = """INSERT INTO scoring_events
    (threshold_version, fraud_probability, decision, latency_ms, top_feature)
    VALUES (%s, %s, %s, %s, %s)"""


def _r(v):
    return None if v is None else round(float(v), 4)


class AuditLog:
    def __init__(self, dsn: str | None = None):
        self.pool = None
        dsn = dsn or os.getenv("DATABASE_URL")
        if not dsn:
            log.warning("DATABASE_URL not set: audit logging disabled")
            return
        try:  # tiny pool; Neon's PgBouncer pooler multiplexes server-side
            self.pool = ConnectionPool(dsn, min_size=0, max_size=2, timeout=5,
                                       kwargs={"prepare_threshold": None}, open=True,
                                       check=ConnectionPool.check_connection)
            with self.pool.connection() as conn:
                conn.execute(DDL)
        except Exception:
            log.exception("audit DB unavailable at startup; scoring continues")

    def record(self, out: dict) -> None:
        if not self.pool:
            return
        try:
            with self.pool.connection() as conn:
                conn.execute(INSERT, (out["threshold_version"], out["fraud_probability"],
                                      out["decision"], out["latency_ms"],
                                      out["top_drivers"][0]["feature"]))
        except Exception:
            log.exception("audit write failed; score was still returned")

    def summary(self) -> dict:
        if not self.pool:
            return {"audit_enabled": False}
        with self.pool.connection() as conn:
            n, avg_p, review, p50, p95 = conn.execute(
                """SELECT count(*), avg(fraud_probability), avg((decision = 'REVIEW')::int),
                   percentile_cont(0.5) WITHIN GROUP (ORDER BY latency_ms),
                   percentile_cont(0.95) WITHIN GROUP (ORDER BY latency_ms)
                   FROM scoring_events""").fetchone()
        return {"audit_enabled": True, "events": n, "review_rate": _r(review),
                "avg_fraud_probability": _r(avg_p), "latency_p50_ms": _r(p50),
                "latency_p95_ms": _r(p95)}

    def close(self):
        if self.pool:
            self.pool.close()
