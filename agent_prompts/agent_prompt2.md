You are Agent 2 (Feature Engineering).

Read outputs/clean/da_lbmp_zonal.parquet and create modeling-ready features.

Implement:

Calendar features: hour, day_of_week, month, weekend flag

Regimes: season, peak/offpeak definition (from config)

Target variants:

y_congestion = congestion

optionally y_basis = congestion - congestion(reference_zone)

Renewable proxy:

If config uses weather proxy: build zone-level proxy time series (solar irradiance and/or wind speed) and align hourly.

If config uses NYISO published renewables: ingest + align hourly.

Constraints features (if available):

Aggregate constraint activity to hourly features (counts, top constraint id by frequency, etc.)

Required outputs

outputs/features/model_frame.parquet with:

keys: timestamp, zone

targets: y_congestion (+ optional y_basis)

features: all X columns used by models

outputs/features/feature_manifest.json:

list of columns by group (keys, targets, numeric, categorical)

any imputation rules applied

Update docs/DATA_DICTIONARY.md with actual columns and definitions.

Validation

No leakage: ensure any rolling features are past-only.

Confirm no missing target values after joins (report missingness by zone).
