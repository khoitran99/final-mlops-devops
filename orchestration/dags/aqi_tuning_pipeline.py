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
    'aqi_tuning_pipeline',
    default_args=default_args,
    description='Automated model hyperparameter tuning',
    schedule_interval='@monthly', # Run once a month
    start_date=datetime(2025, 1, 1),
    catchup=False,
    tags=['mvp', 'tuning'],
) as dag:

    PROJECT_ROOT = "/opt/airflow/project"
    
    # Environment variables
    env = {
        **os.environ,
        "PYTHONPATH": PROJECT_ROOT,
        "MLFLOW_TRACKING_URI": "http://mlflow:5000"
    }

    # Re-run the data pipeline to ensure we tune on the latest data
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

    # The Tuning Task
    tune = BashOperator(
        task_id='tune_model_hyperparameters',
        bash_command=f'cd {PROJECT_ROOT} && python training/src/tune.py --n-trials 50',
        env=env,
        execution_timeout=timedelta(minutes=120) # Allow time for optimization
    )

    ingest >> validate >> features >> tune
