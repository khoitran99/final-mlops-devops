FROM python:3.9-slim

WORKDIR /app

# Install system dependencies
RUN apt-get update && apt-get install -y \
    build-essential \
    && rm -rf /var/lib/apt/lists/*

# Copy requirements first to leverage cache
COPY serving/requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Copy source code
COPY serving/src ./src

# Copy feature store (for MVP, since we use local file)
# In production, this would be an S3 mount or database connection
COPY feature_engineering/data/features.parquet ./feature_engineering/data/features.parquet

# Expose port
EXPOSE 8000

# Command to run the app
CMD ["uvicorn", "src.app:app", "--host", "0.0.0.0", "--port", "8000"]
