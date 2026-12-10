"""Feature definitions for BAF Base."""
CATEGORICAL = ["payment_type", "employment_status", "housing_status", "source", "device_os"]
# month = time index (would not generalise to unseen months); device_fraud_count is constant 0
DROP = ["fraud_bool", "month", "device_fraud_count"]


def split_xy(df):
    X = df.drop(columns=[c for c in DROP if c in df.columns])
    return X, df["fraud_bool"].to_numpy()


def numeric_columns(X):
    return [c for c in X.columns if c not in CATEGORICAL]
