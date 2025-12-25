"""Feature Engineering for AQI Forecasting."""
import argparse
import logging
from pathlib import Path
from typing import List

import pandas as pd
import numpy as np

# Configure logging
logging.basicConfig(level=logging.INFO, format="%(asctime)s - %(levelname)s - %(message)s")
LOGGER = logging.getLogger("features")


def load_curated_data(curated_dir: Path, city: str) -> pd.DataFrame:
    """Load and concatenate all daily curated parquet files for a city."""
    city_slug = city.lower().replace(" ", "-")
    city_path = curated_dir / f"city={city_slug}"
    
    if not city_path.exists():
        raise FileNotFoundError(f"No curated data found at {city_path}")
    
    # Glob all aqi.parquet files recursively
    files = list(city_path.rglob("aqi.parquet"))
    LOGGER.info("Found %d curated files for %s", len(files), city)
    
    if not files:
        raise ValueError(f"No parquet files found in {city_path}")

    dfs = [pd.read_parquet(f) for f in files]
    df = pd.concat(dfs, ignore_index=True)
    
    # Convert date to datetime and sort
    df["date"] = pd.to_datetime(df["date"])
    df = df.sort_values("date").reset_index(drop=True)
    
    # Check for duplicates
    if df["date"].duplicated().any():
        LOGGER.warning("Duplicate dates found: %s", df[df["date"].duplicated()]["date"].tolist())
        # Drop duplicates keeping the latest validation timestamp if possible? 
        # For MVP just keep last (assuming re-runs overwrite)
        df = df.drop_duplicates(subset=["date"], keep="last")
        
    return df


def build_lag_features(df: pd.DataFrame, target_col: str, lags: List[int]) -> pd.DataFrame:
    """Create lag features for the target column."""
    for lag in lags:
        df[f"{target_col}_lag_{lag}"] = df[target_col].shift(lag)
    return df


def build_rolling_features(df: pd.DataFrame, target_col: str, window: int) -> pd.DataFrame:
    """Create rolling mean and std features."""
    # Rolling stats on the *shifted* target (to avoid leakage, we use past data)
    # We want rolling stats of the past N days.
    # df[t].rolling(7) includes t. We usually want features for predicting t using t-1...
    # So we apply rolling on the lag_1 column or just shift the result.
    
    # Approach: Compute rolling on the series, then shift by 1.
    roll = df[target_col].rolling(window=window, min_periods=1)
    df[f"{target_col}_roll_mean_{window}d"] = roll.mean().shift(1)
    df[f"{target_col}_roll_std_{window}d"] = roll.std().shift(1)
    return df


def build_weather_features(df: pd.DataFrame) -> pd.DataFrame:
    """Process weather columns if they exist."""
    # We want to use *yesterday's* weather to predict *today's* AQI (or forecast tomorrow's).
    # If we are predicting AQI(t), we know Weather(t) only if we have a weather forecast.
    # For baseline, let's assume we uses persisted weather or known weather from t-1.
    # Let's use lag-1 weather as a naive predictor.
    
    weather_cols = ["temperature_mean", "relativehumidity_mean", "pressure_mean"]
    for col in weather_cols:
        if col in df.columns:
            df[f"{col}_lag_1"] = df[col].shift(1)
            # Fill missings? For now keep as NaN or maybe ffill
            df[f"{col}_lag_1"] = df[f"{col}_lag_1"].ffill().fillna(-1)
    
    return df


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--city", default="Hanoi")
    parser.add_argument("--input-dir", type=Path, default=Path("ingestion-validation/data/curated"))
    parser.add_argument("--output-dir", type=Path, default=Path("feature_engineering/data"))
    args = parser.parse_args()

    LOGGER.info("Building features for %s", args.city)
    
    # 1. Load Data
    df = load_curated_data(args.input_dir, args.city)
    
    # 2. Target Variable
    # We want to predict max_aqi.
    
    # 3. Create Features
    lags = [1, 2] # Reduced for MVP data availability
    df = build_lag_features(df, "max_aqi", lags)
    df = build_rolling_features(df, "max_aqi", 3)
    df = build_weather_features(df)
    
    # 4. Temporal Features
    df["day_of_week"] = df["date"].dt.dayofweek
    df["month"] = df["date"].dt.month
    
    # 5. Save
    args.output_dir.mkdir(parents=True, exist_ok=True)
    output_path = args.output_dir / "features.parquet"
    df.to_parquet(output_path)
    LOGGER.info("Saved features to %s. Shape: %s", output_path, df.shape)
    LOGGER.info("Head:\n%s", df.head())


if __name__ == "__main__":
    main()
