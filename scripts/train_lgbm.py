"""LightGBM challenger with the same leakage-free temporal evaluation."""
import time

import lightgbm as lgb

from sentinelscore.data import load_baf, temporal_split
from sentinelscore.features import CATEGORICAL, split_xy
from sentinelscore.metrics import evaluate_at_threshold, threshold_at_fpr

PARAMS = dict(
    n_estimators=500, learning_rate=0.05, num_leaves=31, min_child_samples=200,
    subsample=0.8, subsample_freq=1, colsample_bytree=0.8, reg_lambda=1.0,
    random_state=42, n_jobs=-1, verbose=-1,
)


def to_lgb(X):
    X = X.copy()
    for c in CATEGORICAL:
        X[c] = X[c].astype("category")  # LightGBM splits on categories natively
    return X


def main():
    train, calib, test = temporal_split(load_baf())
    (X_tr, y_tr), (X_ca, y_ca), (X_te, y_te) = map(split_xy, (train, calib, test))
    X_tr, X_ca, X_te = map(to_lgb, (X_tr, X_ca, X_te))

    t0 = time.perf_counter()
    model = lgb.LGBMClassifier(**PARAMS).fit(X_tr, y_tr)
    print(f"train_time_s={time.perf_counter() - t0:.1f}")

    thr = threshold_at_fpr(y_ca, model.predict_proba(X_ca)[:, 1])
    for name, X, y in [("calib", X_ca, y_ca), ("test", X_te, y_te)]:
        m = evaluate_at_threshold(y, model.predict_proba(X)[:, 1], thr)
        print(f"{name:5s} " + "  ".join(f"{k}={v:.4f}" for k, v in m.items()))


if __name__ == "__main__":
    main()
