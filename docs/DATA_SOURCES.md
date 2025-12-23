# Data Sources

## NYISO Data
We use the NYISO Market Information System (MIS) public CSV endpoints.

### Day-Ahead LBMP Zonal
*   **Description**: Hourly Day-Ahead Locational Based Marginal Pricing by Zone.
*   **URL Pattern**:
    *   **Daily (Recent)**: `https://mis.nyiso.com/public/csv/damlbmp/{YYYYMMDD}damlbmp_zone.csv`
    *   **Monthly Archive (Older)**: `https://mis.nyiso.com/public/csv/damlbmp/{YYYYMM}01damlbmp_zone_csv.zip`
*   **Columns Used**:
    *   `Time Stamp` -> `timestamp` (Localized to UTC in cleaning)
    *   `Name` -> `zone`
    *   `LBMP ($/MWHr)` -> `lbmp`
    *   `Marginal Cost Losses ($/MWHr)` -> `marginal_cost_losses`
    *   `Marginal Cost Congestion ($/MWHr)` -> `marginal_cost_congestion`

### Constraints
*   **Description**: Day-Ahead Limiting Constraints.
*   **URL Pattern**: `https://mis.nyiso.com/public/csv/LimitingConstraints/{YYYYMM}01LimitingConstraints_csv.zip` (Monthly Archive)
*   **Note**: Integration pending Agent 2 or later agents.

### Weather Proxies
*   **Source**: Open-Meteo
*   **Usage**: To estimate solar/wind generation potential by zone.
