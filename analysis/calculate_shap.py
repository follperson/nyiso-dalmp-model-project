import pandas as pd
import numpy as np
import yaml
import os
import argparse
import logging
import json
import xgboost as xgb
import shap

logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(message)s')

def calculate_shap(config_path, input_path, models_dir, output_dir):
    with open(config_path, 'r') as f:
        config = yaml.safe_load(f)
        
    os.makedirs(output_dir, exist_ok=True)
    
    targets = ['y_lbmp']
    
    with open(os.path.join(models_dir, "model_features.json"), 'r') as f:
        feature_cols = json.load(f)
        
    df = pd.read_parquet(input_path)
    
    # Pre-process DF once for all models
    df_clean = df.dropna(subset=targets)
    
    # Filter to analysis period first to save memory
    analysis_start = pd.Timestamp("2025-01-01", tz="UTC")
    analysis_end = pd.Timestamp("2025-12-31 23:59:59", tz="UTC")
    analysis_df = df_clean[(df_clean['timestamp'] >= analysis_start) & (df_clean['timestamp'] <= analysis_end)].copy()
    
    if analysis_df.empty:
        logging.warning("Analysis DF is empty!")
        return

    # Create encoded version for the model
    df_encoded = pd.get_dummies(analysis_df, columns=['zone', 'season'], drop_first=False)
    for c in feature_cols:
        if c not in df_encoded.columns:
            df_encoded[c] = 0
    
    if analysis_df.empty:
        logging.warning("Analysis DF is empty!")
        return

    # Sample for speed (e.g., 2000 random rows)
    sample_size = min(2000, len(analysis_df))
    # We sample indices to keep encoded and original rows aligned
    sample_indices = np.random.choice(analysis_df.index, size=sample_size, replace=False)
    
    sample_df_meta = analysis_df.loc[sample_indices]
    X_sample = df_encoded.loc[sample_indices][feature_cols]

    shap_results = {}

    for target_col in targets:
        logging.info(f"--- Calculating SHAP for {target_col} ---")
        # Load Model
        model_path = os.path.join(models_dir, f"xgb_model_{target_col}.json")
        xgb_model = xgb.XGBRegressor()
        xgb_model.load_model(model_path)
        
        # Calculate SHAP values
        explainer = shap.TreeExplainer(xgb_model)
        shap_values = explainer.shap_values(X_sample)
        
        # Save SHAP values as parquet (one per target)
        shap_df = pd.DataFrame(shap_values, columns=[f"shap_{c}" for c in feature_cols])
        # Add original feature values for the dashboard to correlate
        for c in feature_cols:
            shap_df[c] = X_sample[c].values
        
        # Add season for coloring in dashboard
        shap_df['season'] = sample_df_meta['season'].values
            
        out_file = os.path.join(output_dir, f"shap_values_{target_col}.parquet")
        shap_df.to_parquet(out_file)
        logging.info(f"Saved SHAP values to {out_file}")
        
        # Store metadata (expected value)
        expected_value = float(explainer.expected_value) if isinstance(explainer.expected_value, (float, np.float32, np.float64)) else float(explainer.expected_value[0])
        shap_results[target_col] = {
            "expected_value": expected_value
        }

    # Save meta
    with open(os.path.join(output_dir, "shap_meta.json"), 'w') as f:
        json.dump(shap_results, f, indent=2)

if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--config", default="config.yaml")
    parser.add_argument("--input_path", default="outputs/features/model_frame.parquet")
    parser.add_argument("--models_dir", default="outputs/models")
    parser.add_argument("--output_dir", default="outputs/analysis")
    args = parser.parse_args()
    
    calculate_shap(args.config, args.input_path, args.models_dir, args.output_dir)
