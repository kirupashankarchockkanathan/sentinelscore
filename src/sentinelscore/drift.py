"""Population Stability Index (PSI) drift monitoring."""
import numpy as np
import pandas as pd

EPS = 1e-6  # avoids log(0) when a bin is empty in one month


def psi(expected: pd.Series, actual: pd.Series, bins: int = 10) -> float:
    if expected.dtype == object or expected.nunique() <= 10:  # categorical / low-cardinality
        cats = sorted(set(expected.dropna()) | set(actual.dropna()), key=str)
        e = expected.value_counts(normalize=True).reindex(cats, fill_value=0).to_numpy()
        a = actual.value_counts(normalize=True).reindex(cats, fill_value=0).to_numpy()
    else:  # numeric: decile bins learned from the EXPECTED (reference) month
        inner = np.unique(np.quantile(expected, np.linspace(0, 1, bins + 1)[1:-1]))
        k = len(inner) + 1
        e = np.bincount(np.digitize(expected, inner), minlength=k) / len(expected)
        a = np.bincount(np.digitize(actual, inner), minlength=k) / len(actual)
    e, a = e + EPS, a + EPS
    return float(np.sum((a - e) * np.log(a / e)))


def monthly_psi(df: pd.DataFrame, features: list[str], month_col: str = "month") -> pd.DataFrame:
    months = sorted(df[month_col].unique())
    rows = [{"month": int(m), "feature": f,
             "psi": psi(df.loc[df[month_col] == prev, f], df.loc[df[month_col] == m, f])}
            for prev, m in zip(months, months[1:]) for f in features]
    return pd.DataFrame(rows)
