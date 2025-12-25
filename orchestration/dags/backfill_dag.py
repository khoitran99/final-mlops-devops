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
}

with DAG(
    'aqi_backfill_pipeline',
    default_args=default_args,
    description='Manual trigger to backfill historical data',
    schedule_interval=None, # Manual trigger only
    start_date=datetime(2023, 1, 1),
    catchup=False,
    tags=['mvp', 'backfill'],
) as dag:

    PROJECT_ROOT = "/opt/airflow/project"
    
    # Environment variables
    env = {
        **os.environ,
        "PYTHONPATH": PROJECT_ROOT,
        "OPENAQ_API_KEY": os.environ.get("OPENAQ_API_KEY", "") 
    }

    # Run for 180 days (6 months) - Scaled Up
    backfill_task = BashOperator(
        task_id='backfill_6_months',
        bash_command=f'cd {PROJECT_ROOT} && python ingestion-validation/src/backfill_history.py --city "Hanoi" --days 180 --workers 1',
        env=env,
        execution_timeout=timedelta(minutes=480) # Allow 8 hours as requested
    )
    curate_task = BashOperator(
        task_id='curate_backfilled_data',
        bash_command=f'cd {PROJECT_ROOT} && python ingestion-validation/src/process_backfill.py',
        env=env,
        execution_timeout=timedelta(minutes=60)
    )

    backfill_task >> curate_task
