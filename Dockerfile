# Use official Python 3.11 slim image
FROM python:3.11-slim

# Set environment variables
ENV PYTHONDONTWRITEBYTECODE=1
ENV PYTHONUNBUFFERED=1

# Install system dependencies (e.g., for certain python libs)
RUN apt-get update && apt-get install -y \
    build-essential \
    curl \
    git \
    && rm -rf /var/lib/apt/lists/*

# Set working directory
WORKDIR /app

# Copy requirements and install
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Copy the rest of the application
# COPY . .
COPY app ./app
COPY data_pipeline ./data_pipeline
COPY features ./features
COPY models ./models
COPY evaluation ./evaluation
COPY analysis ./analysis
COPY entrypoint.sh ./entrypoint.sh
COPY run_pipeline.sh ./run_pipeline.sh
COPY config.yaml ./config.yaml

# Ensure scripts are executable
RUN chmod +x run_pipeline.sh entrypoint.sh

# Expose Streamlit port
EXPOSE 8501

# Start the application via entrypoint
ENTRYPOINT ["./entrypoint.sh"]
