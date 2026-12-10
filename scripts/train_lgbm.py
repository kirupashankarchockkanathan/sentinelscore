"""LightGBM: temporal evaluation + MLflow tracking + versioned artifact export."""
import json
import time
from pathlib import Path

import lightgbm as lgb
import mlflow
from dotenv import load_dotenv

from sentinelscore.data import CALIB_MONTHS, TRAIN_MONTHS, load_baf, temporal_split
from sentinelscore.features import CATEGORICAL, split_xy
from sentinelscore.metrics import TARGET_FPR, evaluate_at_threshold, threshold_at_fpr

ARTIFACTS = Path("artifacts")
PARAMS = dict(
    n_estimators=500, learning_rate=0.05, num_leaves=31, min_child_samples=200,
    subsample=0.8, subsample_freq=1, colsample_bytree=0.8, reg_lambda=1.0,
    random_state=42, n_jobs=-1, verbose=-1,
)


def to_lgb(X):
    X = X.copy()
    for c in CATEGORICAL:
        X[c] = X[c].astype("category")
    return X


def main():
    load_dotenv()
    mlflow.set_experiment("sentinelscore-temporal")
    train, calib, test = temporal_split(load_baf())
    (X_tr, y_tr), (X_ca, y_ca), (X_te, y_te) = map(split_xy, (train, calib, test))
    X_tr, X_ca, X_te = map(to_lgb, (X_tr, X_ca, X_te))

    with mlflow.start_run(run_name="lgbm") as run:
        mlflow.log_params({**PARAMS, "rows_train": len(X_tr), "rows_calib": len(X_ca),
                           "rows_test": len(X_te), "target_fpr": TARGET_FPR})
        t0 = time.perf_counter()
        model = lgb.LGBMClassifier(**PARAMS).fit(X_tr, y_tr)
        mlflow.log_metric("train_time_s", time.perf_counter() - t0)

        thr = threshold_at_fpr(y_ca, model.predict_proba(X_ca)[:, 1])
        for name, X, y in [("calib", X_ca, y_ca), ("test", X_te, y_te)]:
            m = evaluate_at_threshold(y, model.predict_proba(X)[:, 1], thr)
            mlflow.log_metrics({f"{name}_{k}": v for k, v in m.items()})
            print(name, {k: round(v, 4) for k, v in m.items()})

        ARTIFACTS.mkdir(exist_ok=True)
        model.booster_.save_model(str(ARTIFACTS / "model.txt"))
        meta = {
            "threshold": thr, "target_fpr": TARGET_FPR,
            "threshold_version": f"m5-fpr05-{run.info.run_id[:8]}",
            "train_months": list(TRAIN_MONTHS), "calib_months": list(CALIB_MONTHS),
            "features": list(X_tr.columns), "categorical": CATEGORICAL,
        }
        (ARTIFACTS / "threshold.json").write_text(json.dumps(meta, indent=2))
        mlflow.log_artifacts(str(ARTIFACTS))
        print("run_id:", run.info.run_id)


if __name__ == "__main__":
    main()
