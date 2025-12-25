# Phase 0 Verification Guide

Use this guided checklist to validate the Phase 0 setup end-to-end.

## Step 1 – Prepare Environment Files
1. Navigate to `final/mvp/phase0/mlflow`.
2. If not already done, copy `.env.example` → `.env`:
   ```bash
   cp .env.example .env
   ```
3. Edit `.env` to confirm the desired ports and credentials (defaults: MLflow `5500`, MinIO `mlflow` / `mlflow123`).
4. Verify `.env` is ignored by git (root `.gitignore` already includes `**/.env`).

## Step 2 – Launch the Stack
1. From `final/mvp/phase0/mlflow`, run:
   ```bash
   docker compose up -d
   ```
2. Check service status:
   ```bash
   docker compose ps
   ```
   Expected result:
   - `mlflow-db` → `Up (healthy)`
   - `mlflow-minio` → `Up`
   - `mlflow-server` → `Up (healthy)`
   - `mlflow-minio-init` → `Exited (0)` (one-time bucket init)
3. If any container is not running, inspect logs (`docker compose logs <service>`), fix the issue, and rerun the command.

## Step 3 – Validate Web Consoles
1. Open the MLflow UI: http://localhost:5500  
   Ensure the UI loads and shows no backend errors.
2. Open the MinIO console: http://localhost:9001  
   - Login using `MINIO_ROOT_USER` / `MINIO_ROOT_PASSWORD` from `.env`.
   - Confirm the bucket defined by `MINIO_BUCKET` exists (default `mlflow-artifacts`).

## Step 4 – Smoke Test MLflow Tracking
1. In a terminal with Python + MLflow available, set the tracking URI:
   ```bash
   export MLFLOW_TRACKING_URI=http://localhost:5500
   ```
2. Run the quick test:
   ```python
   import mlflow
   with mlflow.start_run(run_name="phase0_smoke"):
       mlflow.log_param("test", "phase0")
       mlflow.log_metric("accuracy", 0.99)
   print("Run logged to:", mlflow.get_tracking_uri())
   ```
3. Refresh the MLflow UI and confirm the run named `phase0_smoke` is present with the logged parameter and metric.

## Step 5 – Optional Cleanup
1. When finished testing, you can stop the stack:
   ```bash
   docker compose down
   ```
2. To remove all volumes/artifacts (only if you want a clean slate), run:
   ```bash
   docker compose down -v
   ```

Record any deviations or issues encountered so they can be addressed before starting Phase 1.

## Next Step – Phase 1 Readiness Check
Once the MLflow stack is healthy, continue with `verification/phase1-verification.md` to exercise the data ingestion + validation scripts before wiring them into MWAA.
