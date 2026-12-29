/**
 * Networking module: PSC subnet and network attachment for Agent Engine
 *
 * This module creates the subnet and network attachment required for
 * Private Service Connect interface with Vertex AI Agent Engine.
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
  description = "GCP region for networking resources"
  type        = string
  default     = "us-central1"
}

variable "network_self_link" {
  description = "Self link of the VPC network (from Shared VPC host project)"
  type        = string
}

variable "subnet_ip_cidr_range" {
  description = "IP CIDR range for the PSC subnet (minimum /28)"
  type        = string
  default     = "10.0.1.0/28"
}

variable "host_project_id" {
  description = "VPC host project ID. Leave empty (default) for single-project deployments. Set to the host project ID for Shared VPC; the PSC subnet and firewall will be created in the host project."
  type        = string
  default     = ""

  validation {
    # Empty string is REQUIRED — it is the default and the single-project signal.
    condition     = var.host_project_id == "" || can(regex("^[a-z][a-z0-9-]{4,28}[a-z0-9]$", var.host_project_id))
    error_message = "host_project_id must be empty or a valid GCP project ID (6-30 chars, lowercase letters/digits/hyphens)."
  }
}

locals {
  is_shared_vpc  = var.host_project_id != "" && var.host_project_id != var.project_id
  subnet_project = local.is_shared_vpc ? var.host_project_id : var.project_id
}

resource "google_project_service" "compute" {
  project = local.subnet_project
  service = "compute.googleapis.com"

  disable_on_destroy = false
}

resource "google_compute_subnetwork" "psc_agent_engine" {
  name          = "psc-agent-engine-subnet"
  project       = local.subnet_project
  region        = var.region
  network       = var.network_self_link
  ip_cidr_range = var.subnet_ip_cidr_range
  # PSC *interface* (consumer side, used by Agent Engine via a network
  # attachment) requires subnet purpose PRIVATE. PRIVATE_SERVICE_CONNECT is
  # only for producer-side subnets that publish PSC endpoints — not us.
  purpose = "PRIVATE"

  log_config {
    aggregation_interval = "INTERVAL_5_SEC"
    flow_sampling        = 0.5
  }

  depends_on = [google_project_service.compute]
}

# Network attachment stays in the SERVICE project under Shared VPC —
# it is a service-project-side construct that references a host-project
# subnet. See specs/010-shared-vpc-support/contracts/networking-module.md.
resource "google_compute_network_attachment" "agent_engine" {
  name                  = "agent-engine-network-attachment"
  project               = var.project_id
  region                = var.region
  connection_preference = "ACCEPT_MANUAL"
  subnetworks           = [google_compute_subnetwork.psc_agent_engine.self_link]

  depends_on = [google_project_service.compute]
}

variable "psc_allowed_source_ranges" {
  description = "Source IP ranges allowed to communicate with PSC subnet (on-prem, compute)"
  type        = list(string)
  default     = ["10.0.0.0/8"]
}

resource "google_compute_firewall" "allow_psc_agent_engine" {
  name    = "allow-psc-agent-engine"
  project = local.subnet_project
  network = var.network_self_link

  allow {
    protocol = "tcp"
    ports    = ["0-65535"]
  }

  allow {
    protocol = "udp"
    ports    = ["0-65535"]
  }

  allow {
    protocol = "icmp"
  }

  source_ranges = var.psc_allowed_source_ranges

  target_tags = ["psc-agent-engine"]

  description = "Allow compute and on-prem endpoints to communicate with PSC Agent Engine interfaces"

  depends_on = [google_project_service.compute]
}

output "network_attachment_id" {
  description = "Network attachment ID for Agent Engine PSC interface"
  value       = google_compute_network_attachment.agent_engine.id
}

output "network_attachment_self_link" {
  description = "Network attachment self link"
  value       = google_compute_network_attachment.agent_engine.self_link
}

output "psc_subnet_self_link" {
  description = "PSC subnet self link"
  value       = google_compute_subnetwork.psc_agent_engine.self_link
}
