output "artifact_registry" {
  description = "Adresse der Image-Ablage, Präfix für die Tags in Schritt 3."
  value       = "${var.region}-docker.pkg.dev/${var.project_id}/${google_artifact_registry_repository.images.repository_id}"
}

output "build_staging_dir" {
  description = "Ziel für --gcs-source-staging-dir in Schritt 3."
  value       = "gs://${google_storage_bucket.build_staging.name}/source"
}

output "airflow_sa" {
  value = google_service_account.airflow.email
}

output "airflow_uri" {
  description = "Adresse der Airflow-Oberfläche."
  value       = google_composer_environment.airflow.config[0].airflow_uri
}

output "dag_gcs_prefix" {
  description = "Ordner im Bucket, aus dem Airflow die DAGs liest."
  value       = google_composer_environment.airflow.config[0].dag_gcs_prefix
}
