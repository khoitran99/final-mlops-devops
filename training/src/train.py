"""Baseline Model Training."""
import argparse
import json
import logging
import os
from pathlib import Path
from typing import Tuple

import pandas as pd
import numpy as np
from sklearn.ensemble import RandomForestRegressor
from sklearn.metrics import mean_absolute_error, mean_squared_error
from sklearn.model_selection import train_test_split
from xgboost import XGBRegressor  # 🚀 Switched to XGBoost
import mlflow
import mlflow.sklearn
# import mlflow.xgboost # Optional native logging

# Configure logging
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
LOGGER = logging.getLogger(__name__)

def load_data(path: Path) -> pd.DataFrame:
    """Load features from parquet."""
    if not path.exists():
        raise FileNotFoundError(f"Input file not found: {path}")
    return pd.read_parquet(path)

def prepare_data(df: pd.DataFrame) -> Tuple[pd.DataFrame, pd.Series, pd.DataFrame, pd.Series]:
    """Split data into train/test sets."""
    # Drop columns that are mostly empty (e.g. pressure if sensor is missing)
    threshold = 0.5 * len(df)
    df = df.dropna(thresh=threshold, axis=1)

    # Drop rows with NaN targets or features
    df = df.dropna()
    
    if len(df) == 0:
        raise ValueError("Data is empty after dropping NaNs! Check your input features (e.g. lag/rolling window too large for data size or empty feature columns).")

    # Simple time-based split (assuming data is sorted by time)
    # Using 'max_aqi' as target and all other numeric columns as features
    # Exclude non-feature columns
    skip_cols = ['city', 'date', 'max_aqi', 'pm25', 'pm10', 'parameter', 'value']
    features = [c for c in df.columns if c not in skip_cols and np.issubdtype(df[c].dtype, np.number)]
    LOGGER.info("Selected features (%d): %s", len(features), features)
    
    if not features:
        raise ValueError(f"No numeric features found in dataframe! Columns were: {df.columns}")

    target = 'max_aqi'
    
    # Ensure float32 for XGBoost stability
    X = df[features].astype(np.float32)
    y = df[target]
    
    # Shuffle=False for time series
    return train_test_split(X, y, test_size=0.2, shuffle=False)

def train(args):
    mlflow.set_tracking_uri(args.mlflow_uri)
    mlflow.set_experiment(args.experiment_name)
    
    LOGGER.info("Loading data from %s", args.input_path)
    df = load_data(args.input_path)
    
    X_train, X_test, y_train, y_test = prepare_data(df)
    LOGGER.info("Train shape: %s, Test shape: %s", X_train.shape, X_test.shape)
    
    # Load optimized params if available
    config_path = Path("training/model_config/best_params.json")
    best_params = {}
    if config_path.exists():
        with open(config_path, "r") as f:
            best_params = json.load(f)
        LOGGER.info("Loaded optimized parameters from %s: %s", config_path, best_params)
    else:
        LOGGER.info("No optimized parameters found at %s. Using defaults/CLI args.", config_path)

    with mlflow.start_run():
        # Default params
        params = {
            "n_estimators": args.n_estimators,
            "max_depth": args.max_depth,
            "learning_rate": 0.1,  # Default
            "subsample": 1.0,      # Default
            "colsample_bytree": 1.0, # Default
            "random_state": 42,
            "n_jobs": -1
        }
        
        # Override with optimized params
        if best_params:
            params.update(best_params)
            
        mlflow.log_params(params)
        
        LOGGER.info("Training XGBoost Model...")
        model = XGBRegressor(**params)
        model.fit(X_train, y_train)
        
        # Evaluate
        preds = model.predict(X_test)
        mae = mean_absolute_error(y_test, preds)
        rmse = np.sqrt(mean_squared_error(y_test, preds))
        
        LOGGER.info("MAE: %.4f", mae)
        LOGGER.info("RMSE: %.4f", rmse)
        
        mlflow.log_metric("mae", mae)
        mlflow.log_metric("rmse", rmse)
        
        # Log model
        mlflow.sklearn.log_model(model, "aqi_forecaster")
        LOGGER.info("XGBoost Model logged to MLflow")

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--input-path", type=Path, default=Path("feature_engineering/data/features.parquet"))
    parser.add_argument("--mlflow-uri", default="http://localhost:5000")
    parser.add_argument("--experiment-name", default="aqi-forecasting-mvp")
    parser.add_argument("--n-estimators", type=int, default=100)
    parser.add_argument("--max-depth", type=int, default=10)
    args = parser.parse_args()
    
    train(args)

if __name__ == "__main__":
    main()
