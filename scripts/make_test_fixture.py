"""Deterministic CI fixture: 3,000 rows from out-of-time months 6-7 (seeded)."""
from pathlib import Path

from sentinelscore.data import load_baf, temporal_split


def main():
    _, _, test = temporal_split(load_baf())
    sample = test.sample(n=3000, random_state=42).drop(columns=["month", "device_fraud_count"])
    out = Path("tests/fixtures")
    out.mkdir(parents=True, exist_ok=True)
    sample.to_csv(out / "test_months_sample.csv", index=False)
    print("rows:", len(sample), "| fraud rows:", int(sample["fraud_bool"].sum()))


if __name__ == "__main__":
    main()
