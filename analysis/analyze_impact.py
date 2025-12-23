import pandas as pd
import numpy as np
import yaml
import os
import argparse
import logging
import joblib
import json
import xgboost as xgb

logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(message)s')

def analyze_impact(config_path, input_path, models_dir, output_dir):
    with open(config_path, 'r') as f:
        config = yaml.safe_load(f)
        
    os.makedirs(output_dir, exist_ok=True)
    
    targets = ['y_lbmp']
    all_target_results = []
    
    with open(os.path.join(models_dir, "model_features.json"), 'r') as f:
        feature_cols = json.load(f)
        
    df = pd.read_parquet(input_path)
    
    # Pre-process DF once for all models
    df_clean = df.dropna(subset=targets)
    df_encoded = pd.get_dummies(df_clean, columns=['zone', 'season'], drop_first=False)
    for c in feature_cols:
        if c not in df_encoded.columns:
            df_encoded[c] = 0
            
    # Filter to representative period for analysis (Full Year 2025)
    # This ensures we see impacts across all seasons using the most recent data.
    analysis_start = pd.Timestamp("2025-01-01", tz="UTC")
    analysis_end = pd.Timestamp("2025-12-31 23:59:59", tz="UTC")
    analysis_df = df_encoded[(df_encoded['timestamp'] >= analysis_start) & (df_encoded['timestamp'] <= analysis_end)].copy()
    logging.info(f"Analysis DF shape: {analysis_df.shape} (Period: {analysis_start} to {analysis_end})")
    
    if analysis_df.empty:
        logging.warning("Analysis DF is empty! Check split date or timezone.")
        return

    X_base = analysis_df[feature_cols]

    for target_col in targets:
        logging.info(f"--- Analyzing impact for {target_col} ---")
        # Load Model
        model_path = os.path.join(models_dir, f"xgb_model_{target_col}.json")
        xgb_model = xgb.XGBRegressor()
        xgb_model.load_model(model_path)
    
        # Predict Base
        pred_base = xgb_model.predict(X_base)
        
        # Scenarios from config
        increments = config['impact_analysis']['mw_increments']
        
        results = []
        
        # Features to perturb
        proxies = {'solar': 'solar_cf', 'wind': 'wind_cf'}
        
        for p_name, p_col in proxies.items():
            if p_col not in feature_cols:
                continue
                
            X_scen = X_base.copy()
            X_scen[p_col] += 0.1 # "Simulate +10% CF equivalent injection"
            
            pred_scen = xgb_model.predict(X_scen)
            delta = pred_scen - pred_base
            
            impact_df = pd.DataFrame({
                'delta': delta,
                'target': target_col,
                'proxy_type': p_name
            })
            
            # Reconstruct categorical Zone
            zone_cols = [c for c in analysis_df.columns if c.startswith('zone_') and c != 'zone_name']
            impact_df['zone'] = analysis_df[zone_cols].astype(int).idxmax(axis=1).str.replace('zone_', '').values
            impact_df['season'] = analysis_df[[c for c in analysis_df.columns if c.startswith('season_')]].astype(int).idxmax(axis=1).str.replace('season_', '').values
            impact_df['is_peak'] = analysis_df['is_peak'].values
            impact_df['hour'] = analysis_df['hour'].values
            impact_df['month'] = analysis_df['month'].values
            
            results.append(impact_df)
            
        if results:
            target_impacts = pd.concat(results, ignore_index=True)
            all_target_results.append(target_impacts)

    if not all_target_results:
        logging.warning("No results to aggregate!")
        return

    full_impact = pd.concat(all_target_results, ignore_index=True)
    logging.info(f"Full Impact Shape: {full_impact.shape}")
    
    # Aggregation - Include Hour and Month for visualization granularity
    summary = full_impact.groupby(['target', 'zone', 'season', 'month', 'hour', 'is_peak', 'proxy_type'])['delta'].mean().reset_index()
    summary['delta_per_10pct_cf'] = summary['delta']
    
    logging.info("Sample Impact Results:")
    print(summary.head())
    
    # Save
    out_file = os.path.join(output_dir, "impact_matrix.parquet")
    summary.to_parquet(out_file)
    logging.info(f"Saved {out_file}")

if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--config", default="config.yaml")
    parser.add_argument("--input_path", default="outputs/features/model_frame.parquet")
    parser.add_argument("--models_dir", default="outputs/models")
    parser.add_argument("--output_dir", default="outputs/analysis")
    args = parser.parse_args()
    
    analyze_impact(args.config, args.input_path, args.models_dir, args.output_dir)
