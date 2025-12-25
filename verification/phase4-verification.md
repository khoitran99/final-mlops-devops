# Phase 4 Verification Guide – Monitoring & Dashboarding

## Step 1 – Launch the Stack

From the project root (where `docker-compose.yml` is in `monitoring/`):

```bash
cd monitoring
docker-compose up --build -d
```

This starts:

- **aqi-service** on `localhost:8000`
- **Prometheus** on `localhost:9090`
- **Grafana** on `localhost:3000`

## Step 2 – Generate Traffic

1.  Check API health:
    ```bash
    curl http://localhost:8000/health
    ```
2.  Send some predictions to generate metrics:
    ```bash
    for i in {1..20}; do
       curl -X POST http://localhost:8000/predict -H "Content-Type: application/json" -d '{"date": "2025-12-18"}'
       sleep 0.5
    done
    ```

## Step 3 – Verify Prometheus

1.  Open [http://localhost:9090](http://localhost:9090).
2.  Type `http_requests_total` in the query bar and execute.
3.  You should see counters with labels like `handler="/predict"`.

## Step 4 – Verify Grafana Dashboard

1.  Open [http://localhost:3000](http://localhost:3000).
2.  Login with: `admin` / `admin`.
3.  Go to **Dashboards** > **Browse**.
4.  Click **AQI Forecasting Dashboard**.
5.  Observe the "API Request Rate" and "Latency" panels populating with data.

## Cleanup

To stop the stack:

```bash
docker-compose down
```
