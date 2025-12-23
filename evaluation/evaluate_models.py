import pandas as pd
import numpy as np
import yaml
import os
import argparse
import logging
import joblib
import json
import xgboost as xgb
from sklearn.metrics import mean_absolute_error, mean_squared_error, r2_score

logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(message)s')

def evaluate_models(config_path, input_path, models_dir):
    with open(config_path, 'r') as f:
        config = yaml.safe_load(f)
        
    logging.info("Loading evaluation data...")
    df = pd.read_parquet(input_path)
    
    # Needs to match training split logic.
    # ideally training script would save the split or test set indices.
    # Validating on 2025
    split_date = pd.Timestamp("2025-01-01", tz="UTC")
    
    # Also need preprocessing logic (OHE) or just use model on raw if pipeline?
    # Our training script did manual OHE. We must replicate.
    # Better: Save the preprocessor/pipeline.
    # But since we kept it simple, let's replicate OHE.
    
    targets = ['y_lbmp']
    all_metrics = {}
    
    # Feature columns loaded from trained model artifacts
    with open(os.path.join(models_dir, "model_features.json"), 'r') as f:
        feature_cols = json.load(f)
        
    # Preprocess
    df_clean = df.dropna(subset=targets)
    df_encoded = pd.get_dummies(df_clean, columns=['zone', 'season'], drop_first=False)
    
    # Ensure all model features exist
    for c in feature_cols:
        if c not in df_encoded.columns:
            df_encoded[c] = 0
            
    test_df = df_encoded[df_encoded['timestamp'] >= split_date].copy()
    logging.info(f"Test size: {len(test_df)}")
    
    # Needs original zone names for stratification
    test_indices = test_df.index
    original_test = df_clean.loc[test_indices]
    
    for target_col in targets:
        logging.info(f"--- Evaluating {target_col} ---")
        X_test = test_df[feature_cols]
        y_test = test_df[target_col]
        
        metrics = {}
        
        # 1. Evaluate XGBoost
        xgb_model = xgb.XGBRegressor()
        xgb_model.load_model(os.path.join(models_dir, f"xgb_model_{target_col}.json"))
        
        y_pred_xgb = xgb_model.predict(X_test)
        
        metrics['xgb'] = {
            "rmse": float(np.sqrt(mean_squared_error(y_test, y_pred_xgb))),
            "mae": float(mean_absolute_error(y_test, y_pred_xgb)),
            "r2": float(r2_score(y_test, y_pred_xgb))
        }
        
        # 2. Evaluate Baseline
        baseline_means = joblib.load(os.path.join(models_dir, f"baseline_means_{target_col}.pkl"))
        
        def predict_baseline(row):
            key = (row['zone'], row['month'], row['day_of_week'], row['hour'])
            return baseline_means.get(key, 0.0)
            
        y_pred_base = original_test.apply(predict_baseline, axis=1)
        
        metrics['baseline'] = {
            "rmse": float(np.sqrt(mean_squared_error(y_test, y_pred_base))),
            "mae": float(mean_absolute_error(y_test, y_pred_base)),
            "r2": float(r2_score(y_test, y_pred_base))
        }
        
        # 3. Stratified Metrics (by Zone)
        zone_metrics = {}
        zones = original_test['zone'].unique()
        
        for z in zones:
            mask = original_test['zone'] == z
            y_true_z = y_test[mask]
            y_pred_xgb_z = y_pred_xgb[mask]
            y_pred_base_z = y_pred_base[mask]
            
            zone_metrics[z] = {
                "xgb_rmse": float(np.sqrt(mean_squared_error(y_true_z, y_pred_xgb_z))),
                "base_rmse": float(np.sqrt(mean_squared_error(y_true_z, y_pred_base_z)))
            }
        
        metrics['by_zone'] = zone_metrics
        all_metrics[target_col] = metrics
        
    # Save metrics
    with open(os.path.join(models_dir, "cv_metrics.json"), 'w') as f:
        json.dump(all_metrics, f, indent=2)
        
    logging.info(f"Saved consolidated metrics to {models_dir}/cv_metrics.json")
    return
    
    # Save predictions for analysis?
    # Maybe useful for debugging
    # test_df[['timestamp', 'y_congestion', 'pred_xgb', 'pred_base']].to_parquet(...)

if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--config", default="config.yaml")
    parser.add_argument("--input_path", default="outputs/features/model_frame.parquet")
    parser.add_argument("--models_dir", default="outputs/models")
    args = parser.parse_args()
    
    evaluate_models(args.config, args.input_path, args.models_dir)
