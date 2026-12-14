# TODO / Nice-to-Have Parking Lot
- [Finding] LGBM test FPR drifted to 5.78% vs 5.00% calibrated on month 5 (LR held 4.97%). Monitor + consider monthly re-calibration.
- [Blocked] DagsHub registration closed (Dec 2026). Using local MLflow (sqlite); evaluate Databricks Free Edition as hosted MLflow.
- [Failure mode] Outage test: velocity feed down -> FPR 5.8%->21.4% (queue flood); address down -> recall -8.2pts silently with FPR OK. Strict schema fails closed on nulls; alert on review_rate spikes + PSI.
- [Nice-to-have] velocity_4w PSI>3 most months (time-proxy). Experiment: retrain without it, compare test FPR stability.
- [Fairness] Age parity 0.15 (50+ FPR 13.5% vs <30 2.0%); income 0.35. Mitigation candidates: reweighting, drop age proxies, review w/ compliance. Add min group size (n>=500).
- [Fixed] Stale pooled connection after Neon scale-to-zero (SSL closed unexpectedly) dropped 1st audit write; fix: ConnectionPool(check=check_connection).
- [Nice-to-have] Render auto-deploy 'after CI' did not trigger for 708bd21; check Settings > Auto-Deploy.
- [README note] Some ad-blockers block *.onrender.com calls (ERR_BLOCKED_BY_CLIENT); test in Incognito or allow the site.
