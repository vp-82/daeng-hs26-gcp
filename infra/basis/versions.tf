terraform {
  required_version = ">= 1.9"
  required_providers {
    google = {
      source  = "hashicorp/google"
      version = ">= 6.0"
    }
    time = {
      source  = "hashicorp/time"
      version = ">= 0.11"
    }
  }
  # Der State liegt lokal in diesem Ordner (terraform.tfstate), getrennt von infra/pipeline.
}

provider "google" {
  project = var.project_id
  region  = var.region
  # Terraform arbeitet mit deinem gcloud-Login (Application Default Credentials). Diese zwei
  # Zeilen legen fest, dass Aufrufe und Quota auf dieses Projekt gehen und nicht auf das
  # Quota-Projekt deiner Anmeldung, also das Projekt aus Lektion 1.
  user_project_override = true
  billing_project       = var.project_id
}
