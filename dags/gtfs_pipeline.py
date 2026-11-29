"""GTFS-Pipeline in Airflow: zuerst ingest-gtfs, dann transform-gtfs.

Beide Tasks starten einen Cloud-Run-Job, warten auf das Ende der Execution und scheitern,
wenn die Execution scheitert. Die Qualitätsschranke sind die dbt-Tests in transform-gtfs:
Scheitert ein Test, scheitert der Job und damit der Task.
"""

import os

import pendulum
from airflow.providers.google.cloud.operators.cloud_run import CloudRunExecuteJobOperator
from airflow.sdk import DAG

# Managed Airflow setzt GCP_PROJECT auf das Projekt der Umgebung. So steht keine Projekt-ID
# in dieser Datei, und sie läuft in jedem Projekt unverändert.
PROJECT_ID = os.environ["GCP_PROJECT"]
# Region der Cloud-Run-Jobs.
REGION = "europe-west6"

with DAG(
    dag_id="gtfs_pipeline",
    # Montag und Donnerstag um 11:30 Schweizer Zeit. Die Zeitzone kommt aus start_date.
    schedule="30 11 * * 1,4",
    start_date=pendulum.datetime(2026, 11, 1, tz="Europe/Zurich"),
    # Kein Nachholen aller Termine seit start_date. Den letzten verpassten Termin holt
    # Airflow trotzdem einmal nach, sobald die DAG zum ersten Mal erscheint.
    catchup=False,
    max_active_runs=1,
    # Ein gescheiterter Task wird nicht wiederholt, wie bei den Jobs selbst (max_retries 0).
    # Ohne diese Zeile wiederholt Managed Airflow jeden Task zweimal im Abstand von fünf Minuten.
    default_args={"retries": 0},
    tags=["daeng", "lektion5"],
) as dag:
    ingest = CloudRunExecuteJobOperator(
        task_id="ingest",
        project_id=PROJECT_ID,
        region=REGION,
        job_name="ingest-gtfs",
        deferrable=False,
        # Ohne Wert wartet der Operator unbegrenzt. Der Job hat 30 Minuten, dazu fünf Reserve.
        timeout_seconds=35 * 60,
    )

    transform = CloudRunExecuteJobOperator(
        task_id="transform",
        project_id=PROJECT_ID,
        region=REGION,
        job_name="transform-gtfs",
        deferrable=False,
        # Der Job hat 20 Minuten, dazu fünf Reserve.
        timeout_seconds=25 * 60,
    )

    ingest >> transform
