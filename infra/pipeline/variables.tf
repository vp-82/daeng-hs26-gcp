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

variable "image_tag" {
  type        = string
  default     = "v1"
  description = "Tag der zwei Images aus Schritt 3. Terraform kennt nur den Tag, nicht den Inhalt des Images."
}
