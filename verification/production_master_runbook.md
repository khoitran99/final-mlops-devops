# 🦅 AQI Forecasting MVP: Production Verification Master Runbook

Use this guide to verify the complete end-to-end functionality of your deployment.

## 1. 🌍 Infrastructure & Access

- [ ] **Access Server via SSH**
  ```bash
  ssh -i infrastructure/generated_key.pem ubuntu@18.138.62.41
  ```
- [ ] **Verify Services are Running**

  ```bash
  cd ~/projects/mvp/infrastructure
  docker compose -f docker-compose.prod.yml ps
  ```

  **Expected Result**: `nginx`, `airflow-webserver`, `airflow-scheduler`, `mlflow`, `fastapi`, `postgres`, `prometheus`, `grafana` should all be `Up`.

  > **Note**: `airflow-webserver` may take ~3 minutes to be "healthy" after a restart because it auto-installs XGBoost.

## 2. 🔐 Security & Networking (Nginx)

| Service        | URL                                                          | Credentials                      | Status         |
| :------------- | :----------------------------------------------------------- | :------------------------------- | :------------- |
| **FastAPI**    | [http://18.138.62.41/docs](http://18.138.62.41/docs)         | _None_                           | [ ] Access OK  |
| **Airflow**    | [http://18.138.62.41/airflow/](http://18.138.62.41/airflow/) | User: `admin` / Pass: `admin`    | [ ] Login OK   |
| **MLflow**     | [http://18.138.62.41/mlflow/](http://18.138.62.41/mlflow/)   | User: `admin` / Pass: `password` | [ ] UI Loads   |
| **Grafana**    | [http://18.138.62.41/grafana/](http://18.138.62.41/grafana/) | User: `admin` / Pass: `admin`    | [ ] Login OK   |
| **Prometheus** | _Internal Only (Port 9090 blocked)_                          | _N/A_                            | [ ] Blocked OK |

> **Note**: If you see "404 Not Found" or "Too Many Redirects", ensure specific prefixes (`/airflow/`, `/grafana/`) are used.

## 3. 🌊 Data Pipeline (Airflow)

Go to **Airflow UI** -> **DAGs**.

### 3.1 Historical Backfill

- [ ] **DAG**: `aqi_backfill_pipeline`
- [ ] **Action**: Trigger manually if not done.
- [ ] **Verify**:
  - Click **Graph View**.
  - Click the `backfill_2_years` task -> **Logs**.
  - Look for: `Ingestion completed successfully`.
  - Look for: `Uploaded raw data to s3://...` (If S3 backup is working).

### 3.2 Daily Training Pipeline

- [ ] **DAG**: `aqi_training_pipeline`
- [ ] **Action**: Trigger manually.
- [ ] **Verify**:
  - Tasks: `ingest_data` -> `build_features` -> `train_model` all stick (Green).
  - **Logs (train_model)**: Look for `XGBoost Model logged to MLflow`.

## 4. 🧠 Model Registry (MLflow)

Go to **MLflow UI** -> **Experiments** -> `aqi-forecasting-mvp`.

- [ ] **Check Run**: Click the latest run (Top of list).
- [ ] **Parameters**: Verify `learning_rate` (0.1) and `n_estimators`.
- [ ] **Artifacts**: Verify `model/` folder exists with `xgboost` flavor.

## 5. 🚀 Prediction API (FastAPI)

- [ ] **Test Endpoint**:
      Go to [http://18.138.62.41/docs](http://18.138.62.41/docs).
      Click **POST /predict** -> **Try it out**.
      **Request Body**:
  ```json
  {
    "city": "Hanoi",
    "steps": 24
  }
  ```
  **Execute**.
- [ ] **Result**: Should return JSON with `forecast` array.

## 6. 📊 Monitoring (Grafana)

Go to **Grafana UI**.

- [ ] **Data Source**: Configuration -> Data Sources -> Verify `Prometheus`.
- [ ] **Dashboard**: Dashboards -> Import -> ID `3662` (Docker) or `1860` (Node Exporter) _if configured_.
  - _Note: In this MVP, we basic container monitoring. Check default Prometheus metrics._

## 🆘 Troubleshooting

### Issue: "502 Bad Gateway" on all services

**Cause**: You restarted backend services (Airflow, MLflow) and their internal IPs changed. Nginx is trying to talk to the old IPs.
**Fix**:

```bash
# On the server
cd ~/projects/mvp/infrastructure
docker compose -f docker-compose.prod.yml restart nginx
```

### Issue: "Airflow Log Forbidden (403)"

**Cause**: Scheduler and Webserver secret keys are out of sync.
**Fix**: This is permanently fixed in configuration, but if it recurs:

```bash
docker compose -f docker-compose.prod.yml restart airflow-webserver airflow-scheduler
```

## ✅ Verification Complete?

If all checkboxes are checked, your system is **Production Ready**! 🚀
