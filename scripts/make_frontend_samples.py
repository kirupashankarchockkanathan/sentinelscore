"""Pick 3 known-fraud + 3 legitimate applications from the test-month fixture for the dashboard."""
import json

import pandas as pd

df = pd.read_csv("tests/fixtures/test_months_sample.csv")
out = []
for label, rows in [("Known fraud", df[df.fraud_bool == 1].head(3)),
                    ("Legitimate", df[df.fraud_bool == 0].head(3))]:
    for i, payload in enumerate(json.loads(rows.drop(columns=["fraud_bool"]).to_json(orient="records")), 1):
        out.append({"label": f"{label} #{i}", "payload": payload})
with open("frontend/src/samples.json", "w") as f:
    json.dump(out, f, indent=2)
print("samples written:", len(out))
