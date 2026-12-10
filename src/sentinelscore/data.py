"""Data loading and leakage-free temporal splitting for BAF Base."""
from pathlib import Path

import pandas as pd

TARGET = "fraud_bool"
MONTH = "month"
TRAIN_MONTHS = (0, 1, 2, 3, 4)   # learn patterns
CALIB_MONTHS = (5,)              # choose the 5%-FPR threshold
TEST_MONTHS = (6, 7)             # untouched "future" evaluation


def load_baf(path: str | Path = "data/raw/Base.csv") -> pd.DataFrame:
    df = pd.read_csv(path)
    missing = {TARGET, MONTH} - set(df.columns)
    if missing:
        raise ValueError(f"Missing required columns: {missing}")
    return df


def temporal_split(df: pd.DataFrame):
    train = df[df[MONTH].isin(TRAIN_MONTHS)]
    calib = df[df[MONTH].isin(CALIB_MONTHS)]
    test = df[df[MONTH].isin(TEST_MONTHS)]
    # Guards: no rows lost, and strict past -> future ordering
    assert len(train) + len(calib) + len(test) == len(df), "rows lost in split"
    assert train[MONTH].max() < calib[MONTH].min()
    assert calib[MONTH].max() < test[MONTH].min()
    return train, calib, test
