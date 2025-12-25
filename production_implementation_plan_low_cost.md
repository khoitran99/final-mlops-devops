# Production Implementation Plan (Budget / Low-Cost) 💰

This plan outlines a **"Lift & Shift"** strategy to move your Docker Compose setup to a single Cloud Server (EC2/Lightsail). This dramatically reduces complexity and cost by removing managed services like RDS, MWAA, and NAT Gateways.

**Estimated Cost**: ~$98 / month (vs. $500+ for the Enterprise architecture).

## Phase 1: Infrastructure (The "Single Box") 📦

**Goal**: Provision a single, robust server to host the entire stack.

### 1.1 Compute (AWS EC2)

- **Instance Type**: `t3.large` (2 vCPU, 8 GiB RAM).
  - _Reason_: 8GB RAM ensures Airflow, MLflow, and Training jobs run smoothly without constant crashing.
- **Storage (EBS)**: 150 GB `gp3` Root Volume.
- **Networking**:
  - Deploy in a **Public Subnet**.
  - **Elastic IP (EIP)**: Attach a static IP to the instance.
  - **Security Group**:
    - Allow `TCP 22` (SSH) from _Your IP Only_.
    - Allow `TCP 80/443` (HTTP/HTTPS) from _Anywhere_ (0.0.0.0/0).
- **Cost Savings**: No NAT Gateway ($32/mo saved), No ALB ($16/mo saved).

### 1.2 Object Storage (S3)

- **Task**: Keep S3 for durable/infinite data storage.
  - `aqi-prod-data`: Raw data & MLflow Artifacts.
  - _Note_: Do not store large files on the EC2 disk itself.

## Phase 2: Software Stack (Docker Compose) 🐳

**Goal**: Replicate your local setup on the server.

### 2.1 Database (Self-Hosted)

- **Strategy**: Instead of RDS, run PostgreSQL as a container in `docker-compose`.
- **Persistence**: Mount a host directory (e.g., `/opt/aqi/postgres-data`) to the container's volume.

### 2.2 Orchestration & Serving

- **Strategy**: Run Airflow (Scheduler/Webserver), MLflow, and FastAPI all in the same Compose file.
- **Reverse Proxy (Nginx/Traefik)**:
  - Add an Nginx container to handle incoming traffic on Port 80.
  - Route `/api` -> FastAPI.
  - Route `/airflow` -> Airflow UI (Protected by Basic Auth).
  - Route `/mlflow` -> MLflow UI (Protected by Basic Auth).

### 2.3 Model Training Strategy 🏋️

In this "Single Box" setup, training happens **directly on the EC2 instance**.

- **Execution**: The Airflow Scheduler spawns a Docker container (or local process) to run `train.py`.
- **Resource Management**:
  - With `t3.large` (8GB), you have sufficient memory for most training tasks.
  - **Recommendation**: Still enable 2GB-4GB of Swap as a safety net.
  - **Schedule**: Run training at night (e.g., 2 AM) for best performance.

## Phase 3: CI/CD "GitOps" 🔄

**Goal**: Simple, automated updates.

### 3.1 Deployment Workflow (GitHub Actions)

1.  **Build**: Github Actions builds Docker images -> Pushes to **Amazon ECR** (or Docker Hub).
2.  **Deploy**:
    - Workflow SSHs into the EC2 instance.
    - Runs `docker-compose pull`.
    - Runs `docker-compose up -d`.
    - Prunes old images.

## Phase 4: Monitoring (Lightweight) 🔍

- **CloudWatch Agent**: Install on EC2 to push logs (optional).
- **Uptime Robot (Free)**: Ping your API health endpoint (`/health`) every 5 mins.
- **Local Prometheus**: Keep running Prometheus/Grafana containerized on the box for detailed metrics.

## Phase 5: Making the Model Stronger 🧠

**Goal**: Move from "MVP Baseline" to "Production Precision".

### 5.1 Data Backfill (The #1 Fix)

- **Problem**: The MVP might only have a few days of data. AI cannot learn without history.
- **Action**: Update your ingestion DAG to fetch the last **2 Years** of data from OpenAQ.
- **Result**: The model will learn seasonality (Summer vs. Winter) and trends, instantly boosting accuracy.

### 5.2 Better Algorithms

- **Action**: Upgrade from `RandomForest` to **XGBoost** or **LightGBM**.
- **Why**: These are the industry standards for tabular time-series data. They are faster and often 10-20% more accurate.

### 5.3 Automated Tuning

- **Action**: Add **Optuna** to your training pipeline.
- **Why**: Instead of guessing parameters (e.g., `n_estimators=100`), let the AI test 50 combinations automatically to find the perfect math for Hanoi's weather patterns.

---

## Architecture Diagrams 📐

### 1. "Single Box" Infrastructure

How the system maps to the physical EC2 instance.

```mermaid
graph TB
    subgraph AWS Cloud
        subgraph VPC [Public Subnet]
            EIP((Elastic IP))

            subgraph EC2 [EC2 Instance: t3.large]
                Nginx[Nginx Proxy]

                subgraph Docker Compose Stack
                    Airflow[Airflow Scheduler & Web]
                    API[FastAPI Service]
                    MLflow[MLflow Server]
                    DB[(Postgres DB)]
                    Prometheus[Prometheus & Grafana]
                end
            end
        end

        S3[(S3 Bucket: Data & Artifacts)]
        ECR[(ECR: Docker Images)]
    end

    User((User / Internet)) -->|HTTP:80| Nginx
    Nginx --> API
    Nginx --> Airflow
    Nginx --> MLflow

    Airflow -->|Write/Read| DB
    Airflow -->|Train Model| S3
    Airflow -->|Pull Images| ECR
```

### 2. Deployment Workflow (GitOps)

How code gets from your laptop to the server.

```mermaid
sequenceDiagram
    participant Dev as You (Developer)
    participant GH as GitHub Actions
    participant ECR as AWS ECR
    participant EC2 as Production Server

    Dev->>GH: git push main
    GH->>GH: Build Docker Images
    GH->>ECR: Push Images (Tag: sha-123)
    GH->>EC2: SSH Command
    EC2->>ECR: docker-compose pull
    EC2->>EC2: docker-compose up -d
    Note right of EC2: System Updated!
```

---

## Cost Breakdown (Estimated)

| Service           | Spec                                      | Approx Monthly Cost |
| :---------------- | :---------------------------------------- | :------------------ |
| **EC2**           | `t3.large` (Singapore - `ap-southeast-1`) | ~$77.00             |
| **EBS**           | 150 GB gp3                                | ~$15.00             |
| **S3**            | Data Storage                              | ~$1.00              |
| **Data Transfer** | Outbound Traffic (Est.)                   | ~$5.00              |
| **Total**         |                                           | **~$98.00 / month** |

_Note: This configuration provides robust RAM (8GB) and plenty of storage (150GB), ensuring long-term stability without immediate maintenance needs._
