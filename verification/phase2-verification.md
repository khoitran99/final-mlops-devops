# Phase 2 Verification Guide – Feature Engineering & Baseline Modeling

## Step 1 – Environment Prep

1. Activate the `ingestion-validation` virtual environment (where we installed dependencies):
   ```bash
   source ingestion-validation/.venv/bin/activate
   pip install -r training/requirements.txt
   ```

## Step 2 – Feature Engineering

1. Run the feature builder (requires curated data in `ingestion-validation/data/curated`):
   ```bash
   python feature_engineering/src/build_features.py --city "Hanoi"
   ```
2. Verify output:
   ```bash
   ls feature_engineering/data/features.parquet
   ```

## Step 3 – Model Training (Local)

1. Train the baseline model (logs to local `./mlruns`):

   ```bash
   python training/src/train.py --mlflow-uri "file://$(pwd)/mlruns"
   ```

   _Note: If data is scarce (<10 rows), the script will train/test on the available data just to verify the pipeline._

2. Check the logs for:
   - "Data shape after dropping NaNs" (should be > 0)
   - "MAE" and "RMSE" metrics
   - "Model logged to MLflow"

## Step 4 – Inspect MLflow

1. Launch UI:
   ```bash
   mlflow ui --backend-store-uri ./mlruns
   ```
2. Open `http://127.0.0.1:5000`.
3. Locate experiment `aqi-forecasting-mvp`.
4. Click the latest run to see:
   - **Params**: `n_estimators`, `max_depth`
   - **Metrics**: `mae`, `rmse`
   - **Artifacts**: `aqi_forecaster` (model folder)

## Edge Cases

- **Missing Weather Data**: The feature builder fills missing weather lags with `-1`.
- **Small Dataset**: The trainer splits 50/50 or uses the single row for both train/test to avoid crashing.
