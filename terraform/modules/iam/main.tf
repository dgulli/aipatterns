/**
 * IAM module: Service accounts and role bindings
 *
 * Creates service accounts for Cloud Run (MCP servers) and CI pipeline
 * operations. Grants least-privilege roles.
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

# --- API Enablement ---

resource "google_project_service" "agent_registry" {
  project                    = var.project_id
  service                    = "agentregistry.googleapis.com"
  disable_on_destroy         = false
  disable_dependent_services = false
}

# --- Service Accounts ---

resource "google_service_account" "mcp_server" {
  account_id   = "mcp-server-sa"
  display_name = "MCP Server (Cloud Run) Service Account"
  project      = var.project_id
}

resource "google_service_account" "ci_pipeline" {
  account_id   = "ci-pipeline-sa"
  display_name = "CI Pipeline Service Account"
  project      = var.project_id
}

# --- MCP Server SA Roles ---

resource "google_project_iam_member" "mcp_server_run_invoker" {
  project = var.project_id
  role    = "roles/run.invoker"
  member  = "serviceAccount:${google_service_account.mcp_server.email}"
}

# --- CI Pipeline SA Roles ---

resource "google_project_iam_member" "ci_ai_user" {
  project = var.project_id
  role    = "roles/aiplatform.user"
  member  = "serviceAccount:${google_service_account.ci_pipeline.email}"
}

resource "google_project_iam_member" "ci_discovery_admin" {
  project = var.project_id
  role    = "roles/discoveryengine.admin"
  member  = "serviceAccount:${google_service_account.ci_pipeline.email}"
}

resource "google_project_iam_member" "ci_model_armor_user" {
  project = var.project_id
  role    = "roles/modelarmor.user"
  member  = "serviceAccount:${google_service_account.ci_pipeline.email}"
}

resource "google_project_iam_member" "ci_run_admin" {
  project = var.project_id
  role    = "roles/run.admin"
  member  = "serviceAccount:${google_service_account.ci_pipeline.email}"
}

resource "google_project_iam_member" "ci_agent_registry_admin" {
  project = var.project_id
  role    = "roles/agentregistry.admin"
  member  = "serviceAccount:${google_service_account.ci_pipeline.email}"
}

resource "google_project_iam_member" "ci_cloudquotas_admin" {
  project = var.project_id
  role    = "roles/cloudquotas.admin"
  member  = "serviceAccount:${google_service_account.ci_pipeline.email}"
}

# --- Agent Identity SA Roles (Google-managed SA for Agent Runtime) ---

data "google_project" "project" {
  project_id = var.project_id
}

resource "google_project_iam_member" "agent_identity_traces_writer" {
  project = var.project_id
  role    = "roles/telemetry.tracesWriter"
  member  = "serviceAccount:service-${data.google_project.project.number}@gcp-sa-aiplatform-re.iam.gserviceaccount.com"
}

resource "google_project_iam_member" "agent_identity_log_writer" {
  project = var.project_id
  role    = "roles/logging.logWriter"
  member  = "serviceAccount:service-${data.google_project.project.number}@gcp-sa-aiplatform-re.iam.gserviceaccount.com"
}

resource "google_project_iam_member" "agent_identity_metric_writer" {
  project = var.project_id
  role    = "roles/monitoring.metricWriter"
  member  = "serviceAccount:service-${data.google_project.project.number}@gcp-sa-aiplatform-re.iam.gserviceaccount.com"
}

# --- Outputs ---

output "mcp_server_sa_email" {
  description = "Email of the MCP server Cloud Run service account"
  value       = google_service_account.mcp_server.email
}

output "ci_pipeline_sa_email" {
  description = "Email of the CI pipeline service account"
  value       = google_service_account.ci_pipeline.email
}
