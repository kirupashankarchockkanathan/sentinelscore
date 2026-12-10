"""Month-over-month PSI for every model feature; saves artifacts/drift_report.json."""
from pathlib import Path

from sentinelscore.data import load_baf
from sentinelscore.drift import monthly_psi
from sentinelscore.features import split_xy


def main():
    df = load_baf()
    features = list(split_xy(df)[0].columns)
    report = monthly_psi(df, features)
    wide = report.pivot(index="feature", columns="month", values="psi")
    top = wide.max(axis=1).sort_values(ascending=False).head(8).index
    print("Top drifting features (PSI vs previous month):")
    print(wide.loc[top].round(3).to_string())
    Path("artifacts/drift_report.json").write_text(report.round(4).to_json(orient="records"))


if __name__ == "__main__":
    main()
