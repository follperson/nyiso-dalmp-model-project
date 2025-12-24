# NYISO Zonal Price (LBMP) & Renewable Impact Analysis

## Project Overview
This project investigates the relationship between renewable energy generation (wind and solar) and **Overall Zonal Prices (LBMP)** in the New York Independent System Operator (NYISO) market.

**Core Question:** *How significantly do weather-driven variations in renewable generation influence the total cost of electricity across New York State?*

Using data from 2021-2025, we built a machine learning pipeline to:
1.  **Ingest** historical market and weather data.
2.  **Predict** zonal prices using Gradient Boosting (XGBoost) enhanced by load forecasts.
3.  **Analyze** the marginal impact and feature contributions (SHAP) across different seasons and zones.

## Key Findings
*   **Predictive Power**: The combination of load forecasts and weather data captures **65% of price variance** (R² 0.65), significantly outperforming historical averages.
*   **Solar suppression**: Incremental solar capacity consistently suppresses zonal prices during mid-day peaks, particularly in downstate zones.
*   **Seasonal Drivers**: SHAP analysis reveals that temperature and system load are the dominant drivers in winter/summer peaks, while renewable availability becomes a primary marginal driver during shoulder months.

👉 **[Read the Full Methodology & Results](docs/methodology.md)**

## Dashboard
Explore the results interactively:
```bash
./.venv/bin/streamlit run app/streamlit_app.py
```
![Dashboard Preview](outputs/figures/ts_lbmp.png)

## Repository Structure

```
├── app/                # Streamlit Dashboard
├── analysis/           # Impact Analysis & SHAP Scripts
├── data_pipeline/      # ETL Scripts (Download, Clean, Validate)
├── docs/               # Documentation (Methodology, Data Sources)
├── evaluation/         # Model Evaluation Scripts
├── features/           # Feature Engineering Scripts
├── models/             # Model Training Scripts
├── outputs/            # Data Artifacts, Models, and Figures
├── config.yaml         # Global Configuration
├── Dockerfile          # Container definition
├── run_pipeline.sh     # Full orchestration script
└── entrypoint.sh       # Docker startup script
```

## Quick Start
1.  **Setup Environment**:
    ```bash
    python -m venv .venv
    source .venv/bin/activate
    pip install -r requirements.txt
    ```
2.  **Run the Pipeline** (Optional - pre-computed data is in `outputs/`):
    ```bash
    # Run with .venv python
    ./.venv/bin/python models/train_models.py
    ./.venv/bin/python analysis/analyze_impact.py
    ./.venv/bin/python analysis/calculate_shap.py
    ```
3.  **Launch Dashboard**:
    ```bash
    ./.venv/bin/streamlit run app/streamlit_app.py
    ```

## Deployment (Docker)
You can containerize the entire dashboard and pipeline:

1.  **Build the Image**:
    ```bash
    docker build -t nyiso-renewable-impact .
    ```
2.  **Run the Dashboard** (using existing `outputs/`):
    ```bash
    docker run -p 8501:8501 nyiso-renewable-impact
    ```
4.  **Run with Auto-Detect** (Default: Runs only if `outputs/` are missing):
    ```bash
    docker run -p 8501:8501 -e AUTO_PIPELINE=true nyiso-renewable-impact
    ```

### Using Docker Compose (Recommended)
Docker Compose handles port mapping, environment variables, and data persistence automatically:

1.  **Start Everything**:
    ```bash
    docker-compose up --build
    ```
2.  **Run in Background**:
    ```bash
    docker-compose up -d
    ```
3.  **Update Parameters**:
    Edit the `environment` section in `docker-compose.yml` to change `START_DATE`, `END_DATE`, or force a rerun with `FORCE_PIPELINE=true`.

### Deployment (AWS App Runner)
For a managed, cloud-hosted version, use the provided deployment script:

1.  **Push to Amazon ECR**:
    ```bash
    ./deploy_aws.sh
    ```
2.  **Create App Runner Service**:
    *   Point to the ECR image tagged `latest`.
    *   Set **Environment Variables** (e.g., `START_DATE`, `END_DATE`, `AWS_S3_ENABLED=true`).
    *   Add **IAM Permissions** (ensure the task role can access your S3 bucket).

## License
MIT