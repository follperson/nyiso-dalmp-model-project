import pandas as pd
import argparse
import logging
import os

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s'
)

def validate(input_path):
    if not os.path.exists(input_path):
        logging.error(f"Input path does not exist: {input_path}")
        return

    logging.info(f"Validating {input_path}")
    try:
        df = pd.read_parquet(input_path)
    except Exception as e:
        logging.error(f"Failed to read parquet: {e}")
        return

    # Check columns
    expected_cols = ['timestamp', 'zone', 'lbmp']
    missing_cols = [c for c in expected_cols if c not in df.columns]
    if missing_cols:
        logging.error(f"Missing columns: {missing_cols}")
    else:
        logging.info("All expected columns present.")

    # Check date range
    if 'timestamp' in df.columns:
        min_ts = df['timestamp'].min()
        max_ts = df['timestamp'].max()
        logging.info(f"Date range: {min_ts} to {max_ts}")
        
        # Check for gaps (per zone)
        zones = df['zone'].unique()
        logging.info(f"Zones found: {zones}")
        
        for z in zones:
            z_df = df[df['zone'] == z]
            # Expected count?
            # Hours between min and max
            expected_hours = pd.date_range(start=min_ts, end=max_ts, freq='h').shape[0]
            actual_hours = z_df.shape[0]
            if actual_hours != expected_hours:
                # This might happen due to DST or missing data.
                # Just report it.
                logging.warning(f"Zone {z}: Expected {expected_hours} hours, found {actual_hours} hours.")
            else:
                logging.info(f"Zone {z}: Full coverage ({actual_hours} hours).")
                
    # Check for nulls
    null_counts = df.isnull().sum()
    if null_counts.any():
        logging.warning(f"Null values found:\n{null_counts[null_counts > 0]}")
    else:
        logging.info("No null values found in key columns.")

if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--input_path", default="outputs/clean/da_lbmp_zonal.parquet")
    args = parser.parse_args()
    
    validate(args.input_path)
