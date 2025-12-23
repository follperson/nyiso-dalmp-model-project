# Data Dictionary

## Overview
This document describes the datasets and features used in the NYISO Congestion Prediction Project.

## Datasets

### Zonal LBMP
*   **Source**: NYISO
*   **Location**: `outputs/clean/da_lbmp_zonal.parquet`
*   **Description**: Day-Ahead Locational Based Marginal Pricing by Zone.

| Column Name | Type | Description |
| :--- | :--- | :--- |
| `timestamp` | Datetime | Timestamp of the pricing interval (Hourly) |
| `zone` | String | Load Zone (e.g., N.Y.C., LONG IL) |
| `lbmp` | Float | Locational Based Marginal Price ($/MWh) |
| `marginal_cost_losses` | Float | Marginal Cost of Losses ($/MWh) |
| `marginal_cost_congestion` | Float | Marginal Cost of Congestion ($/MWh) |
| `marginal_cost_energy` | Float | Marginal Cost of Energy ($/MWh) |

### Renewable Generation Proxies
*   **Source**: [TBD]
*   **Location**: `outputs/features/renewable_proxies.parquet`
*   **Description**: Hourly renewable generation or weather proxies by zone.

| Column Name | Type | Description |
| :--- | :--- | :--- |
| `timestamp` | Datetime | Timestamp (Hourly) |
| `zone` | String | Load Zone |
| `[TBD]` | | |

### Model Features
*   **Location**: `outputs/features/model_frame.parquet`
*   **Description**: Consolidated feature frame for modeling.

| Column Name | Type | Description |
| :--- | :--- | :--- |
| `timestamp` | Datetime | |
| `zone` | String | |
| `y_congestion` | Float | Target: Congestion Component ($/MWh) |
| `y_basis` | Float | Target: Component - Reference Zone Component ($/MWh) |
| `hour` | Integer | Hour of day (0-23) |
| `day_of_week` | Integer | Day of week (0=Mon, 6=Sun) |
| `month` | Integer | Month (1-12) |
| `is_weekend` | Boolean | True if Saturday or Sunday |
| `season` | String | Winter, Spring, Summer, Fall |
| `is_peak` | Boolean | True if Peak Hour (7-22 M-F) |
| `solar_cf` | Float | Solar Capacity Factor Proxy (0-1, normalized by zone max) |
| `wind_cf` | Float | Wind Capacity Proxy (0-1, normalized by zone max) |
| `temperature_2m` | Float | Temperature at 2m (°C) |
| `relative_humidity_2m` | Float | Relative Humidity at 2m (%) |
