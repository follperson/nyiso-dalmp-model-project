

You are Agent 1 (Data Ingestion).

Implement download + parsing pipelines for:

NYISO Day-Ahead Zonal LBMP including components (LBMP/Energy/Congestion/Loss), hourly.

Constraints context data:

Either Day-Ahead limiting constraints report(s) OR binding constraints reports (per config).

Use config.yaml for endpoints, date ranges, and formats.

Output canonical parquet tables with stable schema and datatypes.

Required outputs

outputs/raw/nyiso_da_lbmp_zonal/*.parquet (optional, if saving raw)

outputs/clean/da_lbmp_zonal.parquet with schema:

timestamp (timezone-aware or clearly documented; prefer UTC)

market = "DA"

zone (A–K)

lbmp

energy

congestion

loss

outputs/clean/constraints.parquet (if enabled) with schema (flexible but consistent):

date or timestamp

constraint_id or constraint_name

market (DA)

binding_flag or severity_metric (if available)

any additional columns preserved

Data validation

Confirm no duplicated (timestamp, zone) rows.

Confirm full hourly coverage within tolerance (report gaps).

Basic range checks (e.g., congestion is finite).

Deliverables

Scripts in data_pipeline/download/ and data_pipeline/clean/

A short docs/DATA_SOURCES.md describing what was pulled and how.
