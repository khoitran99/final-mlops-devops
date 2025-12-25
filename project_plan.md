# Air Quality Forecasting & Monitoring Platform

## 1. Project Description

Design and implement an AWS-native platform that ingests batch air-quality data for one or more cities, forecasts aggregate AQI scores for the next day (extensible to multi-day horizons), serves predictions via an internal API, and surfaces performance/health metrics through a monitoring dashboard. The system combines data orchestration, model development, experiment tracking, serving, and observability best practices from modern MLOps stacks (Airflow, MLflow, FastAPI, Prometheus/Grafana, Evidently).

## 2. Problem and Motivation

Urban decision-makers need reliable AQI forecasts to plan traffic restrictions, public health advisories, and industrial compliance checks. Current workflows rely on manual downloads of AQI readings or simple heuristics with limited traceability. A cohesive platform provides:

- Faster insight into upcoming pollution episodes (proactive mitigation).
- A governed pipeline that tracks model lineage, accuracy, and drift in one place.
- Internal APIs/dashboards so analysts or downstream applications can consume forecasts without manual data wrangling.
- A basis to experiment with advanced models (e.g., Deep Learning, transformers) as new data becomes available.

## 3. Solution Overview

1. **Data Pipeline**: Nightly batch pulls from open AQI sources (e.g., OpenAQ, local environmental agencies) plus meteorological covariates (NOAA/Weather APIs). ETL jobs on AWS process raw data, validate quality, compute standardized AQI scores, and store curated feature tables.
2. **Modeling & Tracking**: Train AQI forecasting models (baseline tree-based models, ARIMA/Prophet, optional LSTM/TFT) using SageMaker jobs or containerized training on ECS. All experiments, metrics, artifacts, and model registry operations are captured in MLflow.
3. **Serving Layer**: A FastAPI service (ECS Fargate or SageMaker Endpoint) exposes `/forecast`, `/historical-performance`, `/model-info`, and `/model/reload` endpoints. It loads the latest approved model from MLflow’s Model Registry and caches daily forecasts for fast responses.
4. **Monitoring & Dashboarding**: Prometheus/Grafana (or Amazon Managed Prometheus/Grafana) charts API health, forecast accuracy, and drift metrics from Evidently jobs. Batch reports highlight divergence between recent observations and training data, triggering retraining workflows.
5. **Orchestration**: Amazon Managed Workflows for Apache Airflow (MWAA) coordinates ingestion, feature engineering, model training, evaluation, registration, deployment triggers, and notifications (Slack/SNS).

## 4. High-Level Architecture & Modules

- **Data Ingestion Module**
  - Sources: OpenAQ API, local environmental CSV/JSON feeds, meteorological APIs.
  - AWS Components: Lambda/Glue jobs writing to S3 raw zone; Glue Data Catalog for schema tracking.
- **Feature Engineering Module**
  - Tasks: Missing-value handling, time alignment, AQI computation, lag feature creation, weather enrichment.
  - AWS Components: AWS Glue/Spark or SageMaker Processing, outputs to S3 “silver/gold” zones or SageMaker Feature Store.
- **Model Training & Registry Module**
  - Tasks: Train candidate models, evaluate MAE/RMSE and AQI-category agreement, log to MLflow, register best models, manage aliases (dev/staging/prod).
  - AWS Components: SageMaker Training/Processing, MLflow Tracking/Registry (on ECS/EKS or SageMaker Studio).
- **Serving & API Module**
  - FastAPI container (tutorial_04 style) on ECS Fargate or SageMaker Endpoint, integrated with MLflow Model Registry for dynamic loading and A/B routing.
- **Monitoring & Alerting Module**
  - Prometheus metrics exporter, Grafana dashboards, Evidently drift service, CloudWatch alarms for pipeline failures.
- **Orchestration Module**
  - MWAA DAG handles: ingestion → validation → feature build → model training → evaluation → registry → deployment → notifications → scheduled batch forecast publication.

## 5. Technical Diagrams

