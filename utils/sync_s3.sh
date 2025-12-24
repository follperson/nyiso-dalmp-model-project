#!/bin/bash

# Configuration
AWS_PROFILE=${AWS_PROFILE:-"default"}
AWS_S3_BUCKET=${AWS_S3_BUCKET:-"nyiso-renewable-impact-outputs"}

echo "--- Syncing local 'outputs' to S3 bucket: $AWS_S3_BUCKET ---"
echo "Using AWS Profile: $AWS_PROFILE"

# Check if outputs directory exists
if [ ! -d "outputs" ]; then
    echo "Error: 'outputs' directory not found. Have you run the pipeline locally?"
    exit 1
fi

# Use AWS CLI for efficient sync (handles diffs better than boto3 for large directories)
aws s3 sync outputs/ s3://$AWS_S3_BUCKET/outputs/ --profile $AWS_PROFILE

if [ $? -eq 0 ]; then
    echo "--- Sync Complete! ---"
    echo "Your data is now ready for the App Runner deployment."
else
    echo "Error: S3 sync failed. Check your AWS permissions and bucket name."
    exit 1
fi
