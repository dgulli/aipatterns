/**
 * Pattern B: Agent Engine deployment with PSC interface and DNS peering
 *
 * Enables APIs, configures PSC network attachment for Agent Engine,
 * and sets up DNS peering for private service discovery.
 *
 * Agent deployment itself is via Python SDK (scripts/deploy_agent.py)
 * as the deploy-from-source method is the official CI/CD approach.
 * This module provisions the surrounding infrastructure.
 */

terraform {
  required_providers {
    google = {
      source  = "hashicorp/google"
      version = "~> 7.0"
    }
    google-beta = {
      source  = "hashicorp/google-beta"
      version = "~> 7.0"
    }
  }
}

variable "project_id" {
  description = "GCP project ID"
  type        = string
}

variable "region" {
  description = "GCP region for Agent Engine deployment"
  type        = string
  default     = "us-central1"
}

variable "network_attachment_self_link" {
  description = "Self link of the network attachment for PSC interface"
  type        = string
}

variable "dns_domain" {
  description = "Private DNS domain for agent service discovery"
  type        = string
  default     = "agents.internal."
}

variable "host_project_id" {
  description = "VPC host project ID. Leave empty (default) for single-project deployments. When set (and different from project_id), cross-project compute.networkUser and dns.peer grants are added for the Vertex AI Service Agent on the host project."
  type        = string
  default     = ""

  validation {
    condition     = var.host_project_id == "" || can(regex("^[a-z][a-z0-9-]{4,28}[a-z0-9]$", var.host_project_id))
    error_message = "host_project_id must be empty or a valid GCP project ID (6-30 chars, lowercase letters/digits/hyphens)."
  }
}

locals {
  is_shared_vpc = var.host_project_id != "" && var.host_project_id != var.project_id
}

# --- Enable required APIs ---

resource "google_project_service" "aiplatform" {
  project = var.project_id
  service = "aiplatform.googleapis.com"

  disable_on_destroy = false
}

resource "google_project_service" "discoveryengine" {
  project = var.project_id
  service = "discoveryengine.googleapis.com"

  disable_on_destroy = false
}

resource "google_project_service" "storage" {
  project = var.project_id
  service = "storage.googleapis.com"

  disable_on_destroy = false
}

resource "google_project_service" "networksecurity" {
  project = var.project_id
  service = "networksecurity.googleapis.com"

  disable_on_destroy = false
}

resource "google_project_service" "certificatemanager" {
  project = var.project_id
  service = "certificatemanager.googleapis.com"

  disable_on_destroy = false
}

# --- Ensure the Vertex AI Service Agent exists ---
# Enabling aiplatform.googleapis.com does NOT synchronously create the service
# agent service-<project_number>@gcp-sa-aiplatform.iam.gserviceaccount.com —
# the agent is created lazily on first use. We explicitly trigger its creation
# so the IAM bindings below reference a real principal at apply time.
resource "google_project_service_identity" "aiplatform" {
  provider = google-beta
  project  = var.project_id
  service  = "aiplatform.googleapis.com"

  depends_on = [google_project_service.aiplatform]
}

# --- Grant Vertex AI Service Agent network access ---
# Required for PSC interface: the Vertex AI service agent needs
# compute.networkUser on the project to use the network attachment.

resource "google_project_iam_member" "vertex_ai_service_agent_network" {
  project = var.project_id
  role    = "roles/compute.networkUser"
  member  = google_project_service_identity.aiplatform.member
}

# Grant network attachment admin to Vertex AI service agent
resource "google_project_iam_member" "vertex_ai_service_agent_network_attachment" {
  project = var.project_id
  role    = "roles/compute.networkAdmin"
  member  = google_project_service_identity.aiplatform.member
}

# --- Grant DNS peer role to Vertex AI Service Agent ---
# Required for agents to resolve private DNS names via Cloud DNS peering.

resource "google_project_iam_member" "vertex_ai_service_agent_dns_peer" {
  project = var.project_id
  role    = "roles/dns.peer"
  member  = google_project_service_identity.aiplatform.member
}

# --- Grant Model Armor user to Vertex AI Service Agent ---
# Required for inline floor-settings sanitization of generateContent calls.

resource "google_project_iam_member" "vertex_ai_service_agent_modelarmor" {
  project = var.project_id
  role    = "roles/modelarmor.user"
  member  = google_project_service_identity.aiplatform.member
}

# --- Cross-project grants for Shared VPC ---
# Under Shared VPC, the VPC and DNS zone live in the host project, so
# the service-project Vertex AI Service Agent needs network/DNS access
# on the host project in ADDITION to the service-project grants above.
# Gated by count so single-project deployments are unaffected.

resource "google_project_iam_member" "vertex_ai_service_agent_network_host" {
  count   = local.is_shared_vpc ? 1 : 0
  project = var.host_project_id
  role    = "roles/compute.networkUser"
  member  = google_project_service_identity.aiplatform.member
}

resource "google_project_iam_member" "vertex_ai_service_agent_dns_peer_host" {
  count   = local.is_shared_vpc ? 1 : 0
  project = var.host_project_id
  role    = "roles/dns.peer"
  member  = google_project_service_identity.aiplatform.member
}

# --- Outputs ---

output "project_id" {
  description = "Project ID for agent deployments"
  value       = var.project_id
}

output "region" {
  description = "Region for agent deployments"
  value       = var.region
}

output "network_attachment_self_link" {
  description = "Network attachment for PSC interface config"
  value       = var.network_attachment_self_link
}