### 5.1 High-Level Architecture

```mermaid
flowchart LR
    subgraph Data Sources
        A1(OpenAQ)
        A2(Local Sensors)
        A3(Weather APIs)
    end
    subgraph AWS Ingestion
        B1(Lambda/Glue Ingest)
        B2(S3 Raw Zone)
    end
    subgraph Feature Layer
        C1(Glue/SageMaker Processing)
        C2(S3 Curated/Feature Store)
    end
    subgraph Modeling
        D1(SageMaker Training)
        D2(MLflow Tracking/Registry)
    end
    subgraph Serving & Monitoring
        E1(FastAPI on ECS)
        E2(Prometheus Exporter)
        E3(Evidently Drift)
        E4(Grafana Dashboard)
    end
    subgraph Orchestration
        F1(MWAA DAGs)
    end

    A1 --> B1 --> B2
    A2 --> B1
    A3 --> B1
    B2 --> C1 --> C2
    C2 --> D1 --> D2
    D2 --> E1
    E1 --> E2 --> E4
    C2 --> E3 --> E2
    D2 --> F1
    C2 --> F1
    F1 --> D1
    F1 --> E1
```

### 5.2 MWAA DAG Sequence (Simplified)

```mermaid
sequenceDiagram
    participant Scheduler as MWAA Scheduler
    participant Ingest as Ingestion Task
    participant Feature as Feature Task
    participant Train as Train/Eval Task
    participant Registry as Model Registry Task
    participant Deploy as Deployment Task
    participant Notify as Notification Task

    Scheduler->>Ingest: nightly trigger
    Ingest-->>Feature: validated raw data paths
    Feature-->>Train: curated dataset + metadata
    Train-->>Registry: metrics, best model candidate
    Registry-->>Deploy: register & check promotion rules
    Deploy-->>Notify: API reload / batch forecast ready
    Notify-->>Scheduler: status + metrics summary
```

## 6. Implementation Plan (WBS)

### Epic A: Data Foundation

- **Feature A1: Ingestion Infrastructure**
  - Story A1.1: Provision S3 buckets (raw/silver/gold) and Glue Data Catalog.
    - Task: Define bucket policies/IAM roles.
    - Task: Create Glue databases/tables.
  - Story A1.2: Implement batch ingestion Lambda/Glue jobs for OpenAQ.
    - Task: Build API client with pagination & retries.
    - Task: Store daily partitions in S3, log metadata.
  - Story A1.3: Add weather enrichment feed.
    - Task: Integrate NOAA/Weather API client.
    - Task: Join weather features with AQ data.
- **Feature A2: Data Quality & Validation**
  - Story A2.1: Implement validation rules (missing data, coverage thresholds).
    - Task: Great Expectations/Deequ suite.
    - Task: Alert pipeline if thresholds fail.
  - Story A2.2: Compute AQI from pollutant concentrations.
    - Task: Implement EPA AQI formula.
    - Task: Unit tests per pollutant.

### Epic B: Modeling & Registry

- **Feature B1: Baseline Model Development**
  - Story B1.1: Feature engineering notebook (lag features, weather joins).
    - Task: Define feature schema and transformation code.
  - Story B1.2: Train baseline models (RandomForest, Prophet, ARIMA).
    - Task: Automate experiments with MLflow logging (params/metrics).
    - Task: Evaluate per-city metrics and calibration across AQI bands.
- **Feature B2: Registry & Lifecycle**
  - Story B2.1: Deploy MLflow tracking server on ECS/EKS.
    - Task: Configure backend store (RDS/Postgres) + MinIO/S3 artifact store.
  - Story B2.2: Register best models, set aliases, implement promotion policy.
    - Task: Automate in MWAA DAG: compare metrics → promote if thresholds met.
  - Story B2.3: Implement retraining trigger from drift/accuracy drop.
    - Task: Evaluate drift metrics weekly.
    - Task: Trigger new training run when thresholds exceeded.

### Epic C: Serving & API

