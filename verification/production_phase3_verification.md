# Phase 3 Verification: CI/CD Pipeline 🚀

This phase verifies that your **GitHub Actions** workflow correctly builds your Docker images, pushes them to AWS ECR, and automatically deploys them to your production server.

## 1. Prerequisites Check

- [ ] **GitHub Secrets Configured**:
  - `AWS_ACCESS_KEY_ID`
  - `AWS_SECRET_ACCESS_KEY`
  - `AWS_REGION` (e.g., `ap-southeast-1`)
  - `EC2_SSH_KEY` (Content of `infrastructure/generated_key.pem`)
  - `SERVER_IP` (e.g., `18.138.62.41`)

## 2. Triggering the Pipeline

1.  **Make a Change**:

    - Edit `presentation.md` or any harmless file.
    - Commit and push to `main` branch:
      ```bash
      git add .
      git commit -m "Trigger CI/CD test"
      git push origin main
      ```

2.  **Monitor GitHub Actions**:
    - Go to your GitHub Repository -> **Actions** tab.
    - [ ] Verify workflow "Deploy to Production" starts.
    - [ ] Verify "Build and Push" job succeeds.
    - [ ] Verify "Deploy to EC2" job succeeds.

## 3. Verification on Server

1.  **Check Image Updates**:

    - Connect to server: `ssh -i infrastructure/generated_key.pem ubuntu@${SERVER_IP}`
    - Run: `docker images`
    - [ ] Use `grep` to confirm a new image tag exists (matching the Git SHA).

2.  **Check Container Restart**:
    - Run: `docker compose -f docker-compose.prod.yml ps`
    - [ ] Verify containers (FastAPI/Airflow) have a recent "CREATED" time (less than 5 mins ago).

## 4. Final System Helper

- [ ] **API Health**: Curl the health endpoint again to ensure the new code is live.
  ```bash
  curl http://${SERVER_IP}/health
  ```
