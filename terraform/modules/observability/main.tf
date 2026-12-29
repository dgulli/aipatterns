/**
 * Observability module: Cloud Logging and monitoring configuration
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

# --- API Enablement ---

resource "google_project_service" "telemetry" {
  project                    = var.project_id
  service                    = "telemetry.googleapis.com"
  disable_on_destroy         = false
  disable_dependent_services = false
}

resource "google_project_service" "cloudtrace" {
  project                    = var.project_id
  service                    = "cloudtrace.googleapis.com"
  disable_on_destroy         = false
  disable_dependent_services = false
}

resource "google_project_service" "monitoring" {
  project                    = var.project_id
  service                    = "monitoring.googleapis.com"
  disable_on_destroy         = false
  disable_dependent_services = false
}

# --- Cloud Logging ---

resource "google_logging_project_sink" "agent_logs" {
  name                   = "agent-engine-logs"
  project                = var.project_id
  destination            = "logging.googleapis.com/projects/${var.project_id}/locations/${var.region}/buckets/agent-logs"
  filter                 = "resource.type=\"aiplatform.googleapis.com/ReasoningEngine\" OR resource.type=\"cloud_run_revision\""
  unique_writer_identity = true

  depends_on = [google_logging_project_bucket_config.agent_logs]
}

resource "google_logging_project_bucket_config" "agent_logs" {
  project        = var.project_id
  location       = var.region
  bucket_id      = "agent-logs"
  retention_days = 30
}

resource "google_logging_project_sink" "security_audit_logs" {
  name                   = "security-audit-logs"
  project                = var.project_id
  destination            = "logging.googleapis.com/projects/${var.project_id}/locations/${var.region}/buckets/agent-logs"
  filter                 = "protoPayload.methodName:(\"CreateReasoningEngine\" OR \"DeleteReasoningEngine\" OR \"SetIamPolicy\" OR \"CreateServiceAccount\")"
  unique_writer_identity = true

  depends_on = [google_logging_project_bucket_config.agent_logs]
}

resource "google_logging_project_sink" "agent_gateway_logs" {
  name                   = "agent-gateway-logs"
  project                = var.project_id
  destination            = "logging.googleapis.com/projects/${var.project_id}/locations/${var.region}/buckets/agent-logs"
  filter                 = "resource.type=\"networkservices.googleapis.com/Gateway\""
  unique_writer_identity = true

  depends_on = [google_logging_project_bucket_config.agent_logs]
}

output "log_sink_name" {
  value = google_logging_project_sink.agent_logs.name
}

output "security_audit_log_sink_name" {
  value = google_logging_project_sink.security_audit_logs.name
}

output "log_bucket_id" {
  value = google_logging_project_bucket_config.agent_logs.bucket_id
}
