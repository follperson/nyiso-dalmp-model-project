import streamlit as st
import pandas as pd
import json
import os
import plotly.express as px
import plotly.graph_objects as go
import pydeck as pdk

st.set_page_config(page_title="NYISO Price Impact Dashboard", layout="wide")

st.title("NYISO Zonal Price (LBMP) Impact Dashboard")
st.caption("Now powered by Load Forecast-enhanced XGBoost Model | Seasonal Impact Analysis")

# Zone Metadata (Approximate Centroids)
ZONE_INFO = {
    "A": {"name": "West (Zone A)", "lat": 42.88, "lon": -78.87},       # Near Buffalo
    "B": {"name": "Genesee (Zone B)", "lat": 43.15, "lon": -77.60},    # Near Rochester
    "C": {"name": "Central (Zone C)", "lat": 43.04, "lon": -76.14},    # Near Syracuse
    "D": {"name": "North (Zone D)", "lat": 44.69, "lon": -73.45},      # Plattsburgh/North
    "E": {"name": "Mohawk Valley (Zone E)", "lat": 43.10, "lon": -75.23}, # Utica area
    "F": {"name": "Capital (Zone F)", "lat": 42.65, "lon": -73.75},    # Albany
    "G": {"name": "Hudson Valley (Zone G)", "lat": 41.70, "lon": -73.92}, # Poughkeepsie
    "H": {"name": "Millwood (Zone H)", "lat": 41.20, "lon": -73.80},   # Westchester North
    "I": {"name": "Dunwoodie (Zone I)", "lat": 40.94, "lon": -73.85},  # Yonkers area
    "J": {"name": "NYC (Zone J)", "lat": 40.71, "lon": -74.00},        # NYC
    "K": {"name": "Long Island (Zone K)", "lat": 40.78, "lon": -73.13} # Central LI
}
ZONE_NAMES = {k: v['name'] for k, v in ZONE_INFO.items()}
ZONE_COORDS = pd.DataFrame.from_dict(ZONE_INFO, orient='index').reset_index().rename(columns={'index': 'zone_id'})

# Solar Hours Mask (Approximate Eastern Time Daylight)
# Month: (Start Hour, End Hour) - Inclusive
SOLAR_HOURS = {
    1: (7, 17),
    2: (6, 18),
    3: (6, 19),
    4: (5, 20), 
    5: (4, 20),
    6: (4, 21),
    7: (4, 21),
    8: (5, 20),
    9: (6, 19),
    10: (6, 19),
    11: (6, 17),
    12: (7, 17)
}

# Load Data with cache invalidation on file change
@st.cache_data
def load_data(impact_mtime, metrics_mtime):
    impact_path = "outputs/analysis/impact_matrix.parquet"
    metrics_path = "outputs/models/cv_metrics.json"
    
    impact_df = pd.read_parquet(impact_path) if os.path.exists(impact_path) else None
    
    metrics = {}
    if os.path.exists(metrics_path):
        with open(metrics_path, 'r') as f:
            metrics = json.load(f)
            
    importance_data = {}
    shap_data = {}
    shap_meta = {}
    
    for t in ['y_lbmp']:
        imp_path = f"outputs/models/importance_{t}.json"
        if os.path.exists(imp_path):
            with open(imp_path, 'r') as f:
                importance_data[t] = json.load(f)
        
        # Load SHAP
        shap_path = f"outputs/analysis/shap_values_{t}.parquet"
        if os.path.exists(shap_path):
            shap_data[t] = pd.read_parquet(shap_path)
            
    meta_path = "outputs/analysis/shap_meta.json"
    if os.path.exists(meta_path):
        with open(meta_path, 'r') as f:
            shap_meta = json.load(f)
        
    return impact_df, metrics, importance_data, shap_data, shap_meta

