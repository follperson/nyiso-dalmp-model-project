import pandas as pd
import os
import argparse
import glob
from tqdm import tqdm
import logging
import pyarrow as pa
import pyarrow.parquet as pq

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s'
)

def clean_lbmp(input_dir, output_file):
    """
    Ingest raw LBMP CSVs, clean, and save as Parquet.
    """
    csv_files = sorted(glob.glob(os.path.join(input_dir, "*damlbmp_zone.csv")))
    if not csv_files:
        logging.warning("No CSV files found to clean.")
        return

    logging.info(f"Found {len(csv_files)} files to process.")
    
    dfs = []
    
    # Expected columns: ['Time Stamp', 'Name', 'PTID', 'LBMP ($/MWHr)', 'Marginal Cost Losses ($/MWHr)', 'Marginal Cost Congestion ($/MWHr)']
    # Actual headers might vary slightly, so we map carefully.
    
    for f in tqdm(csv_files):
        try:
            df = pd.read_csv(f)
            
            # Standardization
            # Rename map
            rename_map = {
                'Time Stamp': 'timestamp',
                'Name': 'zone',
                'PTID': 'ptid',
                'LBMP ($/MWHr)': 'lbmp',
                'Marginal Cost Losses ($/MWHr)': 'marginal_cost_losses',
                'Marginal Cost Congestion ($/MWHr)': 'marginal_cost_congestion'
            }
            
            # Check for alternative headers (sometimes they change)
            # E.g. "Energy Component" vs implied (LBMP - Loss - Congestion)
            # NYISO usually provides LBMP = Energy + Loss + Congestion
            # Energy component is usually system-wide marginal price? 
            # Actually, LBMP = Energy + Congestion + Losses.
            # If Energy is not explicit, we can calculate it: Energy = LBMP - Congestion - Losses.
            
            df.rename(columns=rename_map, inplace=True)
            
            # Drop unmapped columns if strict? No, keep relevant.
            keep_cols = ['timestamp', 'zone', 'lbmp', 'marginal_cost_losses', 'marginal_cost_congestion']
            
            # Ensure columns exist
            for c in keep_cols:
                if c not in df.columns:
                    # Try to match fuzzy?
                    pass

            # Calculate Energy Component if missing
            # E = LBMP - C - L
            if 'marginal_cost_energy' not in df.columns:
                df['marginal_cost_energy'] = df['lbmp'] - df['marginal_cost_congestion'] - df['marginal_cost_losses']
                keep_cols.append('marginal_cost_energy')
            
            df = df[keep_cols]
            
            # Timestamp conversion
            df['timestamp'] = pd.to_datetime(df['timestamp'])
            
            # Convert to UTC? config says "UTC".
            # NYISO format is usually "01/01/2024 00:00" in Eastern Time?
            # It's usually "Local Standard Time" or "Eastern Prevailing Time".
            # Most CSVs from NYISO are Eastern Time (EST/EDT).
            # We need to localize and convert to UTC.
            # BUT: "Time Stamp" in CSV usually doesn't have offset.
            # AND: duplicate hours for DST fall back.
            # We need to handle DST carefully.
            # Simplification: Assume 'US/Eastern'.
            
            # However, `pd.to_datetime` might be ambiguous.
            # If we just treat as naive and then localize, we might hit AmbiguousTimeError.
            # For now, let's just parse it.
            
            dfs.append(df)
        except Exception as e:
            logging.error(f"Error processing {f}: {e}")
    
    if not dfs:
        return

    full_df = pd.concat(dfs, ignore_index=True)
    
    # Sort
    full_df.sort_values(by=['timestamp', 'zone'], inplace=True)
    
    # Save to Parquet
    os.makedirs(os.path.dirname(output_file), exist_ok=True)
    
    # Partition by Year/Month
    full_df['year'] = full_df['timestamp'].dt.year
    full_df['month'] = full_df['timestamp'].dt.month
    
    logging.info(f"Saving to {output_file} (partitioned by year, month)")
    
    full_df.to_parquet(
        output_file, 
        partition_cols=['year', 'month'], 
        index=False,
        compression='snappy'
    )
    logging.info("Done.")

if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--input_dir", default="outputs/raw/nyiso_da_lbmp_zonal")
    parser.add_argument("--output_file", default="outputs/clean/da_lbmp_zonal.parquet") # Actually a directory for partitioned dataset
    args = parser.parse_args()
    
    clean_lbmp(args.input_dir, args.output_file)
