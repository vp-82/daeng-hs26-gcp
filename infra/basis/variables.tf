variable "project_id" {
  type        = string
  description = "Projekt von Lektion 5. Die ID muss -l5- enthalten, damit infra/ nie das Projekt aus Lektion 1 bis 4 trifft."
  validation {
    condition     = strcontains(var.project_id, "-l5-")
    error_message = "project_id muss -l5- enthalten (Schutz gegen falsches Projekt)."
  }
}

variable "region" {
  type    = string
  default = "europe-west6"
}

variable "image_version" {
  type        = string
  default     = "composer-3-airflow-3.3.1-build.10"
  description = "Image von Managed Airflow: Gen 3 mit Airflow 3. Getestet am 29.11.2026 in europe-west6."
}
