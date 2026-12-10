"""FPR parity across age / income / employment on out-of-time months 6-7."""
import json
from pathlib import Path

from sentinelscore.data import load_baf, temporal_split
from sentinelscore.fairness import age_bracket, fpr_parity, income_bracket
from sentinelscore.features import split_xy
from sentinelscore.scorer import Scorer


def main():
    s = Scorer()
    _, _, test = temporal_split(load_baf())
    X, y = split_xy(test)
    Xp = X[s.features].copy()
    for c in s.categorical:
        Xp[c] = Xp[c].astype("category")
    flagged = s.booster.predict(Xp) > s.meta["threshold"]

    report = {}
    for name, groups in [("age", age_bracket(X["customer_age"])),
                         ("income", income_bracket(X["income"])),
                         ("employment", X["employment_status"].astype("category"))]:
        table, ratio = fpr_parity(y, flagged, groups)
        verdict = "PASS" if ratio >= 0.8 else "FAIL"
        print(f"\n== {name}: FPR parity (min/max) = {ratio:.2f} -> {verdict} (4/5ths rule)")
        print(table.round(4).to_string(index=False))
        report[name] = {"parity_ratio": round(ratio, 4), "verdict": verdict,
                        "groups": table.round(4).to_dict(orient="records")}
    Path("artifacts/fairness_report.json").write_text(json.dumps(report, indent=2))


if __name__ == "__main__":
    main()
