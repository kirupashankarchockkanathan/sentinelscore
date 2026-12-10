"""Logistic Regression baseline with leakage-free temporal evaluation."""
from sklearn.compose import ColumnTransformer
from sklearn.linear_model import LogisticRegression
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import OneHotEncoder, StandardScaler

from sentinelscore.data import load_baf, temporal_split
from sentinelscore.features import CATEGORICAL, numeric_columns, split_xy
from sentinelscore.metrics import evaluate_at_threshold, threshold_at_fpr


def main():
    train, calib, test = temporal_split(load_baf())
    X_tr, y_tr = split_xy(train)
    X_ca, y_ca = split_xy(calib)
    X_te, y_te = split_xy(test)

    pre = ColumnTransformer([
        ("num", StandardScaler(), numeric_columns(X_tr)),
        ("cat", OneHotEncoder(handle_unknown="ignore"), CATEGORICAL),
    ])
    model = Pipeline([("pre", pre), ("clf", LogisticRegression(max_iter=1000))])
    model.fit(X_tr, y_tr)

    thr = threshold_at_fpr(y_ca, model.predict_proba(X_ca)[:, 1])  # frozen from month 5
    for name, X, y in [("calib", X_ca, y_ca), ("test", X_te, y_te)]:
        m = evaluate_at_threshold(y, model.predict_proba(X)[:, 1], thr)
        print(f"{name:5s} " + "  ".join(f"{k}={v:.4f}" for k, v in m.items()))


if __name__ == "__main__":
    main()
