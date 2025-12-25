# AQI Forecasting MVP: Production Architecture

## Final Project Technical Overview

---

## 1. Project Overview & Strategy

**Goal**: Deploy a robust Air Quality Index (AQI) forecasting system with a focus on maintainability, reproducibility, and cost-efficiency.

**Technical Strategy: "Lift & Shift" to Single-Node Architecture**
Instead of a complex distributed microservices mesh (EKS/ECS), we utilize a monolithic containerized architecture on a robust single server. This minimizes operational overhead while maintaining separation of concerns via Docker.

- **Infrastructure**: AWS EC2 (Single Node)
- **Orchestration**: Docker Compose
- **Cost Efficiency**: ~$98/mo (vs Enterprise $500+)

---

## 2. High-Level System Infrastructure

The system resides within a single AWS Public Subnet for simplified networking, relying on Security Groups for access control. Cost optimization is achieved by bypassing NAT Gateways and Load Balancers.

```mermaid
graph TB
    subgraph AWS_Cloud [AWS Cloud (ap-southeast-1)]
        style AWS_Cloud fill:#f9f9f9,stroke:#333,stroke-width:2px

        subgraph VPC [VPC]
            style VPC fill:#ffffff,stroke:#666,stroke-dasharray: 5 5

            subgraph Public_Subnet [Public Subnet]
                style Public_Subnet fill:#e6fffa,stroke:#00b8d9

                EIP((Elastic IP)):::aws

                subgraph Security_Group [Security Group Firewall]
                    style Security_Group fill:#fff0f0,stroke:#ff5252

                    EC2_Instance[Compute Node: t3.large]:::aws
                end
            end
        end

        S3_Bucket[(S3: Data Lake & Artifacts)]:::aws
        ECR_Registry[(ECR: Container Registry)]:::aws
    end

    User((User / Public)) -->|HTTP/HTTPS| EIP
    Dev((Developer)) -->|SSH:22| EIP
    EC2_Instance <--> S3_Bucket
    EC2_Instance <--> ECR_Registry

    classDef aws fill:#FF9900,stroke:#232F3E,color:white;
```

---

## 3. Application Layer Architecture (Docker Compose)

All services run as containers tailored for inter-service communication via a custom bridge network.

- **Ingress**: Nginx acts as the reverse proxy (API Gateway).
- **Orchestration**: Airflow manages ETL and ML pipelines.
- **Serving**: FastAPI serves predictions.
- **Tracking**: MLflow tracks experiments and registry.

```mermaid
graph LR
    subgraph Host_EC2 [EC2 Host OS]
        subgraph Docker_Network [Docker Bridge Network]
            direction LR
            Nginx[Nginx Reverse Proxy]:::proxy

            subgraph Data_Layer
                Postgres[(PostgreSQL)]:::db
            end

            subgraph App_Layer
                FastAPI[FastAPI Model Serving]:::app
                Airflow[Airflow Scheduler/Web]:::app
                MLflow[MLflow Server]:::app
            end

            subgraph Monitoring
                Prometheus[Prometheus]:::mon
                Grafana[Grafana]:::mon
            end
        end
    end

    Internet -->|Port 80| Nginx
    Nginx -->|/api| FastAPI
    Nginx -->|/airflow| Airflow
    Nginx -->|/mlflow| MLflow

    Airflow --> Postgres
    MLflow --> Postgres
    FastAPI --> MLflow

    classDef proxy fill:#7d3c98,stroke:#fff,color:white;
    classDef db fill:#336791,stroke:#fff,color:white;
    classDef app fill:#2ecc71,stroke:#fff,color:white;
    classDef mon fill:#e74c3c,stroke:#fff,color:white;
```

---

## 4. Network Security & Routing Details

We implement a layered security model despite the single-node architecture.

### Ingress Flow (Mermaid Sequence)

```mermaid
sequenceDiagram
    participant Client
    participant SG as AWS Security Group
    participant Nginx as Nginx Container
    participant App as Internal Service (Airflow/FastAPI)

    Client->>SG: Request (Port 80)
    Note over SG: Allow 0.0.0.0/0
    SG->>Nginx: Forward Packet
    Note over Nginx: Reverse Proxy Logic

    alt Path is /api
        Nginx->>App: ProxyPass http://fastapi:8000
    else Path is /airflow
        Nginx->>App: ProxyPass http://airflow:8080
        Note right of Nginx: Basic Auth Challenge
    end

    App-->>Client: Response
```

- **Security Groups**: Whitelist strict SSH (My IP) and open Web (Anywhere).
- **Application Level**: Basic Auth applied to internal tools (Airflow/MLflow) via Nginx execution.

---

## 5. CI/CD Pipeline Architecture (GitOps)

Automation is handled via GitHub Actions to ensure zero-downtime capable updates using a "Pull & Up" strategy.

