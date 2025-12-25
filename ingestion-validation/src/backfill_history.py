"""Backfill historical data for AQI forecasting."""
import argparse
import logging
import time
import os
from datetime import datetime, timedelta
from pathlib import Path

# Import reuse logic from main ingestion script
from ingest_openaq import run_ingestion

LOGGER = logging.getLogger("backfill")

import concurrent.futures

def process_date(city: str, target_date: str) -> bool:
    """Helper to process a single date, returns True if success."""
    LOGGER.info(f"Backfilling date: {target_date}")
    
    try:
        args = argparse.Namespace(
            city=city,
            date=target_date,
            hours=24,
            raw_dir=Path("ingestion-validation/data/raw"),
            file_format="parquet",
            s3_bucket_raw=os.environ.get("S3_BUCKET_RAW"), 
            s3_prefix="aqi-raw",
            aws_profile=None,
            pollutants="pm25,pm10,temperature,relativehumidity,pressure"
        )
        run_ingestion(args)
        return True
    except Exception as e:
        LOGGER.error(f"Failed to ingest {target_date}: {e}")
        return False

def backfill(city: str, days: int, start_date: str = None, max_workers: int = 4) -> None:
    logging.basicConfig(level=logging.INFO, format="%(asctime)s - %(levelname)s - %(message)s")
    
    if start_date:
        current_date = datetime.strptime(start_date, "%Y-%m-%d")
    else:
        current_date = datetime.now()
    
    LOGGER.info(f"Starting backfill for {city} covering {days} days ending {current_date.strftime('%Y-%m-%d')} with {max_workers} workers")
    
    date_list = []
    for i in range(days):
        target_date = (current_date - timedelta(days=i)).strftime("%Y-%m-%d")
        date_list.append(target_date)

    success_count = 0
    fail_count = 0

    with concurrent.futures.ThreadPoolExecutor(max_workers=max_workers) as executor:
        # Submit all tasks
        future_to_date = {executor.submit(process_date, city, d): d for d in date_list}
        
        for future in concurrent.futures.as_completed(future_to_date):
            date = future_to_date[future]
            try:
                is_success = future.result()
                if is_success:
                    success_count += 1
                else:
                    fail_count += 1
            except Exception as exc:
                LOGGER.error(f"{date} generated an exception: {exc}")
                fail_count += 1
            
    LOGGER.info(f"Backfill complete. Success: {success_count}, Failed: {fail_count}")

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Backfill history")
    parser.add_argument("--city", default="Hanoi")
    parser.add_argument("--days", type=int, default=730, help="Number of days to go back")
    parser.add_argument("--start-date", help="YYYY-MM-DD end date (inclusive), defaults to now")
    parser.add_argument("--workers", type=int, default=4, help="Number of parallel workers")
    
    args = parser.parse_args()
    backfill(args.city, args.days, args.start_date, args.workers)
