# Phase 3 Verification Guide – Serving API

## Step 1 – Environment

Action:

```bash
source ingestion-validation/.venv/bin/activate
export MLFLOW_TRACKING_URI="file://$(pwd)/mlruns"
```

## Step 2 – Local Verification

1. Start the API server:
   ```bash
   uvicorn serving.src.app:app --host 0.0.0.0 --port 8000
   ```
2. In another terminal, check health:
   ```bash
   curl http://localhost:8000/health
   # Expected: {"status":"ok", "model_loaded": true}
   ```
3. Request a prediction (ensure the date exists in `feature_engineering/data/features.parquet` or it will use latest):
   ```bash
   curl -X POST http://localhost:8000/predict \
     -H "Content-Type: application/json" \
     -d '{"date": "2025-12-18"}'
   ```
   **Expected Output**: JSON with `max_aqi_prediction` and `aqi_category`.

## Step 3 – Docker Verification (Optional for Local Dev)

1. Build image:
   ```bash
   docker build -f serving/Dockerfile -t aqi-serving .
   ```
2. Run container:
   ```bash
   docker run -p 8000:8000 -e MLFLOW_TRACKING_URI=file:///app/mlruns -v $(pwd)/mlruns:/app/mlruns aqi-serving
   ```
   _Note: We mount mlruns so the container can see the model._

## Troubleshooting

- **"Model not loaded"**: Ensure `mlruns` exists and contains a successful run from Phase 2.
- **"Date not in feature store"**: The API logs a warning and falls back to the last available data row.
