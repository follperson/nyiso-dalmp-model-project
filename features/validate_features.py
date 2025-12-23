import pandas as pd
import argparse
import logging
import os
import json

logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(message)s')

def validate(input_path, manifest_path):
    if not os.path.exists(input_path):
        logging.error(f"Missing {input_path}")
        return

    df = pd.read_parquet(input_path)
    logging.info(f"Loaded {len(df)} rows, {df.shape[1]} columns")
    
    with open(manifest_path, 'r') as f:
        manifest = json.load(f)
        
    # Check targets (y_congestion)
    if df['y_congestion'].isnull().any():
        n_missing = df['y_congestion'].isnull().sum()
        logging.warning(f"Missing y_congestion values: {n_missing}")
    else:
        logging.info("y_congestion is complete")
        
    # Check features
    if 'solar_cf' in df.columns:
        logging.info(f"solar_cf range: {df['solar_cf'].min()} - {df['solar_cf'].max()}")
        if df['solar_cf'].max() > 1.0001: 
             logging.warning("solar_cf > 1.0")
             
    if 'wind_cf' in df.columns:
        logging.info(f"wind_cf range: {df['wind_cf'].min()} - {df['wind_cf'].max()}")

    # Check raw weather
    for col in ['temperature_2m', 'relative_humidity_2m']:
        if col in df.columns:
            logging.info(f"{col} range: {df[col].min()} - {df[col].max()}")
        else:
            logging.warning(f"Missing {col}")

    # Check regimes
    logging.info(f"Seasons: {df['season'].unique()}")
    if 'is_peak' in df.columns:
        logging.info(f"Peak percentage: {df['is_peak'].mean():.2%}")

if __name__ == "__main__":
    validate("outputs/features/model_frame.parquet", "outputs/features/feature_manifest.json")
