"""Validation + AQI computation for the MVP curated dataset."""
from __future__ import annotations

import argparse
import logging
from datetime import datetime, timezone
from pathlib import Path
from typing import Dict, List

import pandas as pd

from aqi import categorize_aqi, compute_individual_aqi
from ingest_openaq import build_output_path, resolve_window
from storage import dataframe_to_file, upload_file_to_s3

LOGGER = logging.getLogger("validation")


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Validate raw OpenAQ data and publish curated AQI dataset")
    parser.add_argument("--city", default="Hanoi", help="City that was ingested")
    parser.add_argument("--date", help="UTC date (YYYY-MM-DD). Defaults to yesterday.")
    parser.add_argument("--hours", type=int, default=24, help="Hours evaluated (align with ingestion)")
    parser.add_argument("--raw-dir", type=Path, default=Path("ingestion-validation/data/raw"))
    parser.add_argument("--curated-dir", type=Path, default=Path("ingestion-validation/data/curated"))
    parser.add_argument("--file-format", choices=["parquet", "csv"], default="parquet")
    parser.add_argument(
        "--required-pollutants",
        default="pm25,pm10",
        help="Comma separated pollutant list that must meet the coverage threshold",
    )
    parser.add_argument("--coverage-threshold", type=float, default=0.85, help="Required hourly coverage (0-1)")
    parser.add_argument("--s3-bucket-curated", help="Optional bucket to upload curated dataset")
    parser.add_argument("--s3-prefix", default="aqi-curated")
    parser.add_argument("--aws-profile")
    return parser.parse_args()


def read_raw_data(path: Path, file_format: str) -> pd.DataFrame:
    if not path.exists():
        raise FileNotFoundError(f"Raw data missing: {path}")
    if file_format == "parquet":
        df = pd.read_parquet(path)
    else:
        df = pd.read_csv(path)
    df["datetime_utc"] = pd.to_datetime(df["datetime_utc"], utc=True)
    return df


def evaluate_coverage(
    df: pd.DataFrame, pollutants: List[str], hours_expected: int, threshold: float
) -> Dict[str, Dict[str, float]]:
    coverage: Dict[str, Dict[str, float]] = {}
    df = df.assign(datetime_hour=df["datetime_utc"].dt.floor("H"))
    for pollutant in pollutants:
        subset = df[df["parameter"] == pollutant]
        observed_hours = subset["datetime_hour"].nunique()
        ratio = observed_hours / hours_expected if hours_expected else 0.0
        coverage[pollutant] = {
            "observed_hours": observed_hours,
            "ratio": ratio,
            "meets_threshold": ratio >= threshold,
        }
    return coverage


def compute_hourly_aqi(df: pd.DataFrame, pollutants: List[str]) -> pd.DataFrame:
    if df.empty:
        return pd.DataFrame(columns=["aqi_value", "dominant_pollutant"])
    df = df.assign(datetime_hour=df["datetime_utc"].dt.floor("H"))
    hourly = (
        df.groupby(["datetime_hour", "parameter"])["value"].mean().reset_index().pivot(
            index="datetime_hour", columns="parameter", values="value"
        )
    )
    hourly.index.name = "datetime_hour"

    for pollutant in pollutants:
        if pollutant not in hourly:
            hourly[pollutant] = None

    def dominant_and_value(row: pd.Series):
        best_pollutant = None
        best_value = None
        for pollutant in pollutants:
            measurement = row.get(pollutant)
            aqi_value = compute_individual_aqi(pollutant, measurement)
            if aqi_value is None:
                continue
            if best_value is None or aqi_value > best_value:
                best_value = aqi_value
                best_pollutant = pollutant
        return best_value, best_pollutant

    summary = hourly.apply(lambda row: dominant_and_value(row), axis=1, result_type="expand")
    summary.columns = ["aqi_value", "dominant_pollutant"]
    summary.index.name = "datetime_hour"
    return summary


    return summary


