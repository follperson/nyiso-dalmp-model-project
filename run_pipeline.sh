#!/bin/bash

# Exit on any error
set -e

# Default dates if not provided
START_DATE=${START_DATE:-"2021-01-01"}
END_DATE=${END_DATE:-"2025-12-22"}

echo "--- Starting NYISO Renewable Impact Pipeline ---"
echo "Target Period: $START_DATE to $END_DATE"

# Ensure output directories exist
mkdir -p outputs/raw outputs/clean outputs/features outputs/models outputs/analysis

echo "1. Downloading LBMP data..."
python data_pipeline/download/download_lbmp.py --start "$START_DATE" --end "$END_DATE"

echo "2. Downloading Load data..."
python data_pipeline/download/download_load.py --start "$START_DATE" --end "$END_DATE"

echo "3. Cleaning LBMP data..."
python data_pipeline/clean/clean_lbmp.py

echo "4. Cleaning Load data..."
python data_pipeline/clean/clean_load.py

echo "5. Fetching Weather data..."
python features/fetch_weather.py

echo "6. Building Features..."
python features/build_features.py

echo "7. Training Models..."
python models/train_models.py

echo "8. Evaluating Models..."
python evaluation/evaluate_models.py

echo "9. Analyzing Impact..."
python analysis/analyze_impact.py

echo "10. Calculating SHAP values..."
python analysis/calculate_shap.py

echo "11. Syncing results to S3 (if enabled)..."
python utils/s3_utils.py upload --local outputs --prefix outputs

echo "--- Pipeline Complete ---"
