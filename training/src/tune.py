"""Automated Hyperparameter Tuning with Optuna."""
import argparse
import json
import logging
import os
from pathlib import Path
from typing import Tuple

import mlflow
import numpy as np
import optuna
import pandas as pd
from sklearn.metrics import mean_squared_error
from sklearn.model_selection import train_test_split
from xgboost import XGBRegressor

# Configure logging
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
LOGGER = logging.getLogger(__name__)

def load_data(path: Path) -> pd.DataFrame:
    """Load features from parquet."""
    if not path.exists():
        raise FileNotFoundError(f"Input file not found: {path}")
    return pd.read_parquet(path)

def prepare_data(df: pd.DataFrame) -> Tuple[pd.DataFrame, pd.Series, pd.DataFrame, pd.Series]:
    """Split data into train/test sets (Same logic as train.py)."""
    # Drop columns that are mostly empty
    threshold = 0.5 * len(df)
    df = df.dropna(thresh=threshold, axis=1)

    # Drop rows with NaN targets or features
    df = df.dropna()
    
    if len(df) == 0:
        raise ValueError("Data is empty after dropping NaNs!")

    # Exclude non-feature columns
    skip_cols = ['city', 'date', 'max_aqi', 'pm25', 'pm10', 'parameter', 'value']
    features = [c for c in df.columns if c not in skip_cols and np.issubdtype(df[c].dtype, np.number)]
    
    if not features:
        raise ValueError(f"No numeric features found in dataframe! Columns were: {df.columns}")

    target = 'max_aqi'
    
    # Ensure float32 for XGBoost stability
    X = df[features].astype(np.float32)
    y = df[target]
    
    # Shuffle=False for time series
    return train_test_split(X, y, test_size=0.2, shuffle=False)

def objective(trial, X_train, y_train, X_test, y_test):
    """Optuna objective to minimize RMSE."""
    param = {
        'n_estimators': trial.suggest_int('n_estimators', 50, 300),
        'max_depth': trial.suggest_int('max_depth', 3, 6), # Shallower trees = Less overfitting
        'learning_rate': trial.suggest_float('learning_rate', 0.01, 0.1), # Slower learning = More robust
        'subsample': trial.suggest_float('subsample', 0.6, 0.9),
        'colsample_bytree': trial.suggest_float('colsample_bytree', 0.6, 0.9),
        'random_state': 42,
        'n_jobs': -1
    }

    model = XGBRegressor(**param)
    model.fit(X_train, y_train)
    
    preds = model.predict(X_test)
    rmse = np.sqrt(mean_squared_error(y_test, preds))
    
    return rmse

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--input-path", type=Path, default=Path("feature_engineering/data/features.parquet"))
    parser.add_argument("--output-config", type=Path, default=Path("training/model_config/best_params.json"))
    parser.add_argument("--n-trials", type=int, default=20)
    args = parser.parse_args()

    LOGGER.info("Loading data from %s", args.input_path)
    df = load_data(args.input_path)
    X_train, X_test, y_train, y_test = prepare_data(df)
    LOGGER.info("Data loaded. Train shape: %s", X_train.shape)

    LOGGER.info("Starting Optuna optimization with %d trials...", args.n_trials)
    study = optuna.create_study(direction='minimize')
    study.optimize(lambda trial: objective(trial, X_train, y_train, X_test, y_test), n_trials=args.n_trials)

    LOGGER.info("Best trial RMSE: %.4f", study.best_value)
    LOGGER.info("Best params: %s", study.best_params)

    # Create output directory if not exists
    args.output_config.parent.mkdir(parents=True, exist_ok=True)

    with open(args.output_config, 'w') as f:
        json.dump(study.best_params, f, indent=4)
    
    LOGGER.info("Best parameters saved to %s", args.output_config)

if __name__ == "__main__":
    main()
