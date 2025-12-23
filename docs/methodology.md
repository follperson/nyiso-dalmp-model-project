# Methodology and Results

## Market Framing
The **New York Independent System Operator (NYISO)** manages the electricity grid for New York State. A key signal in this market is the **Locational Based Marginal Price (LBMP)**, which reflects the cost of supplying the next increment of load at a specific location.

This project focuses on predicting the **Overall Zonal Price (LBMP)** and analyzing how renewable energy penetration impacts this total cost of power. 

As renewable penetration (Wind/Solar) increases, understanding its impact on zonal pricing becomes critical for developers, traders, and policymakers trying to understand the net benefit of new capacity.

## Data Pipeline

### Key Features
- **Renewable Proxies**: Capacity Factors (0-1) derived from physical weather parameters (Open-Meteo ERA5 Reanalysis).
- **Market Drivers**: NYISO Day-Ahead Zonal and System Load Forecasts.
- **Regime Features**: Hour of Day, Day of Week, Month, Season, Peak/Off-Peak indicators.

### Processing
*   **Ingestion**: Automated scripts (`download_lbmp.py`, `download_load.py`) handle NYISO CSVs and archives.
*   **Cleaning**: Data is aligned to UTC, standardized, and saved as partitioned Parquet files.
*   **Explainable AI**: 
    *   **Perturbation Analysis**: Estimates the marginal impact ($/MWh) per +10% increment of renewable capacity factor.
    *   **SHAP Analysis**: Uses Shapley Additive Explanations to decompose model predictions and visualize feature-level contributions across different seasons.

## Modeling Strategy
We treat this as a regression problem: estimating the Overall Zonal Price (LBMP) $Y_{z,t}$ for Zone $z$ at time $t$.

### Models
1.  **Baseline**: Historical averages grouped by `Zone`, `Month`, `DayOfWeek`, and `Hour`.
2.  **XGBoost**: Gradient Boosting Regressor trained on weather, load, and calendar features.

### Validation
- **Hold-out Set**: Full Year 2025.
- **Metric**: Root Mean Squared Error (RMSE) and R² Score.

## Results

### Model performance
The XGBoost model significantly outperforms historical averages, capturing approximately **65% of the variance** in zonal prices.

#### Overall Price Performance (y_lbmp)
| Model | RMSE ($/MWh) | R² |
| :--- | :--- | :--- |
| **Baseline (Historic Means)** | 42.38 | 0.14 |
| **XGBoost (Weather + Load)** | **26.82** | **0.65** |

> [!NOTE]
> The strong R² score of 0.65 validates that load and weather parameters are the primary drivers of zonal price volatility in the NYISO market.

### Impact Analysis
*   **Solar**: Generally tends to **reduce** zonal prices during peak mid-day hours, particularly in high-demand zones (NYC/Long Island) where it offsets expensive marginal fossil generation.
*   **Wind**: Shows a significant price-suppression effect, though often skewed toward nighttime hours when demand is lower.

#### Visualizations
**LBMP Time Series (Sample)**
![LBMP Time Series](../outputs/figures/ts_lbmp.png)

**Weather Proxies**
![Weather Proxies](../outputs/figures/ts_weather_proxies.png)

## Limitations & Future Work
1.  **Fuel Prices**: The model currently lacks real-time natural gas price inputs, which are a major component of the marginal cost of energy.
2.  **Transmission Topology**: While zonal prices capture some congestion, the model lacks explicit knowledge of transmission line limits.
3.  **Market Structure**: This is a statistical model. It captures correlations but does not explicitly model the physical power flow or the security-constrained unit commitment process.
