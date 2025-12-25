from airflow import DAG
from airflow.operators.bash import BashOperator
from datetime import datetime, timedelta
import os

default_args = {
    'owner': 'airflow',
    'depends_on_past': False,
    'email_on_failure': False,
    'email_on_retry': False,
    'retries': 0,
    'retry_delay': timedelta(minutes=5),
}

with DAG(
    'aqi_training_pipeline',
    default_args=default_args,
    description='End-to-end AQI forecasting pipeline',
    schedule_interval='@daily',
    start_date=datetime(2025, 1, 1),
    catchup=False,
    tags=['mvp'],
) as dag:

    # We assume the project root is mounted at /opt/airflow/project
    PROJECT_ROOT = "/opt/airflow/project"
    
    # Environment variables for the scripts
    env = {
        **os.environ,
        "PYTHONPATH": PROJECT_ROOT,
        "MLFLOW_TRACKING_URI": "http://mlflow:5000"
    }

    ingest = BashOperator(
        task_id='ingest_data',
        bash_command=f'cd {PROJECT_ROOT} && python ingestion-validation/src/ingest_openaq.py --city "Hanoi"',
        env=env
    )

    validate = BashOperator(
        task_id='validate_and_curate',
        bash_command=f'cd {PROJECT_ROOT} && python ingestion-validation/src/validate_and_curate.py --city "Hanoi"',
        env=env
    )

    features = BashOperator(
        task_id='build_features',
        bash_command=f'cd {PROJECT_ROOT} && python feature_engineering/src/build_features.py --city "Hanoi"',
        env=env
    )

    train = BashOperator(
        task_id='train_model',
        bash_command=f'cd {PROJECT_ROOT} && python training/src/train.py --mlflow-uri "http://mlflow:5000" --experiment-name "aqi-airflow-pipeline"',
        env=env
    )

    ingest >> validate >> features >> train
