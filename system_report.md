# 🌤️ AQI Forecasting System Report

## 1. Problem Statement

**Objective**: Predict Air Quality Index (AQI) for Hanoi, Vietnam, 24 hours in advance.
**Goal**: Provide actionable data to protect public health and mitigate exposure to hazardous pollution levels (PM2.5).

## 2. System Architecture

The system is a **Modular MLOps Platform** deployed on AWS EC2 using Docker containers.

| Component          | Technology               | Purpose                                                             |
| :----------------- | :----------------------- | :------------------------------------------------------------------ |
| **Orchestration**  | **Apache Airflow**       | Manages data pipelines (Ingestion, Training, Tuning).               |
| **Model Tracking** | **MLflow**               | Tracks experiments, metrics (MAE/RMSE), and stores model artifacts. |
| **Model Serving**  | **FastAPI**              | Exposes the trained model as a REST API for real-time inference.    |
| **Monitoring**     | **Grafana + Prometheus** | Monitors server health and pipeline performance.                    |
| **Infrastructure** | **Docker Compose**       | Containerized deployment ensuring consistency across environments.  |

## 3. Data Pipeline Flow (DAGs)

The system is driven by three primary automated workflows.

```mermaid
graph TD
    subgraph "Daily Training Pipeline"
        A[OpenAQ API] -->|Ingest Last 24h| B(Raw Data)
        B -->|Validate & Curate| C(Curated Data)
        C -->|Feature Engineering| D(Features.parquet)
        D -->|Train XGBoost| E(Model Candidate)
        E -->|Log Metrics| F[MLflow Registry]
    end

    subgraph "Monthly Tuning Pipeline"
        D -->|Load Data| G[Optuna Study]
        G -->|Minimize RMSE| H[Best Params JSON]
        H -.->|Config Injection| E
    end

    subgraph "Inference Request"
        User -->|GET /predict| API[FastAPI]
        API -->|Load Model| F
        API -->|Return JSON| User
    end
```

## 4. Sequence Diagram: Automated Training Loop

How the system autonomously updates itself every day.

```mermaid
sequenceDiagram
    participant S as Scheduler (Airflow)
    participant W as Worker
    participant API as OpenAQ
    participant DB as Local Storage
    participant ML as MLflow
    participant O as Optuna (Monthly)

    Note over S: Daily Trigger (00:00 UTC)
    S->>W: Run ingest_data
    W->>API: Fetch Hanoi Air Quality
    API-->>W: Return JSON
    W->>DB: Save to data/raw/

    S->>W: Run validate_and_curate
    W->>DB: Read Raw -> Quality Check -> Write Curated

    S->>W: Run build_features
    W->>DB: Create Lag Features (Yesterday, Last Week)

    S->>W: Run train_model
    W->>DB: Load Best Params (from Optuna)
    W->>W: Train XGBoost
    W->>ML: Log MAE, RMSE, Model Artifact
    ML-->>W: Acknowledge Registry
```

## 5. Directory Structure

```text
mvp/
├── infrastructure/     # Docker Compose & Server Config
├── orchestration/      # Airflow DAGs (Training, Backfill, Tuning)
├── ingestion/          # Scripts to fetch & validate OpenAQ data
├── feature_eng/        # Logic to create lags & sliding windows
├── training/           # XGBoost logic, Optuna tuning, MLflow logging
└── serving/            # FastAPI app implementation

## 6. MLflow Experiment Results 🧪

A summary of model evolution tracked via MLflow.

| Date | Run Name | Configuration | MAE | RMSE | Notes |
| :--- | :--- | :--- | :--- | :--- | :--- |
| **Dec 25 16:47** | `angry-conch-436` | **Conservative**<br>`depth=3`, `lr=0.06` | **31.99** | **41.56** | **Current Best Stable Model**.<br>Reduced overfitting risk despite slightly higher error. |
| **Dec 25 16:27** | `nosy-stork-803` | **Aggressive**<br>`depth=11`, `lr=0.24` | 29.94 | 41.45 | **Lowest Error**.<br>However, high complexity implies potential overfitting to training data. |
| **Dec 25 09:58** | `luxuriant-elk-859` | **Baseline**<br>`depth=10`, `lr=0.1` | 42.43 | 50.51 | Initial run on full 180-day dataset.<br>Default parameters struggled with complexity. |
| **Dec 24 15:51** | `bouncy-wasp-276` | **Legacy**<br>`Default` | 20.86 | 32.21 | *Outdated Benchmark*.<br>Run on small 10-day dataset. Not comparable to full production runs. |

### Key Takeaways
1.  **Data Volume Impact**: Moving from 10 days to 180 days (6 months) increased error metrics (RMSE 32 -> 50) because the model encountered real-world weather variability (storms, seasons) that was missing in the short demo.
2.  **Tuning Success**: Automated Optuna tuning reduced the error on the full dataset from **~50.5 down to ~41.5** (an **18% improvement**).
3.  **Stability Choice**: We selected the "Conservative" model (`angry-conch-436`) for production to ensure reliability over raw accuracy.

## 7. System Health Snapshot 🏥

Real-time status checks performed on the production server.

| Component | Status | metric | Evidence |
| :--- | :--- | :--- | :--- |
| **Airflow Pipelines** | 🟢 **Healthy** | `11 Success Runs` | Last run: `2025-12-25 09:45 UTC` (Manual Trigger) |
| **Model Serving API** | 🟢 **Online** | `HTTP 200 OK` | Endpoint: `/docs` accessible via Nginx proxy. |
| **MLflow Registry** | 🟢 **Active** | `Experiment ID: 1` | Tracking `aqi-forecasting-mvp` with 10+ runs. |
| **Monitoring Stack** | 🟢 **Up** | `Uptime: 7h+` | Grafana & Prometheus containers running stable. |

### Conclusion
The MVP system is fully operational. It successfully ingests data, navigates complex real-world weather patterns through automated tuning, and serves predictions via a robust API. The infrastructure is containerized and monitoring is active.

```
