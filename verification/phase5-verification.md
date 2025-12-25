# Phase 5 Verification Guide – Orchestration (Airflow)

## Step 1 – Launch Airflow Stack

1.  Navigate to the orchestration directory:
    ```bash
    cd orchestration
    ```
2.  **Important:** Create the database file (for persistence):
    ```bash
    touch airflow.db
    ```
3.  Start the services:
    ```bash
    docker-compose up --build -d
    ```

## Step 2 – Initialize Airflow (First Time Only)

Since we are using a minimal SQLite setup, we need to create the admin user manually.

1.  Run the user creation command:

    ```bash
    docker-compose run --rm airflow-webserver airflow db init
    docker-compose run --rm airflow-webserver airflow users create \
        --username admin \
        --firstname Admin \
        --lastname User \
        --role Admin \
        --email admin@example.com \
        --password admin
    ```

2.  Restart the webserver to ensure it picks up changes (optional but safer):
    ```bash
    docker-compose restart airflow-webserver
    ```

## Step 3 – Trigger the Pipeline

1.  Open Airflow UI: [http://localhost:8080](http://localhost:8080).
2.  Login with `admin` / `admin`.
3.  Locate `aqi_training_pipeline`.
4.  Toggle the switch to **ON**.
5.  Click the **Trigger DAG** (Play button) > **Trigger DAG**.

## Step 4 – Monitor Progress

1.  Click on the DAG name `aqi_training_pipeline`.
2.  Go to **Graph** view.
3.  Watch tasks turn from **No Status** (white) → **Running** (light green) → **Success** (dark green).
    - `ingest_data`
    - `build_features`
    - `train_model`

## Step 5 – Verify Output

Once `train_model` is green:

1.  Check MLflow UI (`http://localhost:5000`) for a new run.
2.  Check for new data in `feature_engineering/data/features.parquet`.

## Troubleshooting

- **"Task failed"**: Click the failed task (red) > **Log**.
- **"ModuleNotFoundError"**: Ensure the `Dockerfile` installed all requirements and `PYTHONPATH` is set correctly in the DAG (handled by `PROJECT_ROOT` logic).
