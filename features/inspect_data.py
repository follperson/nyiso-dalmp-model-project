import pandas as pd
import matplotlib.pyplot as plt
import seaborn as sns
import os
import argparse
import logging

logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(message)s')

def plot_data(input_path, output_dir):
    if not os.path.exists(input_path):
        logging.error(f"Input path not found: {input_path}")
        return
        
    os.makedirs(output_dir, exist_ok=True)
    
    logging.info("Loading data...")
    df = pd.read_parquet(input_path)
    
    # Filter for one zone for timeseries plots
    sample_zone = df['zone'].unique()[0]
    zone_df = df[df['zone'] == sample_zone].copy()
    zone_df = zone_df.sort_values('timestamp')
    
    # Limit to first month for clarity in TS plot
    subset_df = zone_df.iloc[:24*30]
    
    # 1. Timeseries: LBMP & components
    logging.info("Plotting LBMP timeseries...")
    plt.figure(figsize=(12, 6))
    plt.plot(subset_df['timestamp'], subset_df['lbmp'], label='LBMP')
    plt.plot(subset_df['timestamp'], subset_df['marginal_cost_congestion'], label='Congestion')
    plt.plot(subset_df['timestamp'], subset_df['marginal_cost_energy'], label='Energy', alpha=0.5)
    plt.title(f"LBMP Components - Zone {sample_zone} (First 30 Days)")
    plt.legend()
    plt.tight_layout()
    plt.savefig(os.path.join(output_dir, "ts_lbmp.png"))
    plt.close()
    
    # 2. Timeseries: Weather
    logging.info("Plotting Weather timeseries...")
    plt.figure(figsize=(12, 6))
    plt.plot(subset_df['timestamp'], subset_df['solar_cf'], label='Solar CF')
    plt.plot(subset_df['timestamp'], subset_df['wind_cf'], label='Wind CF')
    plt.title(f"Renewable Proxies - Zone {sample_zone} (First 30 Days)")
    plt.legend()
    plt.tight_layout()
    plt.savefig(os.path.join(output_dir, "ts_weather_proxies.png"))
    plt.close()

    # 3. Timeseries: Temp & Humidity
    if 'temperature_2m' in subset_df.columns:
        logging.info("Plotting Temp/Humidity...")
        fig, ax1 = plt.subplots(figsize=(12, 6))
        
        ax1.set_xlabel('Timestamp')
        ax1.set_ylabel('Temp (C)', color='tab:red')
        ax1.plot(subset_df['timestamp'], subset_df['temperature_2m'], color='tab:red', label='Temp')
        ax1.tick_params(axis='y', labelcolor='tab:red')
        
        ax2 = ax1.twinx()
        ax2.set_ylabel('Humidity (%)', color='tab:blue')
        ax2.plot(subset_df['timestamp'], subset_df['relative_humidity_2m'], color='tab:blue', label='Humidity')
        ax2.tick_params(axis='y', labelcolor='tab:blue')
        
        plt.title(f"Weather Raw - Zone {sample_zone}")
        plt.tight_layout()
        plt.savefig(os.path.join(output_dir, "ts_weather_raw.png"))
        plt.close()
    
    # 4. Correlation Matrix
    logging.info("Plotting Correlation Matrix...")
    cols = ['y_congestion', 'solar_cf', 'wind_cf', 'temperature_2m', 'relative_humidity_2m', 'lbmp', 'marginal_cost_energy']
    # Filter only existing cols
    cols = [c for c in cols if c in df.columns]
    
    corr = df[cols].corr()
    plt.figure(figsize=(10, 8))
    sns.heatmap(corr, annot=True, cmap='coolwarm', fmt=".2f")
    plt.title("Feature Correlation Matrix")
    plt.tight_layout()
    plt.savefig(os.path.join(output_dir, "correlation_matrix.png"))
    plt.close()
    
    # 5. Target Distribution
    logging.info("Plotting Target Distribution...")
    plt.figure(figsize=(8, 6))
    sns.histplot(df['y_congestion'], bins=50, kde=True)
    plt.title("Distribution of Congestion Cost ($/MWh)")
    plt.xlabel("Congestion Cost")
    plt.savefig(os.path.join(output_dir, "dist_congestion.png"))
    plt.close()
    
    logging.info(f"Plots saved to {output_dir}")

if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--input_path", default="outputs/features/model_frame.parquet")
    parser.add_argument("--output_dir", default="outputs/figures")
    args = parser.parse_args()
    
    plot_data(args.input_path, args.output_dir)
