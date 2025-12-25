FROM apache/airflow:2.10.3
USER root
RUN apt-get update \
    && apt-get install -y --no-install-recommends \
    build-essential \
    && apt-get autoremove -yqq --purge \
    && apt-get clean \
    && rm -rf /var/lib/apt/lists/*

USER airflow
# Install dependencies for our scripts
RUN pip install --no-cache-dir \
    pandas \
    scikit-learn \
    mlflow>=2.0.0 \
    boto3 \
    pyarrow \
    requests
