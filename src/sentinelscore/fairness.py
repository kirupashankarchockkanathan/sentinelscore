"""Demographic FPR parity (predictive equality) at the frozen operating threshold."""
import numpy as np
import pandas as pd


def age_bracket(age: pd.Series) -> pd.Series:  # BAF ages come in decades: 10..90
    return pd.cut(age, [0, 29, 49, 200], labels=["<30", "30-49", "50+"])


def income_bracket(income: pd.Series) -> pd.Series:  # BAF income is a quantile in [0.1, 0.9]
    return pd.cut(income, [0, 0.35, 0.65, 1.0], labels=["low", "mid", "high"])


def fpr_parity(y, flagged, groups: pd.Series) -> tuple[pd.DataFrame, float]:
    y, flagged = np.asarray(y).astype(bool), np.asarray(flagged)
    rows = []
    for g in groups.cat.categories:
        m = (groups == g).to_numpy()
        rows.append({"group": str(g), "n": int(m.sum()),
                     "fpr": float(flagged[m & ~y].mean()),     # honest customers wrongly flagged
                     "recall": float(flagged[m & y].mean())})  # fraud caught in this group
    table = pd.DataFrame(rows)
    return table, float(table["fpr"].min() / table["fpr"].max())
