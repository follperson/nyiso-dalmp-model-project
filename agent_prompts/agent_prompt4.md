Agent 4 — Dashboard (Streamlit)

Prompt

You are Agent 4 (App).

Build app/streamlit_app.py that loads:

outputs/analysis/impact_table.parquet

outputs/models/cv_metrics.json

(optional) constraints summaries

UI controls:

Zone selector (A–K)

Renewable type selector (solar/wind)

MW increment slider

Season/month selector

Peak/offpeak toggle

Display:

Predicted Δ congestion with uncertainty

Hour×month heatmap

“Top constraints” panel if available

Must run locally with streamlit run app/streamlit_app.py.

Deliverables

Streamlit app + minimal styling

app/README.md with how to run

