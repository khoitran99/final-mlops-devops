# Phase 0 – Prep & Tooling

This folder contains the minimum assets required to satisfy Phase 0 of the MVP plan:

1. **Repository scaffolding** – documented in the project root.
2. **Secrets/IAM placeholders** – tracked via `.env` (copy `.env.example`) until AWS Secrets Manager entries are provisioned.
3. **MLflow tracking bootstrap** – `mlflow/docker-compose.yml` spins up PostgreSQL, MinIO, and MLflow so experiments can be logged locally or from AWS services that reach this network.

## Usage

```bash
cd final/mvp/phase0/mlflow
cp .env.example .env   # adjust ports/secrets as needed
docker compose up -d
```

Health checks are embedded for every service. Once healthy, visit:

- MLflow UI: http://localhost:5500
- MinIO Console: http://localhost:9001 (default creds: `mlflow` / `mlflow123`)

Stop the stack with `docker compose down`.

## Next Steps

- Replace `.env` secrets with references to AWS Secrets Manager when running in cloud.
- Point SageMaker/Airflow jobs to this MLflow server via the exposed port (`MLFLOW_TRACKING_URI=http://<host>:5500`).
- Extend IaC (e.g., Terraform) once AWS accounts and networking baselines are available.
