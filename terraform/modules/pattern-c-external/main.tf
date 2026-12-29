/**
 * Pattern C: External Interactions (MCP on Cloud Run)
 *
 * Deploys an MCP server to Cloud Run with:
 * - Authenticated access (no-allow-unauthenticated)
 * - VPC connector for internal networking
 * - Service account with appropriate roles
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

variable "service_name" {
  description = "Cloud Run service name for the MCP server"
  type        = string
  default     = "mcp-sharepoint"
}

variable "image_url" {
  description = "Container image URL for the MCP server"
  type        = string
}

variable "mcp_server_sa_email" {
  description = "Service account email for the MCP server"
  type        = string
}

variable "invoker_sa_emails" {
  description = "Service accounts allowed to invoke the MCP server"
  type        = list(string)
  default     = []
}

variable "labels" {
  description = "Standard FinOps labels applied to Cloud Run service template."
  type        = map(string)
  default     = {}
}

# --- Enable required APIs ---

resource "google_project_service" "run" {
  project = var.project_id
  service = "run.googleapis.com"

  disable_on_destroy = false
}

# --- Cloud Run Service ---

resource "google_cloud_run_v2_service" "mcp_server" {
  name     = var.service_name
  project  = var.project_id
  location = var.region
  ingress  = "INGRESS_TRAFFIC_INTERNAL_ONLY"

  template {
    service_account = var.mcp_server_sa_email
    labels          = var.labels

    containers {
      image = var.image_url

      ports {
        container_port = 8080
      }

      env {
        name  = "PORT"
        value = "8080"
      }

      resources {
        limits = {
          cpu    = "1"
          memory = "512Mi"
        }
      }
    }

    scaling {
      min_instance_count = 0
      max_instance_count = 5
    }
  }

  depends_on = [google_project_service.run]
}

# --- IAM: Allow invoker access ---

resource "google_cloud_run_v2_service_iam_member" "invokers" {
  for_each = toset(var.invoker_sa_emails)

  project  = var.project_id
  location = var.region
  name     = google_cloud_run_v2_service.mcp_server.name
  role     = "roles/run.invoker"
  member   = "serviceAccount:${each.value}"
}

# --- Cloud Armor: Rate Limiting ---

resource "google_compute_security_policy" "mcp_rate_limit" {
  name    = "${var.service_name}-rate-limit"
  project = var.project_id

  rule {
    action   = "throttle"
    priority = 1000
    match {
      versioned_expr = "SRC_IPS_V1"
      config {
        src_ip_ranges = ["*"]
      }
    }
    rate_limit_options {
      rate_limit_threshold {
        count        = 100
        interval_sec = 60
      }
      conform_action = "allow"
      exceed_action  = "deny(429)"
    }
    description = "Rate limit MCP server to 100 requests per minute per IP"
  }

  rule {
    action   = "allow"
    priority = 2147483647
    match {
      versioned_expr = "SRC_IPS_V1"
      config {
        src_ip_ranges = ["*"]
      }
    }
    description = "Default allow rule"
  }
}

# --- Outputs ---

output "service_url" {
  value = google_cloud_run_v2_service.mcp_server.uri
}

output "service_name" {
  value = google_cloud_run_v2_service.mcp_server.name
}
