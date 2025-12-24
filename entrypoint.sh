#!/bin/bash
# 1. Enable command tracing to see EXACTLY what bash is doing
set -x

# 2. Force stdout/stderr to be unbuffered
export PYTHONUNBUFFERED=1

echo "--- CORE DIAGNOSTICS START ---"
date
id
pwd

# 3. Environment Validation
echo "Environment Check:"
echo "  PORT: ${PORT}"
echo "  AWS_S3_ENABLED: ${AWS_S3_ENABLED}"
echo "  AWS_S3_BUCKET: ${AWS_S3_BUCKET}"
echo "  AUTO_PIPELINE: ${AUTO_PIPELINE}"

# 4. S3 Synchronization
if [ "$AWS_S3_ENABLED" = "true" ]; then
    echo "ACTION: Attempting S3 download..."
    # Using python-u for unbuffered python logs
    python -u utils/s3_utils.py download --local outputs --prefix outputs
    EXIT_CODE=$?
    if [ $EXIT_CODE -ne 0 ]; then
        echo "RESULT: S3 download FAILED with exit code $EXIT_CODE"
        # If S3 fails, we stop here to avoid the 20-minute pipeline timeout
        exit 1
    fi
    echo "RESULT: S3 download SUCCESS."
else
    echo "ACTION: S3 sync skipped."
fi

# 5. Sentinel Check
SENTINEL="outputs/analysis/impact_matrix.parquet"
if [ -f "$SENTINEL" ]; then
    echo "ACTION: Found data sentinel. Skipping pipeline."
else
    echo "ERROR: Data sentinel NOT FOUND at $SENTINEL."
    if [ "$AUTO_PIPELINE" = "true" ]; then
        echo "ACTION: Starting data pipeline (WARNING: THIS WILL LIKELY TIMEOUT)..."
        ./run_pipeline.sh
    else
        echo "RESULT: Data missing and AUTO_PIPELINE is false. Exiting."
        exit 1
    fi
fi

# 6. Streamlit Launch
echo "ACTION: Launching Streamlit on port ${PORT:-8080}..."
# Headless mode is critical for cloud environments
export STREAMLIT_SERVER_HEADLESS=true
export STREAMLIT_LOGGER_LEVEL=info

exec streamlit run app/streamlit_app.py --server.port=${PORT:-8080} --server.address=0.0.0.0
