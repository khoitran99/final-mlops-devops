FROM python:3.10-slim

RUN apt-get update && \
    apt-get install -y --no-install-recommends build-essential curl && \
    rm -rf /var/lib/apt/lists/*

RUN pip install --no-cache-dir \
        mlflow==2.17.2 \
        psycopg2-binary==2.9.9 \
        boto3==1.34.34

EXPOSE 5000

ENTRYPOINT ["mlflow"]