# Get mtimes to pass to cached function
# Get mtimes to pass to cached function
impact_path = "outputs/analysis/impact_matrix.parquet"
metrics_path = "outputs/models/cv_metrics.json"
imp_path_l = "outputs/models/importance_y_lbmp.json"
shap_path_l = "outputs/analysis/shap_values_y_lbmp.parquet"

impact_mtime = os.path.getmtime(impact_path) if os.path.exists(impact_path) else 0
metrics_mtime = os.path.getmtime(metrics_path) if os.path.exists(metrics_path) else 0
imp_mtime_l = os.path.getmtime(imp_path_l) if os.path.exists(imp_path_l) else 0
shap_mtime_l = os.path.getmtime(shap_path_l) if os.path.exists(shap_path_l) else 0

total_mtime = impact_mtime + metrics_mtime + imp_mtime_l + shap_mtime_l

impact_df, metrics, importance_data, shap_data, shap_meta = load_data(total_mtime, total_mtime)

# Sidebar Header & Filters
st.sidebar.header("Dashboard Controls")

# Fixed Target as requested
selected_target = "y_lbmp"
selected_target_label = "Overall Price (LBMP)"

# Map Section
with st.expander("Explore NYISO Zones", expanded=True):
    col_map, col_desc = st.columns([2, 1])
    with col_map:
        st.pydeck_chart(pdk.Deck(
            map_style=None,
            initial_view_state=pdk.ViewState(
                latitude=42.5,
                longitude=-75.5,
                zoom=5.5,
                pitch=0,
            ),
            layers=[
                pdk.Layer(
                    "ScatterplotLayer",
                    data=ZONE_COORDS,
                    get_position='[lon, lat]',
                    get_color='[200, 30, 0, 160]',
                    get_radius=15000,
                    pickable=True,
                ),
                pdk.Layer(
                    "TextLayer",
                    data=ZONE_COORDS,
                    get_position='[lon, lat]',
                    get_text='name',
                    get_size=16,
                    get_color=[0, 0, 0],
                    get_alignment_baseline="'bottom'",
                ),
            ],
            tooltip={"text": "{name}"}
        ))
    with col_desc:
        st.markdown("**Zone Definitions:**")
        for z, info in ZONE_INFO.items():
            st.markdown(f"- **{z}**: {info['name']}")

# Metrics Section
st.header(f"Model Performance: {selected_target_label}")
target_metrics = metrics.get(selected_target, {})

