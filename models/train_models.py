import pandas as pd
import numpy as np
import yaml
import os
import argparse
import logging
import joblib
import json
from datetime import timedelta
import xgboost as xgb
from sklearn.metrics import mean_absolute_error, mean_squared_error, r2_score

logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(message)s')

def train_models(config_path, input_path, output_dir):
    with open(config_path, 'r') as f:
        config = yaml.safe_load(f)
        
    os.makedirs(output_dir, exist_ok=True)
    
    logging.info("Loading model frame...")
    df = pd.read_parquet(input_path)
    
    # Preprocessing
    # Drop rows with Nan targets or inputs?
    # XGBoost handles NaNs, but baseline might not.
    
    targets = ['y_lbmp']
    results = {}
    
    # Feature columns from manifest or dynamic?
    # Let's use manifest if available, else derive.
    # Dynamic: numeric cols + categorical (day_of_week, hour, month, zone, season)
    
    # numeric: solar_cf, wind_cf, temperature_2m, relative_humidity_2m
    # categorical: zone, season
    # cyclical/time: hour, day_of_week, month, is_weekend, is_peak
    
    feature_cols = [
        'solar_cf', 'wind_cf', 'temperature_2m', 'relative_humidity_2m',
        'hour', 'day_of_week', 'month', 'is_weekend', 'is_peak',
        'load_mw', 'system_load_mw'
    ]
    
    # One-hot encode zone and season?
    # XGBoost can handle category type with enable_categorical=True, but let's be explicit with OHE or use numerical encoding for zone?
    # Zones are few (11). OHE is fine.
    
    logging.info("Preprocessing...")
    
    # Drop NAs in features
    df = df.dropna(subset=feature_cols + targets)
    
    # OHE
    df_encoded = pd.get_dummies(df, columns=['zone', 'season'], drop_first=False) # Keep zone names for clarity or just use dummies
    
    # Update feature cols
    new_features = [c for c in df_encoded.columns if c not in df.columns or c in feature_cols]
    # Filter out non-numeric non-bool
    final_features = []
    for c in new_features:
        if c in targets + ['timestamp', 'y_basis', 'marginal_cost_losses', 'marginal_cost_energy', 'lbmp', 'zone_name']:
            continue
        if pd.api.types.is_numeric_dtype(df_encoded[c]):
            final_features.append(c)
            
    logging.info(f"Features: {final_features}")
    
    # Walk-Forward Validation
    # Config: initial_train_months: 24, step_months: 3, horizon_days: 30
    # Actually, let's keep it simple: Train on all history up to split, test on last year?
    # Or implement true walk-forward.
    
    val_method = config['modeling']['validation']['method']
    
    # Sort by time
    df_encoded = df_encoded.sort_values('timestamp')
    
    # For MVP: Train on all data except last 6 months (Holdout)
    # Then final model on all data?
    # Or just Train/Test split.
    # config: modeling: validation: method: walk_forward
    
    # Let's do a simple TimeSeriesSplit or fixed date split for now to save artifact size/time.
    # Validating on 2025
    split_date = pd.Timestamp("2025-01-01", tz="UTC")
    train_df = df_encoded[df_encoded['timestamp'] < split_date]
    test_df = df_encoded[df_encoded['timestamp'] >= split_date]
    
    logging.info(f"Train/Test Split at {split_date}")
    logging.info(f"Train size: {len(train_df)}")
    logging.info(f"Test size: {len(test_df)}")
    
    X_train = train_df[final_features]
    X_test = test_df[final_features]
    for target_col in targets:
        logging.info(f"--- Training models for {target_col} ---")
        y_train = train_df[target_col]
        y_test = test_df[target_col]
        
        # 1. Baseline: Hour-of-Week Mean per Zone
        logging.info(f"Training Baseline for {target_col}...")
        train_df_orig = df.loc[train_df.index]
        test_df_orig = df.loc[test_df.index]
        
        baseline_means = train_df_orig.groupby(['zone', 'month', 'day_of_week', 'hour'])[target_col].mean().to_dict()
        joblib.dump(baseline_means, os.path.join(output_dir, f"baseline_means_{target_col}.pkl"))
        
        def predict_baseline(row):
            key = (row['zone'], row['month'], row['day_of_week'], row['hour'])
            return baseline_means.get(key, 0.0)
            
        y_pred_base = test_df_orig.apply(predict_baseline, axis=1)
        rmse_base = np.sqrt(mean_squared_error(y_test, y_pred_base))
        logging.info(f"Baseline RMSE ({target_col}): {rmse_base:.4f}")
        
        # 2. XGBoost
        logging.info(f"Training XGBoost for {target_col}...")
        xgb_params = config['modeling']['models']['gbdt']['params'].copy()
        xgb_params['objective'] = 'reg:squarederror'
        
        model = xgb.XGBRegressor(**xgb_params)
        model.fit(X_train, y_train)
        
        y_pred_xgb = model.predict(X_test)
        rmse_xgb = np.sqrt(mean_squared_error(y_test, y_pred_xgb))
        logging.info(f"XGBoost RMSE ({target_col}): {rmse_xgb:.4f}")
        
        # Save Model
        model_path = os.path.join(output_dir, f"xgb_model_{target_col}.json")
        model.get_booster().save_model(model_path)
        
        # Extract and save feature importance
        importance = model.get_booster().get_score(importance_type='gain')
        with open(os.path.join(output_dir, f"importance_{target_col}.json"), 'w') as f:
            json.dump(importance, f, indent=2)
        
        results[target_col] = {
            "baseline_rmse": float(rmse_base),
            "xgb_rmse": float(rmse_xgb)
        }

    # Save feature names
    with open(os.path.join(output_dir, "model_features.json"), 'w') as f:
        json.dump(final_features, f)
        
    # Save metrics
    metrics = {
        "results": results,
        "test_start": str(test_df['timestamp'].min()),
        "test_end": str(test_df['timestamp'].max())
    }
    with open(os.path.join(output_dir, "train_metrics.json"), 'w') as f:
        json.dump(metrics, f, indent=2)

if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--config", default="config.yaml")
    parser.add_argument("--input_path", default="outputs/features/model_frame.parquet")
    parser.add_argument("--output_dir", default="outputs/models")
    args = parser.parse_args()
    
    train_models(args.config, args.input_path, args.output_dir)
