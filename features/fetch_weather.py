import requests
import pandas as pd
import yaml
import os
import argparse
import time
from datetime import datetime
import logging
import openmeteo_requests
import requests_cache
from retry_requests import retry

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s'
)

def fetch_weather(config_path, output_dir):
    """
    Fetch historical weather data for NYISO zones using Open-Meteo.
    """
    with open(config_path, 'r') as f:
        config = yaml.safe_load(f)
    
    zones = config['nyiso']['zones']
    zone_list = config['nyiso']['zones']
    centroids = config['renewables_proxy']['weather']['zone_centroids']
    
    start_date = config['date_range']['start']
    end_date = config['date_range']['end']
    
    # Setup Open-Meteo client with cache and retry
    cache_session = requests_cache.CachedSession('.cache', expire_after = -1)
    retry_session = retry(cache_session, retries = 5, backoff_factor = 0.2)
    openmeteo = openmeteo_requests.Client(session = retry_session)
    
    url = "https://archive-api.open-meteo.com/v1/archive"
    
    variables = config['renewables_proxy']['weather']['variables']
    # Map config vars to API params
    # solar: shortwave_radiation
    # wind: wind_speed_10m
    
    api_vars = []
    for key, val_list in variables.items():
        api_vars.extend(val_list)
        
    logging.info(f"Fetching weather for {len(zone_list)} zones from {start_date} to {end_date}")
    logging.info(f"Variables: {api_vars}")
    
    os.makedirs(output_dir, exist_ok=True)
    
    for zone in zone_list:
        if zone not in centroids:
            logging.warning(f"No centroid found for zone {zone}")
            continue
            
        lat = centroids[zone]['lat']
        lon = centroids[zone]['lon']
        
        logging.info(f"Fetching for zone {zone} ({lat}, {lon})")
        
        out_file = os.path.join(output_dir, f"weather_{zone}.parquet")
        if os.path.exists(out_file):
             # Check if it has new columns? 
             # For now, assumes user handles deletion of stale files.
             logging.info(f"Skipping existing {out_file}")
             continue
        
        params = {
            "latitude": lat,
            "longitude": lon,
            "start_date": start_date,
            "end_date": end_date,
            "hourly": api_vars,
            "timezone": "UTC"
        }
        
        try:
            responses = openmeteo.weather_api(url, params=params)
            response = responses[0]
            
            # Process hourly data
            hourly = response.Hourly()
            hourly_data = {"timestamp": pd.date_range(
                start = pd.to_datetime(hourly.Time(), unit = "s", utc = True),
                end = pd.to_datetime(hourly.TimeEnd(), unit = "s", utc = True),
                freq = pd.Timedelta(seconds = hourly.Interval()),
                inclusive = "left"
            )}
            
            for i, var_name in enumerate(api_vars):
                hourly_data[var_name] = hourly.Variables(i).ValuesAsNumpy()
                
            df = pd.DataFrame(data = hourly_data)
            df['zone'] = zone
            
            # Save
            out_file = os.path.join(output_dir, f"weather_{zone}.parquet")
            df.to_parquet(out_file, index=False)
            logging.info(f"Saved {out_file}")
            
            # Be nice to API limits if not using cache
            time.sleep(1)
            
        except Exception as e:
            logging.error(f"Error for zone {zone}: {e}")

if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--config", default="config.yaml")
    parser.add_argument("--output_dir", default="outputs/features/weather")
    args = parser.parse_args()
    
    fetch_weather(args.config, args.output_dir)
