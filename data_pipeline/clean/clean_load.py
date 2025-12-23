import pandas as pd
import glob
import os
import logging

# Configure logging
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')

INPUT_DIR = "outputs/raw/nyiso_isolf"
OUTPUT_FILE = "outputs/clean/da_load_zonal.parquet"

# Map ISOLF CSV headers to Standard Zone Names (Uppercase)
# Based on typical NYISO usage. 
# CSV: Capitl, Centrl, Dunwod, Genese, Hud Vl, Longil, Mhk Vl, Millwd, N.Y.C., North, West
NAME_MAP = {
    "Capitl": "CAPITL",
    "Centrl": "CENTRL",
    "Dunwod": "DUNWOD",
    "Genese": "GENESE",
    "Hud Vl": "HUD VL",
    "Longil": "LONGIL",
    "Mhk Vl": "MHK VL",
    "Millwd": "MILLWD",
    "N.Y.C.": "N.Y.C.",
    "North":  "NORTH",
    "West":   "WEST",
    "NYISO":  "NYISO"
}

def clean_load():
    csv_files = glob.glob(os.path.join(INPUT_DIR, "*.csv"))
    if not csv_files:
        logging.warning("No CSV files found in input directory.")
        return

    logging.info(f"Found {len(csv_files)} CSV files.")
    
    dfs = []
    for f in csv_files:
        try:
            # Read CSV
            df = pd.read_csv(f)
            
            # Standardize Timestamp
            df['Time Stamp'] = pd.to_datetime(df['Time Stamp'], format='%m/%d/%Y %H:%M')
            
            dfs.append(df)
        except Exception as e:
            logging.error(f"Error reading {f}: {e}")
    
    if not dfs:
        return

    full_df = pd.concat(dfs, ignore_index=True)
    full_df = full_df.sort_values('Time Stamp').drop_duplicates('Time Stamp')
    
    # Rename columns
    full_df = full_df.rename(columns=NAME_MAP)
    full_df = full_df.rename(columns={'Time Stamp': 'timestamp'})
    
    # Extract System Load
    system_load = full_df[['timestamp', 'NYISO']].rename(columns={'NYISO': 'system_load_mw'})
    
    # Melt Zonal Loads
    zone_cols = [c for c in full_df.columns if c not in ['timestamp', 'NYISO', 'system_load_mw']]
    melted = full_df.melt(id_vars=['timestamp'], value_vars=zone_cols, var_name='zone', value_name='load_mw')
    
    # Merge System Load back (so every row has zonal load + system load)
    final_df = pd.merge(melted, system_load, on='timestamp', how='left')
    
    # Ensure standard types
    final_df['load_mw'] = final_df['load_mw'].astype(float)
    final_df['system_load_mw'] = final_df['system_load_mw'].astype(float)
    
    # Save
    os.makedirs(os.path.dirname(OUTPUT_FILE), exist_ok=True)
    final_df.to_parquet(OUTPUT_FILE, index=False)
    logging.info(f"Saved cleaned load data to {OUTPUT_FILE}")
    logging.info(f"Shape: {final_df.shape}")
    logging.info(f"Date Range: {final_df['timestamp'].min()} to {final_df['timestamp'].max()}")

if __name__ == "__main__":
    clean_load()
