#!/bin/bash


# Configuration
AWS_REGION="us-east-1"
ECR_REPO_NAME="nyiso-dashboard"
IMAGE_TAG="latest"
AWS_PROFILE=${AWS_PROFILE:-"default"}

echo "--- Deploying to AWS ECR ---"
echo "Profile: $AWS_PROFILE"

# 1. Get AWS Account ID
AWS_ACCOUNT_ID=$(aws sts get-caller-identity --profile $AWS_PROFILE --query Account --output text)

if [ $? -ne 0 ]; then
    echo "Error: Failed to get AWS Account ID. Is AWS CLI configured?"
    exit 1
fi

ECR_URL="${AWS_ACCOUNT_ID}.dkr.ecr.${AWS_REGION}.amazonaws.com"

echo "--- Deploying to AWS ECR ---"
echo "Region: $AWS_REGION"
echo "Account: $AWS_ACCOUNT_ID"
echo "Repo: $ECR_REPO_NAME"
echo "Profile: $AWS_PROFILE"

# 2. Authenticate Docker to ECR
echo "Authenticating with ECR..."
aws ecr get-login-password --region $AWS_REGION --profile $AWS_PROFILE | docker login --username AWS --password-stdin $ECR_URL

# 3. Create repository if it doesn't exist
echo "Ensuring ECR repository exists..."
aws ecr describe-repositories --repository-names $ECR_REPO_NAME --region $AWS_REGION --profile $AWS_PROFILE || aws ecr create-repository --repository-name $ECR_REPO_NAME --region $AWS_REGION --profile $AWS_PROFILE

# 4. Build the image
echo "Building Docker image (forcing linux/amd64 for AWS)..."
docker build --platform linux/amd64 -t $ECR_REPO_NAME .

# 5. Tag and Push
echo "Tagging and Pushing image..."
docker tag "${ECR_REPO_NAME}:${IMAGE_TAG}" "${ECR_URL}/${ECR_REPO_NAME}:${IMAGE_TAG}"
docker push "${ECR_URL}/${ECR_REPO_NAME}:${IMAGE_TAG}"

echo "--- Push Complete ---"
echo "Next Steps:"
echo "1. Go to AWS App Runner console."
echo "2. Create a 'Service' and select 'Container registry' -> 'Amazon ECR'."
echo "3. Select the repository '${ECR_REPO_NAME}' and the '${IMAGE_TAG}' tag."
echo "4. Under 'Configuration', add the following Environment Variables:"
echo "   - AUTO_PIPELINE: true"
echo "   - AWS_S3_ENABLED: true (ensure you've enabled it in config.yaml or as an env var)"
echo "   - START_DATE: 2021-01-01"
echo "   - END_DATE: 2025-12-22"
echo "5. Under 'Service settings', ensure Port is set to 8080 (this is the default)."
echo "6. Deploy!"
