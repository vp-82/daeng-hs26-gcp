# infra/basis: was zuerst da sein muss und lange braucht.
# APIs, Ablage für Images, Build-Recht, zwei Buckets und die Airflow-Umgebung.

data "google_project" "this" {
  project_id = var.project_id
}

locals {
  apis = [
    "artifactregistry.googleapis.com",
    "bigquery.googleapis.com",
    "cloudbuild.googleapis.com",
    "composer.googleapis.com",
    "compute.googleapis.com",
    "iam.googleapis.com",
    "logging.googleapis.com",
    "run.googleapis.com",
    "storage.googleapis.com",
  ]
  compute_sa = "${data.google_project.this.number}-compute@developer.gserviceaccount.com"
}

resource "google_project_service" "apis" {
  for_each = toset(local.apis)
  service  = each.value
  # Die APIs bleiben beim destroy eingeschaltet. Eine eingeschaltete API kostet nichts, und
  # das Abschalten scheitert oft an Abhängigkeiten zwischen den APIs.
  disable_on_destroy = false
}

# Das Compute-Standardkonto entsteht erst einige Sekunden nach dem Einschalten der
# Compute-API. Ohne diese Pause findet die Rollenvergabe weiter unten das Konto nicht.
resource "time_sleep" "after_apis" {
  depends_on      = [google_project_service.apis]
  create_duration = "60s"
}

# Ablage für die zwei Images. Die Images selbst baut Cloud Build, nicht Terraform.
resource "google_artifact_registry_repository" "images" {
  repository_id = "daeng"
  location      = var.region
  format        = "DOCKER"
  depends_on    = [google_project_service.apis]
}

# Cloud Build baut mit dem Compute-Standardkonto. In der Organisation zhaw.ch hat dieses
# Konto von sich aus keine Rechte, darum bekommt es wie in Lektion 1 die Rolle run.builder.
resource "google_project_iam_member" "compute_sa_run_builder" {
  project    = var.project_id
  role       = "roles/run.builder"
  member     = "serviceAccount:${local.compute_sa}"
  depends_on = [time_sleep.after_apis]
}

# Cloud Build legt hier die Quell-Archive ab (--gcs-source-staging-dir). So liegen sie in
# europe-west6 und gehören Terraform. Ohne diesen Bucket legt gcloud selbst einen in den USA an.
resource "google_storage_bucket" "build_staging" {
  name                        = "${var.project_id}-build-staging"
  location                    = var.region
  uniform_bucket_level_access = true
  force_destroy               = true
  depends_on                  = [google_project_service.apis]
}

resource "google_service_account" "airflow" {
  account_id   = "airflow-sa"
  display_name = "Managed Airflow environment"
  depends_on   = [google_project_service.apis]
}

resource "google_project_iam_member" "airflow_worker" {
  project = var.project_id
  role    = "roles/composer.worker"
  member  = "serviceAccount:${google_service_account.airflow.email}"
}

# Bucket der Airflow-Umgebung für DAGs und Logs. Er gehört Terraform und darf mit Inhalt
# zerstört werden. Den Bucket, den Airflow sonst selbst anlegt, löscht ein destroy nicht.
resource "google_storage_bucket" "composer" {
  name                        = "${var.project_id}-composer"
  location                    = var.region
  uniform_bucket_level_access = true
  force_destroy               = true
  depends_on                  = [google_project_service.apis]
}

# Das Anlegen dauert rund 25 Minuten. Ab dann kostet die Umgebung, bis sie zerstört ist.
resource "google_composer_environment" "airflow" {
  name   = "daeng-airflow"
  region = var.region

  storage_config {
    bucket = google_storage_bucket.composer.name
  }

  config {
    environment_size = "ENVIRONMENT_SIZE_SMALL"
    software_config {
      image_version = var.image_version
    }
    node_config {
      service_account = google_service_account.airflow.email
    }
  }

  depends_on = [google_project_iam_member.airflow_worker, time_sleep.after_apis]
}
