"""Load the versioned model bundle; score one application with exact TreeSHAP drivers."""
import json
from pathlib import Path

import lightgbm as lgb
import numpy as np
import pandas as pd


class Scorer:
    def __init__(self, artifacts_dir: str | Path = "artifacts"):
        d = Path(artifacts_dir)
        self.booster = lgb.Booster(model_file=str(d / "model.txt"))
        self.meta = json.loads((d / "threshold.json").read_text())
        self.features = self.meta["features"]
        self.categorical = self.meta["categorical"]

    def _frame(self, record: dict) -> pd.DataFrame:
        X = pd.DataFrame([record])[self.features]
        for c in self.categorical:
            X[c] = X[c].astype("category")  # LightGBM re-maps to training categories
        return X

    def score(self, record: dict, top_k: int = 5) -> dict:
        X = self._frame(record)
        prob = float(self.booster.predict(X)[0])
        contrib = self.booster.predict(X, pred_contrib=True)[0]  # log-odds; last item = bias
        shap, bias = contrib[:-1], contrib[-1]
        top = np.argsort(-np.abs(shap))[:top_k]
        return {
            "fraud_probability": prob,
            "decision": "REVIEW" if prob > self.meta["threshold"] else "APPROVE",
            "threshold_version": self.meta["threshold_version"],
            "top_drivers": [
                {"feature": self.features[i], "contribution": round(float(shap[i]), 4)}
                for i in top
            ],
            "logit": float(shap.sum() + bias),
        }
