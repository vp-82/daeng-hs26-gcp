# dags: die Pipeline in Airflow

DAG `gtfs_pipeline` (`gtfs_pipeline.py`): startet den Job `ingest-gtfs` und danach den Job `transform-gtfs`. Scheitert ein Job, scheitert der Task und damit der Lauf. Die Qualitätsschranke sind die dbt-Tests im Job `transform-gtfs`.
Zeitplan: Montag und Donnerstag um 11:30 (Europe/Zurich), wie der Scheduler-Job aus Lektion 2.
Die Datei enthält keine Projekt-ID. Managed Airflow setzt `GCP_PROJECT` auf das Projekt der Umgebung.

Ausrollen: `gcloud composer environments storage dags import --environment=daeng-airflow --location=europe-west6 --source=dags/gtfs_pipeline.py`
Nach rund drei Minuten zeigt Airflow die DAG und startet von selbst einen Lauf für den letzten verpassten Termin.
Von Hand starten: `gcloud composer environments run daeng-airflow --location=europe-west6 dags trigger -- gtfs_pipeline`
