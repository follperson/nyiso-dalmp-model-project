# Contributing to NYISO Congestion Prediction Project

## Run Instructions

1.  **Environment Setup**: Ensure you have Python installed. It is recommended to use a virtual environment.
2.  **Dependencies**: Install dependencies using `pip install -r requirements.txt` (once established).
3.  **Data Pipeline**:
    *   **Download**: Run scripts in `data_pipeline/download/` to fetch raw data.
    *   **Clean**: Run scripts in `data_pipeline/clean/` to process raw data into clean parquet files.
    *   **Validation**: Run scripts in `data_pipeline/validation/` to verify data quality.
4.  **Feature Engineering**: Run scripts in `features/` to generate model-ready features.
5.  **Modeling**: Run scripts in `models/` to train and evaluate models.
6.  **App**: Run the dashboard using `streamlit run app/main.py` (or equivalent).

## Artifact Contracts

### Naming Conventions

*   **Parquet Files**: `outputs/{dataset}/{partition}.parquet`
*   **Metrics**: `outputs/metrics/{stage}_{timestamp}.json`
*   **Figures**: `outputs/figures/{name}.png`

### Idempotency

All scripts should be idempotent. If an output file already exists, the script should skip generation unless an overwrite flag is provided.

### Directory Structure

*   `data_pipeline/`: Data ingestion and processing
    *   `download/`: Raw data download scripts
    *   `clean/`: Data cleaning scripts
    *   `validation/`: Data validation scripts
*   `features/`: Feature engineering scripts
*   `models/`: Model training and evaluation
*   `evaluation/`: Evaluation metrics and analysis
*   `app/`: Dashboard application
*   `docs/`: Documentation
*   `outputs/`: Generated artifacts (data, metrics, figures)

## Agent Responsibilities

*   **Agent 1**: Data Ingestion & Cleaning
*   **Agent 2**: Feature Engineering
*   **Agent 3**: Modeling
*   **Agent 4**: Dashboard & Visualization
*   **Agent 5**: Narrative & Documentation
