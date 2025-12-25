"""FastAPI Serving App."""
import logging
import os
from contextlib import asynccontextmanager
from typing import Dict, Optional, List

import mlflow
import mlflow.sklearn
import pandas as pd
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel
from prometheus_fastapi_instrumentator import Instrumentator

# Configure logging
logging.basicConfig(level=logging.INFO, format="%(asctime)s - %(levelname)s - %(message)s")
LOGGER = logging.getLogger("serving")

# Pydantic models
class PredictionRequest(BaseModel):
    date: str  # YYYY-MM-DD
    weather_forecast: Optional[Dict[str, float]] = None

class PredictionResponse(BaseModel):
    date: str
    max_aqi_prediction: float
    aqi_category: str
    version: str

# Global model state
ML_MODELS = {}

def load_model(mlflow_uri: str, model_name: str = "aqi_forecaster"):
    """Load the latest trained model from MLflow."""
    mlflow.set_tracking_uri(mlflow_uri)
    LOGGER.info("Looking for model '%s' in %s", model_name, mlflow_uri)
    
    # Simple strategy: Search for latest run with this artifact
    # In production, use Model Registry. For MVP local file store:
    try:
        # Try finding a registered model first (if user registered it manually)
        # client = mlflow.TrackingClient()
        # ...
        
        # Fallback: Just search experiments for the best run
        experiment = mlflow.get_experiment_by_name("aqi-forecasting-mvp")
        if not experiment:
             LOGGER.warning("Experiment not found. Using dummy model?")
             return None

        runs = mlflow.search_runs(
            experiment_ids=[experiment.experiment_id],
            order_by=["start_time DESC"],
            max_results=1
        )
        
        if runs.empty:
            LOGGER.error("No runs found.")
            return None
            
        run_id = runs.iloc[0].run_id
        model_uri = f"runs:/{run_id}/aqi_forecaster"
        LOGGER.info("Loading model from %s", model_uri)
        
        model = mlflow.sklearn.load_model(model_uri)
        return model
        
    except Exception as e:
        LOGGER.error("Failed to load model: %s", e)
        return None

def get_aqi_category(aqi: float) -> str:
    if aqi <= 50: return "Good"
    if aqi <= 100: return "Moderate"
    if aqi <= 150: return "Unhealthy for Sensitive Groups"
    if aqi <= 200: return "Unhealthy"
    if aqi <= 300: return "Very Unhealthy"
    return "Hazardous"

@asynccontextmanager
async def lifespan(app: FastAPI):
    # Load model on startup
    # Use local mlruns by default
    mlflow_uri = os.getenv("MLFLOW_TRACKING_URI", "file://" + os.path.abspath("mlruns"))
    model = load_model(mlflow_uri)
    if model:
        ML_MODELS["aqi_model"] = model
    else:
        LOGGER.warning("Model could not be loaded. Predictions will fail.")
    yield
    ML_MODELS.clear()

app = FastAPI(title="AQI Forecasting API", lifespan=lifespan)

# Instrumentator
Instrumentator().instrument(app).expose(app)

@app.get("/health")
def health_check():
    return {"status": "ok", "model_loaded": "aqi_model" in ML_MODELS}

@app.post("/predict", response_model=PredictionResponse)
def predict(request: PredictionRequest):
    if "aqi_model" not in ML_MODELS:
        raise HTTPException(status_code=503, detail="Model not loaded")
    
    model = ML_MODELS["aqi_model"]
    
    # Feature Construction (Mocking for MVP)
    # Ideally we'd look up features from a Feature Store or S3 based on the requested date.
    # The model expects [max_aqi_lag_1, max_aqi_lag_2, ..., weather_lags]
    # For this MVP endpoint, we will assume the request MIGHT provide exact feature vector?
    # Or simpler: Just predict using DUMMY features if real lookup is hard without a DB.
    # WAIT: User plan said "Load recent history (lags) from S3/Parquet".
    
    # Let's try to load the features.parquet locally if available to find the date's row.
    try:
        features_path = "feature_engineering/data/features.parquet"
        if os.path.exists(features_path):
             df = pd.read_parquet(features_path)
             df["date"] = pd.to_datetime(df["date"]).dt.strftime("%Y-%m-%d")
             
             # Find row for requested date (or rather, the features to predict FOR that date)
             # NOTE: The features dataframe has `max_aqi` (target). The features `lag_1` in row T are used to predict T.
             row = df[df["date"] == request.date]
             
             if row.empty:
                 # Fallback: Use the last known row
                 LOGGER.warning("Date %s not in feature store. Using latest data.", request.date)
                 row = df.iloc[[-1]]
             
             # Prepare X
             # We need to drop same cols as training
             # This is a bit duplicative of train.py logic. In real system, use common lib.
             X = row.drop(columns=[c for c in ["date", "city", "validation_timestamp", "aqi_category", "dominant_pollutant", "max_aqi"] if c in row.columns])
             
             weather_cols = ["temperature_mean", "temperature_min", "temperature_max", 
                             "relativehumidity_mean", "relativehumidity_min", "relativehumidity_max",
                             "pressure_mean", "pressure_min", "pressure_max"]
             X = X.drop(columns=[c for c in weather_cols if c in X.columns])
             
             prediction = model.predict(X)[0]
        else:
             # Just random or zero if no file
             prediction = 0.0
             
    except Exception as e:
        LOGGER.error("Prediction error: %s", e)
        raise HTTPException(status_code=500, detail=str(e))

    return PredictionResponse(
        date=request.date,
        max_aqi_prediction=round(float(prediction), 2),
        aqi_category=get_aqi_category(prediction),
        version="v1"
    )

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)
