import pandas as pd
import numpy as np
import yaml
import os
import argparse
import logging
import json
import glob

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s'
)

def build_features(config_path, output_dir):
    with open(config_path, 'r') as f:
        config = yaml.safe_load(f)
        
    # Paths
    lbmp_path = "outputs/clean/da_lbmp_zonal.parquet"
    load_path = "outputs/clean/da_load_zonal.parquet"
    weather_dir = "outputs/features/weather"
    
    # 1. Load LBMP
    logging.info("Loading LBMP data...")
    if not os.path.exists(lbmp_path):
        logging.error(f"LBMP data not found at {lbmp_path}")
        return
    
    lbmp_df = pd.read_parquet(lbmp_path)
    # Ensure timestamp is datetime and UTC
    lbmp_df['timestamp'] = pd.to_datetime(lbmp_df['timestamp']).dt.tz_convert('UTC') if lbmp_df['timestamp'].dt.tz else pd.to_datetime(lbmp_df['timestamp']).dt.tz_localize('UTC')
    
    # 1b. Map Zone Names to Letters
    # A=WEST, B=GENESE, C=CENTRL, D=NORTH, E=MHK VL, F=CAPITL, G=HUD VL, H=MILLWD, I=DUNWOD, J=N.Y.C., K=LONGIL
    zone_map = {
        'WEST': 'A',
        'GENESE': 'B',
        'CENTRL': 'C',
        'NORTH': 'D',
        'MHK VL': 'E',
        'CAPITL': 'F',
        'HUD VL': 'G',
        'MILLWD': 'H',
        'DUNWOD': 'I',
        'N.Y.C.': 'J',
        'LONGIL': 'K'
    }
    lbmp_df['zone_name'] = lbmp_df['zone']
    lbmp_df['zone'] = lbmp_df['zone_name'].map(zone_map)
    # Filter out unmapped zones (External proxies etc)
    lbmp_df = lbmp_df.dropna(subset=['zone'])

    # 1.5 Load Load Forecast
    logging.info("Loading Load Forecast data...")
    if os.path.exists(load_path):
        load_df = pd.read_parquet(load_path)
        # Ensure timestamp (UTC)
        load_df['timestamp'] = pd.to_datetime(load_df['timestamp']).dt.tz_localize('UTC') if load_df['timestamp'].dt.tz is None else pd.to_datetime(load_df['timestamp']).dt.tz_convert('UTC')
        
        # Map Zones (using same map)
        # load_df 'zone' is CAPITL, WEST, etc.
        load_df['zone'] = load_df['zone'].map(zone_map)
        load_df = load_df.dropna(subset=['zone'])
        
        # Join
        lbmp_df = pd.merge(lbmp_df, load_df[['timestamp', 'zone', 'load_mw', 'system_load_mw']], on=['timestamp', 'zone'], how='left')
    else:
        logging.warning(f"Load data not found at {load_path}")
    
    # 2. Load Weather
    logging.info("Loading Weather data...")
    weather_files = glob.glob(os.path.join(weather_dir, "weather_*.parquet"))
    if not weather_files:
        logging.error("No weather files found.")
        return
        
    weather_dfs = []
    for f in weather_files:
        w_df = pd.read_parquet(f)
        weather_dfs.append(w_df)
        
    weather_df = pd.concat(weather_dfs, ignore_index=True)
    # Ensure timestamp
    weather_df['timestamp'] = pd.to_datetime(weather_df['timestamp'])
    
    # 3. Join
    logging.info("Joining LBMP and Weather...")
    # Inner join? Or Left on LBMP? Left on LBMP is safer to preserve market hours.
    # Weather might be slightly different.
    
    # Check duplicates
    if weather_df.duplicated(subset=['timestamp', 'zone']).any():
        logging.warning("Duplicate timestamp-zone pairs in weather data. Deduplicating...")
        weather_df.drop_duplicates(subset=['timestamp', 'zone'], inplace=True)
        
    merged_df = pd.merge(lbmp_df, weather_df, on=['timestamp', 'zone'], how='left')
    
    # 4. Calendar Features
    logging.info("Generating Calendar Features...")
    merged_df['hour'] = merged_df['timestamp'].dt.hour
    merged_df['day_of_week'] = merged_df['timestamp'].dt.dayofweek # 0=Mon, 6=Sun
    merged_df['month'] = merged_df['timestamp'].dt.month
    merged_df['is_weekend'] = merged_df['day_of_week'] >= 5
    
    # 5. Regime Features
    logging.info("Generating Regime Features...")
    # Season
    def get_season(month):
        if month in [12, 1, 2]: return 'Winter'
        elif month in [3, 4, 5]: return 'Spring'
        elif month in [6, 7, 8]: return 'Summer'
        else: return 'Fall'
        
    merged_df['season'] = merged_df['month'].apply(get_season)
    
    # Peak
    peak_conf = config['features']['peak_definition']
    
    if peak_conf.get('enabled', True):
        start_h = peak_conf['peak_hours_local']['start_hour']
        end_h = peak_conf['peak_hours_local']['end_hour']
        weekdays_only = peak_conf.get('peak_weekdays_only', True)
        
        # Need local time for peak? NYISO peak is based on Eastern Time.
        # Convert to Eastern
        timestamps_local = merged_df['timestamp'].dt.tz_convert(peak_conf.get('local_timezone_for_peak', 'America/New_York'))
        local_hour = timestamps_local.dt.hour
        local_dow = timestamps_local.dt.dayofweek
        
        is_peak_hour = (local_hour >= start_h) & (local_hour <= end_h)
        if weekdays_only:
            is_peak_day = local_dow < 5
            merged_df['is_peak'] = is_peak_hour & is_peak_day
        else:
            merged_df['is_peak'] = is_peak_hour
            
    # 6. Renewable Proxies (Capacity Factors)
    logging.info("Generating Renewable Proxies...")
    # Normalize to [0, 1]
    
    vars_map = config['renewables_proxy']['weather']['variables']
    
    feature_cols = []
    
    if 'solar' in vars_map:
        # shortwave_radiation (W/m2)
        # Typically max is ~1000.
        col = vars_map['solar'][0]
        # Calculate max per zone? Or global max?
        # Per zone is better to normalize local capacity.
        # But we want a physically meaningful proxy.
        # Let's normalize by global 99.9th percentile to be robust?
        # Or simple max.
        
        # Strategy: Per-zone max scaling.
        # "Capacity Factor" = Val / Max(Val)
        merged_df['solar_cf'] = merged_df.groupby('zone')[col].transform(lambda x: x / x.quantile(0.999))
        merged_df['solar_cf'] = merged_df['solar_cf'].clip(0, 1)
        feature_cols.append('solar_cf')
        
    if 'wind' in vars_map:
        col = vars_map['wind'][0]
        # Wind power is cubic with speed... but "proxy" implies we want generation proxy?
        # Simple linear wind_speed proxy is often used as a feature, not direct generation.
        # But for "MW increment" we want generation.
        # Let's use wind speed normalized?
        # Actually, let's just use raw weather vars as features for the MODEL, 
        # but for IMPACT ANALYSIS we need a "Capacity Factor" interpretation.
        # Config says: "proxy_to_mw: method: percentile_scaling".
        # Let's create 'wind_cf' similarly.
        
        merged_df['wind_cf'] = merged_df.groupby('zone')[col].transform(lambda x: x / x.quantile(0.999))
        merged_df['wind_cf'] = merged_df['wind_cf'].clip(0, 1)
        feature_cols.append('wind_cf')

    # 7. Targets
    logging.info("Generating Targets...")
    merged_df['y_lbmp'] = merged_df['lbmp']
    
    target_cols = ['y_lbmp']
    
    # Basis logic removed as we are not tracking congestion anymore
    # if config['targets'].get('basis', {}).get('enabled', False):
    #     ref_zone = config['targets']['basis']['reference_zone']
    #     ...
        
    # 8. Save
    os.makedirs(output_dir, exist_ok=True)
    output_path = os.path.join(output_dir, "model_frame.parquet")
    logging.info(f"Saving to {output_path}")
    merged_df.to_parquet(output_path, index=False)
    
    # 9. Manifest
    manifest = {
        "key_columns": ["timestamp", "zone"],
        "target_columns": target_cols,
        "feature_columns": {
            "calendar": ["hour", "day_of_week", "month", "is_weekend"],
            "regime": ["season", "is_peak"],
            "weather_proxy": feature_cols,
            "load_features": ["load_mw", "system_load_mw"],
            "raw_weather": [v for vals in vars_map.values() for v in vals]
        },
        "details": {
            "rows": len(merged_df),
            "zones": merged_df['zone'].nunique()
        }
    }
    
    manifest_path = os.path.join(output_dir, "feature_manifest.json")
    with open(manifest_path, 'w') as f:
        json.dump(manifest, f, indent=2)
        
    logging.info(f"Saved manifest to {manifest_path}")

if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--config", default="config.yaml")
    parser.add_argument("--output_dir", default="outputs/features")
    args = parser.parse_args()
    
    build_features(args.config, args.output_dir)
