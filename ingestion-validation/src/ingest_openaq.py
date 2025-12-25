"""Nightly ingestion job for OpenAQ measurements."""
from __future__ import annotations

import argparse
import logging
import os
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Optional

from openaq_client import MeasurementWindow, OpenAQClient, records_to_dataframe
from storage import dataframe_to_file, upload_file_to_s3

LOGGER = logging.getLogger("ingest")


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Ingest OpenAQ measurements for a city")
    parser.add_argument("--city", default="Hanoi", help="Target city (OpenAQ naming)")
    parser.add_argument(
        "--date",
        help="UTC date (YYYY-MM-DD) representing the start of the ingestion window; defaults to yesterday",
    )
    parser.add_argument(
        "--hours",
        type=int,
        default=24,
        help="Number of hours to ingest starting from --date",
    )
    parser.add_argument(
        "--raw-dir",
        type=Path,
        default=Path("ingestion-validation/data/raw"),
        help="Local folder for raw files",
    )
    parser.add_argument(
        "--file-format",
        choices=["parquet", "csv"],
        default="parquet",
        help="File format for persisted data",
    )
    parser.add_argument("--s3-bucket-raw", help="Optional bucket to upload raw data")
    parser.add_argument("--s3-prefix", default="aqi-raw", help="Prefix within the S3 bucket")
    parser.add_argument("--aws-profile", help="Optional AWS profile name")
    parser.add_argument(
        "--pollutants",
        default="pm25,pm10,temperature,relativehumidity,pressure", 
        help="Comma-separated list of pollutant parameters to request",
    )
    return parser.parse_args()


def resolve_window(target_date: Optional[str], hours: int) -> MeasurementWindow:
    if target_date:
        start = datetime.strptime(target_date, "%Y-%m-%d").replace(tzinfo=timezone.utc)
    else:
        today = datetime.now(timezone.utc)
        start = (today - timedelta(days=1)).replace(hour=0, minute=0, second=0, microsecond=0)
    end = start + timedelta(hours=hours)
    return MeasurementWindow(date_from=start, date_to=end)


def build_output_path(raw_dir: Path, city: str, start: datetime, file_format: str) -> Path:
    city_slug = city.lower().replace(" ", "-")
    date_folder = start.strftime("dt=%Y-%m-%d")
    filename = f"measurements.{file_format}"
    return raw_dir / f"city={city_slug}" / date_folder / filename


def run_ingestion(args: argparse.Namespace) -> None:
    pollutants = [item.strip() for item in args.pollutants.split(",") if item.strip()]
    window = resolve_window(args.date, args.hours)
    LOGGER.info(
        "Fetching OpenAQ measurements for %s between %s and %s",
        args.city,
        window.date_from,
        window.date_to,
    )

    api_key = os.environ.get("OPENAQ_API_KEY")
    if not api_key:
        raise ValueError("OPENAQ_API_KEY environment variable is required for v3 API.")

    client = OpenAQClient(api_key=api_key)
    records = client.fetch_measurements(args.city, window, pollutants=pollutants)
    df = records_to_dataframe(records)
    LOGGER.info("Fetched %d rows", len(df))

    output_path = build_output_path(args.raw_dir, args.city, window.date_from, args.file_format)
    dataframe_to_file(df, output_path, file_format=args.file_format)
    LOGGER.info("Wrote raw data to %s", output_path)

    if args.s3_bucket_raw:
        city_slug = args.city.lower().replace(" ", "-")
        # Ensure we use YYYY-MM-DD for partition
        date_str = window.date_from.strftime('%Y-%m-%d')
        key = f"{args.s3_prefix}/city={city_slug}/dt={date_str}/measurements.{args.file_format}"
        upload_file_to_s3(output_path, args.s3_bucket_raw, key, profile=args.aws_profile)
        LOGGER.info("Uploaded raw data to s3://%s/%s", args.s3_bucket_raw, key)

    LOGGER.info("Ingestion completed successfully")


def main() -> None:
    logging.basicConfig(level=logging.INFO, format="%(asctime)s - %(levelname)s - %(message)s")
    args = parse_args()
    run_ingestion(args)


if __name__ == "__main__":
    main()
