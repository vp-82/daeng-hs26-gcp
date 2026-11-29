# infra/pipeline: was die Pipeline aus Lektion 1 und 2 braucht.
# Bucket, Datasets, zwei Service-Accounts mit ihren Rollen, zwei Jobs und die Rechte, mit
# denen Airflow die Jobs startet.

locals {
  registry = "${var.region}-docker.pkg.dev/${var.project_id}/daeng"
  # airflow-sa entsteht in infra/basis. Hier steht nur seine Adresse.
  airflow  = "serviceAccount:airflow-sa@${var.project_id}.iam.gserviceaccount.com"
  datasets = ["raw", "staging", "intermediate", "marts"]
}

# Landezone für die Dateien des Fahrplans, wie in Lektion 1.
resource "google_storage_bucket" "raw" {
  name                        = "${var.project_id}-raw"
  location                    = var.region
  uniform_bucket_level_access = true
  # Der Bucket darf mit Inhalt zerstört werden. In einem produktiven Projekt stünde hier false.
  force_destroy = true
}

# Terraform legt die vier Datasets an. Die Tabellen darin legen der Ingest-Job und dbt an.
resource "google_bigquery_dataset" "ds" {
  for_each   = toset(local.datasets)
  dataset_id = each.value
  location   = var.region
  # Ohne diese Zeile scheitert ein destroy, sobald das Dataset Tabellen enthält.
  delete_contents_on_destroy = true
}

resource "google_service_account" "ingest" {
  account_id   = "ingest-sa"
  display_name = "Cloud Run job ingest-gtfs"
}

resource "google_service_account" "transform" {
  account_id   = "transform-sa"
  display_name = "Cloud Run job transform-gtfs"
}

# Dieselben Rollen wie in Lektion 1 und 2.
resource "google_project_iam_member" "ingest" {
  for_each = toset(["roles/bigquery.dataEditor", "roles/bigquery.jobUser"])
  project  = var.project_id
  role     = each.value
  member   = "serviceAccount:${google_service_account.ingest.email}"
}

resource "google_storage_bucket_iam_member" "ingest_raw" {
  bucket = google_storage_bucket.raw.name
  role   = "roles/storage.objectAdmin"
  member = "serviceAccount:${google_service_account.ingest.email}"
}

resource "google_project_iam_member" "transform" {
  for_each = toset(["roles/bigquery.dataEditor", "roles/bigquery.jobUser"])
  project  = var.project_id
  role     = each.value
  member   = "serviceAccount:${google_service_account.transform.email}"
}

resource "google_cloud_run_v2_job" "ingest" {
  name     = "ingest-gtfs"
  location = var.region
  # Der Job darf zerstört werden. Der Standard ist true, dann verweigert Terraform das destroy.
  deletion_protection = false

  template {
    template {
      service_account = google_service_account.ingest.email
      timeout         = "1800s"
      max_retries     = 0
      containers {
        image = "${local.registry}/ingest:${var.image_tag}"
        resources {
          limits = { memory = "2Gi", cpu = "1" }
        }
      }
    }
  }

  # gcloud schreibt seinen Namen und seine Version auf jeden Job, den es ändert. Diese zwei
  # Felder sind keine Abweichung, die jemand beheben muss, darum ignoriert Terraform sie.
  lifecycle {
    ignore_changes = [client, client_version]
  }
}

resource "google_cloud_run_v2_job" "transform" {
  name                = "transform-gtfs"
  location            = var.region
  deletion_protection = false

  template {
    template {
      service_account = google_service_account.transform.email
      timeout         = "1200s"
      max_retries     = 0
      containers {
        image = "${local.registry}/transform:${var.image_tag}"
        resources {
          limits = { memory = "1Gi", cpu = "1" }
        }
        env {
          name  = "DBT_PROJECT"
          value = var.project_id
        }
      }
    }
  }

  lifecycle {
    ignore_changes = [client, client_version]
  }
}

# airflow-sa startet die zwei Jobs (run.invoker auf jedem Job) und liest, wie die
# Executions ausgegangen sind (run.viewer auf dem Projekt).
resource "google_cloud_run_v2_job_iam_member" "airflow_invoker" {
  for_each = {
    ingest    = google_cloud_run_v2_job.ingest.name
    transform = google_cloud_run_v2_job.transform.name
  }
  location = var.region
  name     = each.value
  role     = "roles/run.invoker"
  member   = local.airflow
}

resource "google_project_iam_member" "airflow_run_viewer" {
  project = var.project_id
  role    = "roles/run.viewer"
  member  = local.airflow
}
