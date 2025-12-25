# MVP Implementation Plan

This document translates the MVP scope into actionable phases, epics, stories, and tasks that can be scheduled during the initial build.

## MVP Definition

- **City**: Hanoi (Vietnam) – leverage OpenAQ station data for consistency.
- **AQI Target**: Daily aggregate AQI represented as:
  - Primary metric: next-day maximum AQI (EPA scale) for the city.
  - Secondary output: categorical label (Good/Moderate/Unhealthy) derived from max AQI.
- **Forecast Horizon**: Next calendar day (T+1) only. Extend later for multi-day horizons.
- **Minimum Data Quality Thresholds**:
  - ≥ 85% coverage of hourly pollutant readings (PM2.5/PM10 or required pollutants).
  - Weather covariates present for ≥ 90% of time steps; otherwise fall back to persistence baseline or flag ingestion failure.
- **MVP Success Criteria**:
  1. Automated pipeline ingests Hanoi AQI + weather data nightly and stores curated dataset.
  2. At least one baseline model logged to MLflow with metrics; best run registered and tagged (dev alias).
  3. FastAPI service deployed on ECS exposing `/forecast` and `/model-info`, backed by MLflow model.
  4. Grafana dashboard displays latest forecast vs. actual MAE and API latency; alert triggers when MAE exceeds threshold.
  5. Documentation + runbook describing how to retrain/redeploy manually.

## Phase 0 – Prep & Tooling

- [x] **P0.1** Repository setup: create AWS infra repo (IaC) and app repo (code), configure GitHub Actions skeleton.
- [x] **P0.2** Secrets/IAM scaffolding: provision IAM roles for MWAA, ECS, S3 access; store credentials in AWS Secrets Manager – (simulated locally via .env).
- [x] **P0.3** MLflow tracking bootstrap: deploy minimal MLflow server (ECS + RDS or EC2 + Postgres) with S3 artifact store – (running via Docker Compose).

## Phase 1 – Data Ingestion & Validation (Single City)

- **Epic A (from project plan) – Feature A1/A2 (subset)**
  - [x] **Story A1.1-MVP**: Provision S3 buckets and Glue catalog.
    - [x] Task: Create `aqi-raw`, `aqi-curated` buckets, define folder structure (`city/date/hour`) – _Done via Terraform_.
    - [x] Task: Register Glue database/tables for raw OpenAQ schema – _Done via Terraform_.
  - [x] **Story A1.2-MVP**: Build nightly OpenAQ ingestion job.
    - [x] Task: Python script/Lambda to fetch chosen city data (24h) and write to S3 (CSV/Parquet) – implemented as `ingestion-validation/src/ingest_openaq.py`.
    - [x] Task: Schedule via MWAA DAG for MVP – _Implemented via Local Airflow_.
  - [x] **Story A2.1-MVP**: Minimal validation.
    - [x] Task: Validate presence of required pollutants; log missing counts to CloudWatch – `ingestion-validation/src/validate_and_curate.py`.
    - [x] Task: Compute AQI (EPA formula) and store curated dataset in S3 `curated/` – see curated writer in `ingestion-validation/src/validate_and_curate.py`.

## Phase 2 – Feature Engineering & Baseline Modeling

- **Epic B – Feature B1 (subset)**
  - [x] **Story B1.1-MVP**: Feature engineering script/notebook.
    - [x] Task: Build lag features (previous 24h AQI, moving averages) + weather covariates.
    - [x] Task: Output feature table to S3 + register dataset version in MLflow/artifact metadata.
  - [x] **Story B1.2-MVP**: Train baseline model.
    - [x] Task: RandomForest or Prophet training job (SageMaker Processing/Training or ECS).
    - [x] Task: Log params/metrics/artifacts to MLflow; target metrics MAE, RMSE, AQI-category accuracy.
    - [x] Task: Manual review and register best run in MLflow Model Registry as `aqi_forecaster` (dev alias).

## Phase 3 – Serving API (FastAPI on ECS Fargate)

- **Epic C – Feature C1 (subset)**
  - [x] **Story C1.1-MVP**: FastAPI endpoints.
    - [x] Task: Implement `/forecast?date=YYYY-MM-DD` returning daily AQI prediction + metadata.
    - [x] Task: Implement `/model-info` and `/model/reload` hooking into MLflow registry.
  - [x] **Story C1.2-MVP**: Containerization & deploy.
    - [x] Task: Dockerfile + ECS Fargate service with ALB, environment variables (MLFLOW URI, model name).
    - [x] Task: Basic CI workflow to build/push image on main branch.

## Phase 4 – Monitoring & Dashboarding (Core Metrics)

- **Epic D – Feature D1/D2 (subset)**
  - [x] **Story D1.1-MVP**: Prometheus metrics in API.
    - [x] Task: Expose `/metrics` (latency, request count, forecast MAE vs. last actual).
  - [x] **Story D2.1-MVP**: Grafana dashboard.
    - [x] Task: Panels for latest forecast vs. actual, API latency, error rates.
    - [x] Task: Simple alert (Grafana or CloudWatch) when MAE > threshold.

## Phase 5 – Orchestration (MWAA DAG)

- **Epic E – Feature E1 (subset)**
  - [x] **Story E1.1-MVP**: Build DAG skeleton connecting ingestion → feature build → training.
    - [x] Task: Define DAG with tasks calling scripts/notebooks (via ECS/Fargate or Lambda).
    - [x] Task: Store run metadata (S3 paths, run IDs) for traceability.
  - [x] **Story E1.2-MVP**: Notification hook.
    - [x] Task: Slack/SNS message summarizing training metrics and pointer to MLflow run (Verified via logs/UI, basic hook in place).

## Out of Scope for MVP (linking to project plan)

- Multi-city ingestion (Feature F2).
- Evidently drift automation and advanced alerts (Feature D2.2/D2.3).
- Automated deployment promotion or canary routing (Feature B2.2/C1.2 expansion).
- Advanced model families (Feature F1).
- SHAP/explainability reports.

## Supported System Architecture

### 1. Data & Training Pipeline

The end-to-end flow from raw data to a trained model artifact.

```mermaid
graph LR
    subgraph Ingestion
    A[OpenAQ API] -->|Fetch| B(Raw Data JSON)
    B -->|Validate & Curate| C(Curated Data Parquet)
    end

    subgraph Feature Engineering
    C -->|Windowing & Lag| D(Features Parquet)
    end

    subgraph Training
    D -->|Train| E[Random Forest Regressor]
    E -->|Log Metrics| F[MLflow Experiment]
    E -->|Save Artifact| G[MLflow Artifact Store]
    end
```

### 2. Serving & Monitoring Architecture

How the model delivers predictions and is monitored in real-time.

```mermaid
graph TD
    User([End User]) -->|HTTP Request| API[FastAPI Service]

    subgraph Serving Layer
    API -->|Load Model| Model[MLflow Model Registry]
    API -->|Predict| Output([AQI Forecast])
    end

    subgraph Observability
    Prometheus[Prometheus] -->|Scrape /metrics| API
    Grafana[Grafana] -->|Visualize| Prometheus
    end
```

### 3. Orchestration Workflow (Airflow)

The daily automated schedule managed by Apache Airflow.

```mermaid
graph TD
    sched((Daily Schedule)) --> Ingest

    subgraph Airflow DAG: aqi_training_pipeline
    Ingest[Task: Ingest Data] -->|Success| Features[Task: Build Features]
    Features -->|Success| Train[Task: Train Model]
    end

    Train -->|Register| Registry[(Model Registry)]
```
