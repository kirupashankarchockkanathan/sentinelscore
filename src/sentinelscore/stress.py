"""Upstream feature-outage stress test: what happens when a feature group goes missing?"""
import numpy as np
import pandas as pd

from sentinelscore.metrics import evaluate_at_threshold

FEATURE_GROUPS = {
    "velocity": ["velocity_6h", "velocity_24h", "velocity_4w", "zip_count_4w",
                 "bank_branch_count_8w", "date_of_birth_distinct_emails_4w"],
    "device": ["device_os", "device_distinct_emails_8w", "keep_alive_session",
               "session_length_in_minutes"],
    "contact": ["phone_home_valid", "phone_mobile_valid", "email_is_free",
                "name_email_similarity"],
    "address": ["prev_address_months_count", "current_address_months_count"],
}


def _prepare(X, categorical):
    X = X.copy()
    for c in categorical:
        X[c] = X[c].astype("category")
    return X


def run_outage(booster, X, y, threshold, categorical, features) -> pd.DataFrame:
    scenarios = {"baseline": [], **FEATURE_GROUPS,
                 "velocity+device": FEATURE_GROUPS["velocity"] + FEATURE_GROUPS["device"]}
    rows = []
    for name, cols in scenarios.items():
        Xs = X[features].copy()
        if cols:
            Xs[cols] = np.nan  # simulate the upstream feed arriving empty
        m = evaluate_at_threshold(y, booster.predict(_prepare(Xs, categorical)), threshold)
        rows.append({"scenario": name, "dropped": len(cols),
                     "recall": m["recall"], "fpr": m["fpr"], "precision": m["precision"]})
    df = pd.DataFrame(rows)
    df["recall_delta"] = df["recall"] - df.loc[0, "recall"]
    df["fpr_delta"] = df["fpr"] - df.loc[0, "fpr"]
    return df