if target_metrics:
    cols = st.columns(3)
    cols[0].metric("Baseline RMSE", f"{target_metrics['baseline']['rmse']:.2f}")
    cols[1].metric("XGBoost RMSE", f"{target_metrics['xgb']['rmse']:.2f}")
    cols[2].metric("R2 Score", f"{target_metrics['xgb']['r2']:.2f}")
    
    st.subheader("Performance by Zone")
    if 'by_zone' in target_metrics:
        rows = []
        for z, m in target_metrics['by_zone'].items():
            rows.append({"Zone": z, "XGB RMSE": m['xgb_rmse'], "Base RMSE": m['base_rmse']})
        perf_df = pd.DataFrame(rows)
        st.dataframe(perf_df, hide_index=True)

    # Feature Importance
    if selected_target in importance_data:
        st.subheader("Feature Importance (XGBoost Gain)")
        imp_dict = importance_data[selected_target]
        imp_df = pd.DataFrame(list(imp_dict.items()), columns=['Feature', 'Gain']).sort_values('Gain', ascending=True)
        # Take top 15
        fig_imp = px.bar(
            imp_df.tail(15), 
            x='Gain', y='Feature', 
            orientation='h',
            title=f"Top Features for {selected_target_label}"
        )
        st.plotly_chart(fig_imp, width="stretch")

    # SHAP Feature Contribution
    if selected_target in shap_data:
        st.subheader(f"Model Interpretability: {selected_target_label} (SHAP)")
        st.write("SHAP values represent the contribution of each feature to the model's prediction relative to the average.")
        
        df_target_shap = shap_data[selected_target]
        shap_cols = [c for c in df_target_shap.columns if c.startswith('shap_')]
        
        # Calculate mean absolute SHAP per feature
        mean_shap = df_target_shap[shap_cols].abs().mean().sort_values(ascending=True)
        # Rename for display
        mean_shap.index = [c.replace('shap_', '') for c in mean_shap.index]
        
        fig_shap = px.bar(
            mean_shap.tail(15), 
            x=0, y=mean_shap.tail(15).index, 
            orientation='h',
            labels={'0': 'Mean Absolute SHAP (impact)', 'y': 'Feature'},
            title=f"Global Feature Impact: {selected_target_label}"
        )
        st.plotly_chart(fig_shap, width="stretch")
        
        # SHAP Dependence Plots
        st.subheader("Feature Dependence (SHAP)")
        st.write("These plots show how the value of a feature impacts the price prediction across different seasons.")
        
        # User requested specific features + dynamic selector
        available_features = [c.replace('shap_', '') for c in shap_cols]
        default_features = [f for f in ['system_load_mw', 'temperature_2m', 'relative_humidity_2m', 'solar_cf', 'wind_cf'] if f in available_features]
        # Adding the top feature if not already in defaults
        top_feature = mean_shap.index[-1]
        if top_feature not in default_features:
            default_features.insert(0, top_feature)
            
        selected_features = st.multiselect(
            "Select features to visualize", 
            available_features, 
            default=default_features
        )
        
        for feat in selected_features:
            st.write(f"**Deep Dive: {feat}**")
            fig_scatter = px.scatter(
                df_target_shap, 
                x=feat, 
                y=f"shap_{feat}",
                color='season',
                category_orders={"season": ["Winter", "Spring", "Summer", "Fall"]},
                title=f"SHAP Dependence: {feat}",
                labels={
                    feat: f"Feature Value ({feat})", 
                    f"shap_{feat}": "SHAP Impact ($/MWh)",
                    "season": "Season"
                },
                opacity=0.7,
                color_discrete_sequence=px.colors.qualitative.Safe
            )
            fig_scatter.add_hline(y=0, line_dash="dash", line_color="gray")
            st.plotly_chart(fig_scatter, width="stretch")
else:
    st.warning(f"Metrics for {selected_target_label} not found.")

