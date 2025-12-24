import os
import boto3
import logging
import yaml
from botocore.exceptions import NoCredentialsError

logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')

def load_config():
    with open('config.yaml', 'r') as f:
        config = yaml.safe_load(f)
    
    # Prioritize environment variables for cloud deployment
    if os.environ.get('AWS_S3_ENABLED'):
        config['aws']['s3']['enabled'] = os.environ.get('AWS_S3_ENABLED').lower() == 'true'
    if os.environ.get('AWS_S3_BUCKET'):
        config['aws']['s3']['bucket'] = os.environ.get('AWS_S3_BUCKET')
    if os.environ.get('AWS_REGION'):
        config['aws']['s3']['region'] = os.environ.get('AWS_REGION')
        
    return config

from botocore.config import Config

def get_s3_client(config):
    region = config['aws']['s3']['region']
    # Use a short timeout to prevent hanging in cloud environments with network/IAM issues
    s3_config = Config(
        connect_timeout=10,
        read_timeout=10,
        retries={'max_attempts': 2}
    )
    # Use default session which handles IAM roles in App Runner automatically
    return boto3.client('s3', region_name=region, config=s3_config)

def upload_directory(local_directory, bucket, s3_prefix=""):
    config = load_config()
    if not config['aws']['s3']['enabled']:
        logging.info("S3 is disabled (enabled=false). Skipping upload.")
        return True

    s3 = get_s3_client(config)
    success = True
    
    for root, dirs, files in os.walk(local_directory):
        for filename in files:
            local_path = os.path.join(root, filename)
            relative_path = os.path.relpath(local_path, local_directory)
            s3_path = os.path.join(s3_prefix, relative_path)
            
            try:
                logging.info(f"Uploading {local_path} to s3://{bucket}/{s3_path}")
                s3.upload_file(local_path, bucket, s3_path)
            except Exception as e:
                logging.error(f"Failed to upload {filename}: {e}")
                success = False
    return success

def download_directory(local_directory, bucket, s3_prefix=""):
    config = load_config()
    if not config['aws']['s3']['enabled']:
        logging.info("S3 is disabled in config. Skipping download.")
        return True

    s3 = get_s3_client(config)
    success = False # Stay False unless we actually find content
    
    try:
        paginator = s3.get_paginator('list_objects_v2')
        for result in paginator.paginate(Bucket=bucket, Prefix=s3_prefix):
            if 'Contents' not in result:
                continue
            
            success = True
            for obj in result['Contents']:
                s3_path = obj['Key']
                # Skip if it's a directory placeholder
                if s3_path.endswith('/'):
                    continue
                    
                relative_path = os.path.relpath(s3_path, s3_prefix)
                local_path = os.path.join(local_directory, relative_path)
                
                os.makedirs(os.path.dirname(local_path), exist_ok=True)
                
                logging.info(f"Downloading s3://{bucket}/{s3_path} to {local_path}")
                s3.download_file(bucket, s3_path, local_path)
    except Exception as e:
        logging.error(f"Failed to download from S3: {e}")
        return False
    
    if not success:
        logging.warning(f"No files found in s3://{bucket}/{s3_prefix}")
        
    return success

if __name__ == "__main__":
    import argparse
    parser = argparse.ArgumentParser(description="Sync local directory with S3")
    parser.add_argument("action", choices=["upload", "download"], help="Action to perform")
    parser.add_argument("--local", default="outputs", help="Local directory")
    parser.add_argument("--prefix", default="outputs", help="S3 prefix")
    
    args = parser.parse_args()
    config = load_config()
    bucket = config['aws']['s3']['bucket']
    
    import sys
    if args.action == "upload":
        success = upload_directory(args.local, bucket, args.prefix)
    else:
        success = download_directory(args.local, bucket, args.prefix)
        
    if not success:
        sys.exit(1)
