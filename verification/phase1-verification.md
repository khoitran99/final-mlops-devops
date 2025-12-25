# Phase 1 Verification Guide – Data Ingestion & Validation

Use this checklist to manually verify the Phase 1 slice (Stories A1.2 + A2.1) after deploying the scripts or when running locally.

## Step 1 – Environment Prep

1. Ensure the Phase 0 MLflow stack is already validated (`verification/phase0-verification.md`).
2. From the repo root, create a Python environment (recommended):
   ```bash
   python -m venv .venv && source .venv/bin/activate
   pip install -r ingestion-validation/requirements.txt
   ```
3. Export AWS credentials if you plan to push to S3; otherwise the scripts will fall back to the local `ingestion-validation/data` folders.
4. **Required**: Export your OpenAQ API Key (v3):
   ```bash
   export OPENAQ_API_KEY="your_api_key_here"
   ```

## Step 2 – Run the Ingestion Job (Local/Smoke)

1. Trigger an ingestion run for yesterday (default) or a historical date:
   ```bash
   python ingestion-validation/src/ingest_openaq.py --city "Hanoi"
   ```
   Optional flags:
   - `--date 2024-05-01` to backfill a specific day.
   - `--s3-bucket-raw <bucket>` and `--s3-prefix aqi-raw` to push directly to S3.
2. Confirm the log output shows the number of rows fetched and the local path where the Parquet/CSV file was stored.
3. Validate files exist locally:
   ```bash
   ls ingestion-validation/data/raw/city=hanoi/dt=<DATE>
   ```

## Step 3 – Integrated Verification (AWS)

1. Ensure your AWS credentials are valid:
   ```bash
   aws sts get-caller-identity
   ```
2. Run ingestion pointing to your real S3 bucket (replace suffix with your actual bucket name):
   ```bash
   python ingestion-validation/src/ingest_openaq.py --city "Hanoi" \
     --s3-bucket-raw aqi-forecasting-mvp-raw-48c923dc
   ```
3. Run validation reading from S3:
   ```bash
   python ingestion-validation/src/validate_and_curate.py --city "Hanoi" \
     --s3-bucket-curated aqi-forecasting-mvp-curated-48c923dc
   ```
4. Verify validation output in the console and check S3:
   ```bash
   aws s3 ls s3://aqi-forecasting-mvp-curated-48c923dc/city=hanoi/
   ```

## Step 4 – Validate & Curate (Local Mode)

1. Execute the validation script for the same date locally:
   ```bash
   python ingestion-validation/src/validate_and_curate.py --city "Hanoi"
   ```
   Flags mirror the ingestion script (`--date`, `--file-format`, `--s3-bucket-curated`, etc.).
2. Observe the console output for:
   - Coverage percentages per pollutant (must be ≥85% to pass for MVP).
   - Whether an AQI value and dominant pollutant were computed.
3. Inspect the curated artifact:
   ```bash
   cat ingestion-validation/data/curated/city=hanoi/dt=<DATE>/aqi.parquet  # or use parquet-tools
   ```
   Ensure the file contains a single-row summary with `max_aqi`, `aqi_category`, and coverage metrics.

## Step 5 – Edge Cases

1. Re-run ingestion for the same day to confirm idempotency (file should be overwritten with the latest timestamp).
2. Run validation on a day with known sparse data; confirm the script logs warnings and the curated file records `aqi_category=Unknown`.
3. Backfill at least one historical day to ensure the CLI flags work end-to-end.

Document any gaps (missing pollutants, API outages) and create follow-up tasks before promoting the Phase 1 pipeline.
