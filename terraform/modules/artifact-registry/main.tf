/**
 * Artifact Registry module: Container image repositories
 */

terraform {
  required_providers {
    google = {
      source  = "hashicorp/google"
      version = "~> 7.0"
    }
  }
}

variable "project_id" {
  description = "GCP project ID"
  type        = string
}

variable "region" {
  description = "GCP region"
  type        = string
  default     = "us-central1"
}

resource "google_artifact_registry_repository" "agents" {
  repository_id = "ai-agents"
  project       = var.project_id
  location      = var.region
  format        = "DOCKER"
  description   = "Container images for MCP servers, integrations, and agent services"

  cleanup_policy_dry_run = false
}

output "repository_id" {
  value = google_artifact_registry_repository.agents.repository_id
}

output "repository_url" {
  value = "${var.region}-docker.pkg.dev/${var.project_id}/${google_artifact_registry_repository.agents.repository_id}"
}
