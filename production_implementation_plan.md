# Production Implementation Plan

This document outlines the detailed steps to migrate the Air Quality Forecasting MVP to a scalable, production-grade AWS environment.

## Phase 1: Infrastructure Foundation ☁️

**Goal**: Secure, scalable base infrastructure.

### 1.1 VPC & Networking

- **Task**: Create VPC with public (ALB/NAT) and private (App/DB) subnets.
- **Deliverable**: Terraform module or `vpc.yml` CloudFormation.

### 1.2 Container Registry (ECR)

- **Task**: Provision private ECR repositories.
  - `aqi-ingestion`
  - `aqi-training`
  - `aqi-serving`
- **Deliverable**: ECR URIs ready for push.

### 1.3 Object Storage (S3)

- **Task**: Create buckets with lifecycle policies and encryption.
  - `aqi-prod-raw`: Ingestion landing zone.
  - `aqi-prod-features`: Feature store.
  - `aqi-prod-mlflow`: Model artifacts.

## Phase 2: Data & ML Platform 🧠

**Goal**: Centralized, persistent state for ML tooling.

### 2.1 Metadata Stores (RDS)

- **Task**: Launch PostgreSQL instance(s) in private subnet.
  - Database 1: `mlflow_db` (Tracking).
  - Database 2: `airflow_db` (Orchestration).

### 2.2 Remote MLflow Server

- **Task**: Deploy MLflow Tracking Server.
  - Compute: ECS Fargate (Small task).
  - Config: Point to RDS (Backend) and S3 (Artifacts).
- **Deliverable**: Internal URL `http://mlflow.internal:5000`.

## Phase 3: CI/CD Pipeline 🔄

**Goal**: Automated testing and deployment.

### 3.1 GitHub Actions Workflows

- **Task**: Create `.github/workflows/deploy-prod.yml`.
  - **Build**: Docker build & tag with Git SHA.
  - **Test**: Run `pytest` on ingestion/training logic.
  - **Push**: Upload images to ECR.
  - **Deploy**: Update ECS Service / MWAA DAGs.

## Phase 4: Application Deployment 🚀

**Goal**: Live traffic serving and automated pipelines.

### 4.1 Serving API (ECS/App Runner)

- **Task**: Deploy FastAPI container.
  - Config: Load model from S3 (MLflow artifact).
  - Scale: Min 2 instances for High Availability.
  - Access: ALB with HTTPS (ACM Certificate).

### 4.2 Orchestration (MWAA)

- **Task**: Create Amazon MWAA Environment.
  - DAG Sync: Point to `s3://aqi-prod-dags`.
  - Variables: Set `OPENAQ_API_KEY`, `MLFLOW_TRACKING_URI`.

## Phase 5: Monitoring & Reliability 🛡️

**Goal**: Production-grade observability.

### 5.1 CloudWatch Integration

- **Task**: Configure log drivers for all containers (`awslogs`).
- **Task**: Create Dashboards for:
  - API Latency/Throughput.
  - CPU/Memory Utilization.
  - Pipeline Failures.

### 5.2 Alarms

- **Task**: SNS Alerts for:
  - `5xx` Error Rate > 1%.
  - DAG Failures.
