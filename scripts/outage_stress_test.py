"""Run the feature-outage stress test on out-of-time months 6-7 with the frozen threshold."""
from pathlib import Path

from sentinelscore.data import load_baf, temporal_split
from sentinelscore.features import split_xy
from sentinelscore.scorer import Scorer
from sentinelscore.stress import run_outage


def main():
    s = Scorer()
    _, _, test = temporal_split(load_baf())
    X_te, y_te = split_xy(test)
    report = run_outage(s.booster, X_te, y_te, s.meta["threshold"], s.categorical, s.features)
    print(report.round(4).to_string(index=False))
    Path("artifacts/outage_report.json").write_text(
        report.round(4).to_json(orient="records", indent=2))


if __name__ == "__main__":
    main()
