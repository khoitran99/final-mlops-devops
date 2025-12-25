# Production Verification Guide - Phase 2: Software Stack

**Objective**: Deploy the Application Code and Docker Containers to your running EC2 Server.

## 1. Prerequisites

- [ ] Phase 1 (Infrastructure) verified and SSH access confirmed.
- [ ] SSH Key (`generated_key.pem`) available.
- [ ] **Crucial**: You need your `.env` variables ready (OPENAQ_KEY, AWS_KEYS, DB_PASSWORD).

## 2. Copy Code to Server

We will copy the entire project to the server's `~/projects` folder.

**Run on your Local Laptop:**

```bash
# Get the IP
SERVER_IP=$(terraform -chdir=infrastructure output -raw server_public_ip)

# 1. Create directory first (Important!)
ssh -i infrastructure/generated_key.pem ubuntu@${SERVER_IP} "mkdir -p ~/projects/mvp"

# 2. Copy MVP folder
scp -i infrastructure/generated_key.pem -r . ubuntu@${SERVER_IP}:~/projects/mvp
```

## 3. Run Setup Script (Remote)

**SSH into Server:**

```bash
ssh -i infrastructure/generated_key.pem ubuntu@${SERVER_IP}
```

**Run Setup:**

```bash
cd ~/projects/mvp/infrastructure
chmod +x setup.sh
./setup.sh
```

- **Verify**: Check that `docker --version` and `docker compose version` return valid versions.
- **Note**: If it asks you to logout, exit ssh and reconnect.

## 4. Configure Environment

Create the `.env` file on the server.

```bash
cd ~/projects/mvp/infrastructure
nano .env
```

**Paste your variables:**

```ini
POSTGRES_USER=airflow
POSTGRES_PASSWORD=airflow
POSTGRES_DB=airflow
AWS_ACCESS_KEY_ID=YOUR_ID
AWS_SECRET_ACCESS_KEY=YOUR_KEY
AWS_REGION=ap-southeast-1
OPENAQ_API_KEY=YOUR_KEY
S3_BUCKET_RAW=aqi-forecasting-mvp-raw-xxxx (Check terraform output)
GRAFANA_PASSWORD=admin
```

Create the htpasswd file for Nginx (User: admin, Pwd: password):

```bash
# Create nginx folder if not exists
mkdir -p nginx
# Create password file (admin / password)
echo "admin:\$apr1\$7t.0/..1\$q./.../" > nginx/.htpasswd
# OR use openssl to generate one:
# openssl passwd -apr1
```

## 5. Launch Services

```bash
docker compose -f docker-compose.prod.yml up -d --build
```

- **Wait**: It will take 5-10 minutes to build the images on the server.

## 6. Verify Deployment

1.  **Check Containers**: `docker compose -f docker-compose.prod.yml ps` (All should be Up).
2.  **Check API (Public)**:
    - Open Browser: `http://<SERVER_IP>/docs` -> Should show FastAPI Swagger.
3.  **Check Airflow (Protected)**:
    - Open Browser: `http://<SERVER_IP>/airflow/`
    - Login (Nginx): admin / password
    - Login (Airflow): (You need to create admin user first)
    ```bash
    # Run this ONCE on server
    docker compose -f docker-compose.prod.yml exec airflow-webserver airflow users create \
        --username admin --firstname Admin --lastname User \
        --role Admin --email admin@example.com --password admin
    ```

**Success!** Your pipeline is now running in production! 🚀
