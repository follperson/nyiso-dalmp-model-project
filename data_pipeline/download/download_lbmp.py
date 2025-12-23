import argparse
import requests
import os
import pandas as pd
from datetime import datetime, timedelta
import time
import logging
import zipfile
import io

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler("data_download.log"),
        logging.StreamHandler()
    ]
)

BASE_URL = "https://mis.nyiso.com/public/csv/damlbmp/"

def download_file(url, output_path):
    try:
        response = requests.get(url, timeout=30)
        if response.status_code == 200:
            with open(output_path, 'wb') as f:
                f.write(response.content)
            logging.info(f"Downloaded {url}")
            return True
        elif response.status_code == 404:
            logging.warning(f"File not found: {url}")
            return False
        else:
            logging.error(f"Failed to download {url}: HTTP {response.status_code}")
            return False
    except Exception as e:
        logging.error(f"Error downloading {url}: {e}")
        return False

def download_lbmp(start_date, end_date, output_dir):
    """
    Download NYISO Day-Ahead LBMP Zonal data.
    Tries monthly archives first, then falls back to daily files.
    """
    os.makedirs(output_dir, exist_ok=True)
    
    # Iterate by month
    current_date = start_date.replace(day=1)
    # Adjust end_date to include the full last month if start/end span months
    # Actually, we just iterate month by month.
    
    while current_date <= end_date:
        year = current_date.year
        month = current_date.month
        
        # Monthly Archive Pattern: {YYYYMM}01damlbmp_zone_csv.zip
        date_str = f"{year}{month:02d}01"
        zip_filename = f"{date_str}damlbmp_zone_csv.zip"
        zip_url = f"{BASE_URL}{zip_filename}"
        
        logging.info(f"Checking for monthly archive: {zip_url}")
        
        # Check if we already have data for this month?
        # For simplicity, we try to download the zip.
        
        response = requests.get(zip_url, stream=True, timeout=30)
        
        if response.status_code == 200:
            logging.info(f"Found monthly archive for {year}-{month:02d}")
            try:
                z = zipfile.ZipFile(io.BytesIO(response.content))
                z.extractall(output_dir)
                logging.info(f"Extracted {len(z.namelist())} files from archive")
            except Exception as e:
                logging.error(f"Failed to extract zip {zip_url}: {e}")
        else:
            logging.info(f"Monthly archive not found (HTTP {response.status_code}). Falling back to daily download for {year}-{month:02d}")
            
            # Iterate days in this month
            iter_date = current_date
            while iter_date.month == month and iter_date <= end_date:
                if iter_date < start_date:
                    iter_date += timedelta(days=1)
                    continue
                    
                daily_str = iter_date.strftime("%Y%m%d")
                filename = f"{daily_str}damlbmp_zone.csv"
                url = f"{BASE_URL}{filename}"
                output_path = os.path.join(output_dir, filename)
                
                if not os.path.exists(output_path):
                    download_file(url, output_path)
                    time.sleep(0.2) # Be nice
                
                iter_date += timedelta(days=1)
        
        # Move to next month
        # Calculate next month start
        if month == 12:
            current_date = datetime(year + 1, 1, 1)
        else:
            current_date = datetime(year, month + 1, 1)

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Download NYISO DA LBMP Zonal Data")
    parser.add_argument("--start", type=str, required=True, help="Start date YYYY-MM-DD")
    parser.add_argument("--end", type=str, required=True, help="End date YYYY-MM-DD")
    parser.add_argument("--output_dir", type=str, default="outputs/raw/nyiso_da_lbmp_zonal", help="Output directory")
    
    args = parser.parse_args()
    
    start = datetime.strptime(args.start, "%Y-%m-%d")
    end = datetime.strptime(args.end, "%Y-%m-%d")
    
    download_lbmp(start, end, args.output_dir)
