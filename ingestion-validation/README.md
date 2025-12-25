# Phase 1 – Data Ingestion & Validation

This package contains the scripts and configs for the MVP single-city ingestion and validation slice. The implementation mirrors the stories in `mvp_implementation_plan.md` (Story A1.1–A2.1) and is structured so it can run locally or in AWS-managed compute (Lambda/ECS).

## Components

1. `src/openaq_client.py` – Lightweight OpenAQ API client with pagination + normalization helpers.
2. `src/ingest_openaq.py` – CLI entrypoint that downloads the last 24h of Hanoi measurements and stores them to the raw bucket (local folder or S3).
3. `src/aqi.py` – EPA AQI breakpoint definitions and helpers to derive AQI values/categories.
4. `src/validate_and_curate.py` – Validates pollutant coverage, computes AQI, and writes the curated dataset.
5. `requirements.txt` – Minimal Python dependencies for running the scripts locally.

The `ingestion-validation/data` folder is used only for local development/testing. When running in AWS, configure the `--s3-bucket-raw` / `--s3-bucket-curated` CLI flags so files are uploaded straight to their respective buckets.

## Quickstart

```bash
cd final/mvp
python -m venv .venv && source .venv/bin/activate
pip install -r ingestion-validation/requirements.txt

# Download last 24 hours of Hanoi AQI data
python ingestion-validation/src/ingest_openaq.py --city "Hanoi" --hours 24 --raw-dir ingestion-validation/data/raw

# Validate and compute AQI for yesterday (default date)
python ingestion-validation/src/validate_and_curate.py \
  --raw-dir ingestion-validation/data/raw \
  --curated-dir ingestion-validation/data/curated \
  --city "Hanoi"
```

Each script accepts `--date YYYY-MM-DD` to backfill historical days. See `verification/phase1-verification.md` for the full manual verification checklist.