# Impact Analysis Section
st.header(f"Renewable Impact: {selected_target_label}")
if impact_df is not None and not impact_df.empty:
    
    # Proxy Selector
    proxies = sorted(impact_df['proxy_type'].unique())
    proxy_type = st.sidebar.selectbox("Renewable Proxy", proxies)
    
    # Zone Selector
    zones = sorted(impact_df['zone'].unique())
    # Map back to friendly names if possible
    friendly_zones = [ZONE_NAMES.get(z, z) for z in zones]
    selected_zone_label = st.sidebar.selectbox("Zone", friendly_zones)
    # Reverse lookup
    selected_zone = [k for k, v in ZONE_NAMES.items() if v == selected_zone_label][0] if selected_zone_label in ZONE_NAMES.values() else selected_zone_label
    
    # Filter Data for general metrics
    filtered_df = impact_df[
        (impact_df['target'] == selected_target) &
        (impact_df['zone'] == selected_zone) & 
        (impact_df['proxy_type'] == proxy_type)
    ]
    
    # Aggregated Metric
    avg_delta = filtered_df['delta_per_10pct_cf'].mean()
    st.metric(f"Avg Impact per +10% {proxy_type} CF", f"{avg_delta:.4f} $/MWh", 
              help="Change in selected price component for a +0.1 increase in capacity factor.")
    
    # --- New Granular Visualizations ---
    st.subheader("Granular Impact Patterns")
    
    col1, col2 = st.columns(2)
    
    with col1:
        # 1. Hourly Trend
        hourly_plot_df = filtered_df.copy()
        if proxy_type == 'solar':
            # Apply daylight mask per month before averaging across the year
            def is_daylight(row):
                start, end = SOLAR_HOURS.get(row['month'], (0, 23))
                return start <= row['hour'] <= end
            
            daylight_mask = hourly_plot_df.apply(is_daylight, axis=1)
            hourly_plot_df = hourly_plot_df[daylight_mask]

        hourly_df = hourly_plot_df.groupby('hour')['delta_per_10pct_cf'].mean().reset_index()
        fig_hour = px.line(
            hourly_df, x='hour', y='delta_per_10pct_cf',
            labels={'hour': 'Hour of Day', 'delta_per_10pct_cf': 'Impact ($/MWh)'},
            title=f"Avg Hourly Impact Profile ({proxy_type})",
            markers=True
        )
        fig_hour.update_layout(xaxis=dict(tickmode='linear', tick0=0, dtick=2))
        st.plotly_chart(fig_hour, width="stretch")
        
    with col2:
        # 2. Heatmap: Month x Hour
        if 'month' in filtered_df.columns:
            heatmap_data = filtered_df.groupby(['month', 'hour'])['delta_per_10pct_cf'].mean().unstack()
            
            # Mask non-solar hours if Solar proxy
            if proxy_type == 'solar':
                # Create a mask
                mask = pd.DataFrame(index=heatmap_data.index, columns=heatmap_data.columns)
                for month in mask.index:
                    start, end = SOLAR_HOURS.get(month, (0, 23))
                    # Mark valid hours as True
                    valid_hours = [h for h in mask.columns if start <= h <= end]
                    mask.loc[month, valid_hours] = 1.0
                
                # Apply mask (multiply by 1 or NAN)
                # Keep original values where mask is 1, else NaN
                heatmap_data = heatmap_data[mask == 1.0]

            fig_heat = px.imshow(
                heatmap_data,
                labels=dict(x="Hour of Day", y="Month", color="Impact ($/MWh)"),
                x=heatmap_data.columns,
                y=heatmap_data.index,
                title=f"Impact Heatmap: Month vs Hour ({proxy_type})",
                color_continuous_scale="RdBu_r", # Red for positive price impact, Blue for negative (saving)
                color_continuous_midpoint=0
            )
            st.plotly_chart(fig_heat, width="stretch")
        else:
            st.info("Month data not available for heatmap.")

    # 3. Regime View (Existing)
    st.subheader("Impact by Market Regime")
    regime_df = filtered_df.groupby(['season', 'is_peak'])['delta_per_10pct_cf'].mean().reset_index()
    fig_regime = px.bar(
        regime_df, 
        x='season', 
        y='delta_per_10pct_cf', 
        color='is_peak', 
        barmode='group',
        labels={'delta_per_10pct_cf': 'Impact ($/MWh)', 'season': 'Season', 'is_peak': 'Peak Status'},
        title=f"Impact by Season and Peak Status ({selected_zone_label})"
    )
    st.plotly_chart(fig_regime, width="stretch")

    # 4. Top Zones (Global View)
    st.subheader(f"Zonal Comparison: {proxy_type} Impact")
    all_zones_df = impact_df[
        (impact_df['target'] == selected_target) & 
        (impact_df['proxy_type'] == proxy_type)
    ]
    ranking = all_zones_df.groupby('zone')['delta_per_10pct_cf'].mean().sort_values()
    ranking.index = [ZONE_NAMES.get(z, z) for z in ranking.index]
    
    fig_zones = px.bar(
        x=ranking.index, 
        y=ranking.values, 
        labels={'x': 'Zone', 'y': 'Avg Delta ($/MWh)'},
        title=f"Average {selected_target_label} Impact by Zone (+10% {proxy_type} CF)"
    )
    st.plotly_chart(fig_zones, width="stretch")
    
else:
    st.warning("Impact matrix not found or empty.")
