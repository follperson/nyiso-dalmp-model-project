
You are Agent 3 (Modeling).

Train models to estimate expected Day-Ahead congestion outcomes and compute marginal effects of incremental renewables by zone.

Use walk-forward validation (per config).

Models:

Baseline: hour-of-week mean (must implement)

Ridge (or Elastic Net)

Primary model: GAM or Gradient Boosting (per config)

Optional: quantile model(s) for tail risk

Compute “congestion impact” as:

Scenario delta: increase renewable proxy by an amount corresponding to +X MW (from config scaling assumptions) and compute predicted Δy.

Report results by zone, season, and peak/offpeak.

Required outputs

outputs/models/:

serialized model artifacts

cv_metrics.json (overall + per zone + by regime)

outputs/analysis/impact_table.parquet:

zone, season, hour or peak_flag

mw_increment

delta_congestion_mean

delta_congestion_p10/p90 if uncertainty available

Figures:

Heatmap(s) hour x month by zone

Zone ranking bar chart for impact at peak hours

Explainability

Provide feature importance / partial dependence for renewable proxy per zone/regime.

Summarize constraints attribution inputs (if included) for top-impact regimes.

