terraform {
  required_version = ">= 1.9"
  required_providers {
    google = {
      source  = "hashicorp/google"
      version = ">= 6.0"
    }
  }
  # Der State liegt lokal in diesem Ordner (terraform.tfstate), getrennt von infra/basis.
}

provider "google" {
  project = var.project_id
  region  = var.region
  # Wie in infra/basis: Aufrufe und Quota gehen auf dieses Projekt und nicht auf das
  # Quota-Projekt deiner Anmeldung.
  user_project_override = true
  billing_project       = var.project_id
}