def compute_daily_weather(df: pd.DataFrame, metrics: List[str]) -> pd.Dict[str, float]:
    """Compute daily mean for weather parameters."""
    if df.empty:
        return {m: None for m in metrics}
    
    daily_stats = {}
    for metric in metrics:
        subset = df[df["parameter"] == metric]
        if not subset.empty:
            daily_stats[f"{metric}_mean"] = subset["value"].mean()
            daily_stats[f"{metric}_min"] = subset["value"].min()
            daily_stats[f"{metric}_max"] = subset["value"].max()
        else:
             daily_stats[f"{metric}_mean"] = None
             daily_stats[f"{metric}_min"] = None
             daily_stats[f"{metric}_max"] = None
    return daily_stats


def curated_output_path(curated_dir: Path, city: str, start: datetime, file_format: str) -> Path:
    city_slug = city.lower().replace(" ", "-")
    date_folder = start.strftime("dt=%Y-%m-%d")
    return curated_dir / f"city={city_slug}" / date_folder / f"aqi.{file_format}"


def main() -> None:
    logging.basicConfig(level=logging.INFO, format="%(asctime)s - %(levelname)s - %(message)s")
    args = parse_args()

    pollutants = [item.strip() for item in args.required_pollutants.split(",") if item.strip()]
    window = resolve_window(args.date, args.hours)

    raw_path = build_output_path(args.raw_dir, args.city, window.date_from, args.file_format)
    df = read_raw_data(raw_path, args.file_format)
    LOGGER.info("Loaded %d raw rows", len(df))

    coverage = evaluate_coverage(df, pollutants, args.hours, args.coverage_threshold)
    for pollutant, stats in coverage.items():
        LOGGER.info(
            "%s coverage: %d/%d hours (%.0f%%) – %s",
            pollutant,
            stats["observed_hours"],
            args.hours,
            stats["ratio"] * 100,
            "PASS" if stats["meets_threshold"] else "FAIL",
        )

    hourly_aqi = compute_hourly_aqi(df, pollutants)
    observed_hours = hourly_aqi["aqi_value"].notna().sum()
    max_aqi = hourly_aqi["aqi_value"].max()
    dominant = (
        hourly_aqi.loc[hourly_aqi["aqi_value"].idxmax()]["dominant_pollutant"]
        if not hourly_aqi.empty and pd.notna(max_aqi)
        else None
    )

    # Compute weather stats
    weather_metrics = ["temperature", "relativehumidity", "pressure"]
    weather_stats = compute_daily_weather(df, weather_metrics)

    curated = pd.DataFrame(
        [
            {
                "date": window.date_from.date().isoformat(),
                "city": args.city,
                "hours_expected": args.hours,
                "hours_observed": int(observed_hours),
                "max_aqi": float(max_aqi) if pd.notna(max_aqi) else None,
                "aqi_category": categorize_aqi(float(max_aqi)) if pd.notna(max_aqi) else "Unknown",
                "dominant_pollutant": dominant,
                "records": int(len(df)),
                "validation_timestamp": datetime.now(timezone.utc).isoformat(),
                **{f"{pollutant}_coverage": stats["ratio"] for pollutant, stats in coverage.items()},
                **weather_stats,
            }
        ]
    )

    output_file = curated_output_path(args.curated_dir, args.city, window.date_from, args.file_format)
    dataframe_to_file(curated, output_file, file_format=args.file_format)
    LOGGER.info("Wrote curated data to %s", output_file)

    if args.s3_bucket_curated:
        key = f"{args.s3_prefix}/city={args.city.lower().replace(' ', '-')}/dt={window.date_from.strftime('%Y-%m-%d')}/aqi.{args.file_format}"
        upload_file_to_s3(output_file, args.s3_bucket_curated, key, profile=args.aws_profile)
        LOGGER.info("Uploaded curated data to s3://%s/%s", args.s3_bucket_curated, key)

    LOGGER.info("Validation summary: %s", curated.to_dict(orient="records")[0])


if __name__ == "__main__":
    main()