- **Build Stage**: Docker images built and pushed to ECR.
- **Deploy Stage**: SSH execution to pull latest images and restart containers.

```mermaid
flowchart LR
    Dev[Developer] -->|Push Code| Github[GitHub Repo]

    subgraph CI_Pipeline [GitHub Actions Runner]
        Lint[Lint & Test] --> Build[Docker Build]
        Build --> Push[Push to ECR]
    end

    Github --> CI_Pipeline

    subgraph AWS_Env [Production Environment]
        ECR[(Amazon ECR)]
        EC2[EC2 Server]
    end

    Push --> ECR
    CI_Pipeline -->|SSH Trigger| EC2
    EC2 -->|docker compose pull| ECR
    EC2 -->|docker compose up -d| EC2
```

---

## 6. MLOps Workflow: Training Pipeline

The Airflow DAG manages the end-to-end lifecycle of the model directly on the infrastructure.

1.  **Ingest**: Fetch historical data from OpenAQ (S3 Raw).
2.  **Process**: Clean and Feature Engineering (Pandas/Polars).
3.  **Train**: XGBoost/LightGBM training on EC2 resources.
4.  **Register**: Log metrics and artifacts to MLflow (S3 + Postgres).

```mermaid
stateDiagram-v2
    [*] --> Ingestion
    Ingestion --> Preprocessing : Raw Data (S3)
    Preprocessing --> Training : Cleaned CSV

    state Training {
        [*] --> SplitData
        SplitData --> OptimizeHyperparams : Optuna
        OptimizeHyperparams --> FitModel : XGBoost
        FitModel --> Evaluate
    }

    Training --> ModelRegistry : Log Artifacts
    ModelRegistry --> Deployment : Promote to Production

    note right of ModelRegistry
        Stored in MLflow
        Artifacts in S3
    end note
```

---

## 7. Data Storage Architecture

Persistence is decoupled from the compute instance to ensure data safety.

- **Block Storage (EBS gp3 - 150GB)**:
  - Hosts OS, Docker Images, and Postgres data volume.
  - High IOPS for database transactions.
- **Object Storage (S3 Standard)**:
  - **Raw Data**: Infinite retention of historical AQI data.
  - **ML Artifacts**: `.pkl`, `.onnx` model files via MLflow.
  - Decouples storage cost from compute cost.

---

## 8. Monitoring & Observability Stack

A lightweight observability stack ensures system health without heavy overhead.

- **Prometheus**: Scrapes metrics from Docker Engine and node exporter.
- **Grafana**: Visualizes system load (CPU/RAM/Disk) and custom model metrics.
- **Uptime Robot**: External verification of the `/health` endpoint.

```mermaid
graph TD
    subgraph Monitoring_Stack
        Prometheus[Prometheus Server]
        Grafana[Grafana Dashboard]
    end

    subgraph Targets
        Node[Node Exporter (Host)]
        Docker[Docker Engine]
        App[FastAPI /health]
    end

    Prometheus -->|Scrape 15s| Node
    Prometheus -->|Scrape 15s| Docker
    Prometheus -->|Scrape 30s| App

    Grafana -->|Query| Prometheus

    Alerts[Alert Manager] -->|High CPU| Email
    Prometheus --> Alerts
```

---

## 9. Cost Analysis & Resource Allocation

**Total Budget: ~$98.00 / Month**

| Component     | Specification                 | Justification                                        | Est. Cost      |
| :------------ | :---------------------------- | :--------------------------------------------------- | :------------- |
| **Compute**   | **t3.large** (2vCPU, 8GB RAM) | Required for Airflow Java heap + ML Training memory. | $77.00         |
| **Root Disk** | **EBS gp3** (150 GB)          | Postgres data + Docker overlay filesystem.           | $15.00         |
| **Storage**   | **S3 Standard**               | Low cost for large historical datasets.              | $1.00          |
| **Network**   | **Data Transfer Out**         | Serving API requests.                                | ~$5.00         |
| **Savings**   | No NAT Gateway / ALB          | Removed enterprise components.                       | **-$48.00/mo** |

---

## 10. Future Scalability Roadmap

While the MVP focuses on cost, the architecture is designed for migration.

| Phase                    | Change                     | Trigger                                |
| :----------------------- | :------------------------- | :------------------------------------- |
| **Phase 1 (Current)**    | Single Node Docker Compose | MVP / Low Traffic                      |
| **Phase 2 (HA)**         | Separate RDS & ElastiCache | Database Reliability required          |
| **Phase 3 (Scale)**      | EKS (Kubernetes)           | High Traffic / Multiple Model Versions |
| **Phase 4 (Serverless)** | SageMaker Training Jobs    | Heavy Training Workloads (>8GB RAM)    |

---