- **Feature C1: FastAPI Service**
  - Story C1.1: Build `/forecast`, `/model-info`, `/reload` endpoints.
    - Task: Implement Pydantic schemas, caching, error handling.
    - Task: Integrate with MLflow Model Registry (alias-based loading).
  - Story C1.2: Deploy container on ECS Fargate with CI/CD.
    - Task: Create Dockerfile + GitHub Actions for push/deploy.
    - Task: Configure IAM roles and Secrets Manager for credentials.
- **Feature C2: Batch Forecast Publication**
  - Story C2.1: MWAA task to write daily forecasts to DynamoDB/S3.
    - Task: Format outputs per city/day, include confidence intervals.
  - Story C2.2: SNS/Slack notifications for high AQI predictions.
    - Task: Build templated message with severity level.

### Epic D: Monitoring & Dashboarding

- **Feature D1: Metrics & Logging**
  - Story D1.1: Instrument FastAPI with Prometheus metrics (latency, error rate).
    - Task: Add middleware exporters.
  - Story D1.2: Collect model accuracy metrics (forecast vs. actual) daily.
    - Task: Scheduled job to compare predictions and actual AQI.
- **Feature D2: Dashboards & Alerts**
  - Story D2.1: Grafana dashboard (AQI forecast, accuracy, API health).
    - Task: Define panels/queries; add drill-down for per-city data.
  - Story D2.2: Evidently drift monitoring service.
    - Task: Deploy Evidently container; schedule capture/analyze jobs.
    - Task: Integrate Prometheus drift metrics + alerts.
  - Story D2.3: CloudWatch/Prometheus alerts.
    - Task: Set thresholds for pipeline failures, API latency, accuracy drop.

### Epic E: Orchestration & Operations

- **Feature E1: MWAA DAGs**
  - Story E1.1: Implement DAG skeleton (ingest→feature→train→deploy).
    - Task: Parameterize city list, schedule cadence.
  - Story E1.2: Add retry/alert policies with Slack integration.
    - Task: On failure, send run context + logs.
- **Feature E2: Security & Compliance**
  - Story E2.1: IAM least-privilege for MWAA, ECS, SageMaker.
  - Story E2.2: Secrets management via AWS Secrets Manager / Parameter Store.

### Epic F: Enhancements (Optional)

- **Feature F1: Advanced Models**
  - Story F1.1: Add LSTM/TFT model option (tutorial_06 inspiration).
    - Task: Leverage SageMaker with GPU support.
  - Story F1.2: SHAP/feature attribution reports per forecast.
- **Feature F2: Multi-City Rollout**
  - Story F2.1: Scaling ingestion and feature store for additional cities.
  - Story F2.2: Dynamic dashboard filters per city/region.

## 7. MVP Scope

Focus on delivering a vertical slice that proves the data → model → serving → monitoring loop for a single city:

- **Data**
  - Nightly batch ingestion of OpenAQ data (one city) and a basic weather feed into S3.
  - Minimal validation (missing-value checks, AQI computation) with logs in CloudWatch.
- **Model**
  - Feature engineering script that builds lagged AQI + weather features.
  - Baseline RandomForest/Prophet model trained via SageMaker or ECS job; experiment tracked in MLflow.
  - Manual model registration with version/alias management.
- **Serving**
  - FastAPI container on ECS Fargate exposing `/forecast` (daily AQI prediction) and `/model-info`.
  - Manual reload endpoint to pull the latest registered model.
- **Monitoring**
  - Prometheus metrics (request count, latency, forecast vs. actual MAE) scraped from the API.
  - Grafana dashboard with panels for latest forecast, API health, and accuracy trend.
- **Orchestration**
  - MWAA DAG that runs ingestion → feature build → model training/eval (nightly) and sends Slack notification with metrics; deployment/manual approval can be out of scope for MVP.

Deferred to post-MVP: multi-city rollout, Evidently drift automation, SNS alerts, automated deployment triggers, advanced models, and SHAP explanations.
