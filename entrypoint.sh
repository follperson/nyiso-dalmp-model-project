#!/bin/bash
set -e

# Artifact to check for existence
SENTINEL="outputs/analysis/impact_matrix.parquet"

if [ "$FORCE_PIPELINE" = "true" ]; then
    echo "FORCE_PIPELINE is true. Running data pipeline..."
    ./run_pipeline.sh
elif [ "$AUTO_PIPELINE" = "true" ] && [ ! -f "$SENTINEL" ]; then
    echo "Data artifacts missing. Running data pipeline..."
    ./run_pipeline.sh
else
    echo "Skipping data pipeline (Data exists or AUTO_PIPELINE is false)."
fi

echo "Starting Streamlit Dashboard..."
streamlit run app/streamlit_app.py --server.port=8501 --server.address=0.0.0.0
