/**
 * Cloud DNS module: Private zone and DNS peering for Agent Engine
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

variable "network_self_link" {
  description = "VPC network self link for DNS visibility"
  type        = string
}

variable "dns_zone_name" {
  description = "Name for the private DNS zone"
  type        = string
  default     = "agent-engine-internal"
}

variable "dns_domain" {
  description = "DNS domain for internal service discovery"
  type        = string
  default     = "agents.internal."
}

variable "host_project_id" {
  description = "VPC host project ID. Leave empty (default) for single-project deployments. Set to the host project ID for Shared VPC; the private DNS zone will be created in the host project so all service projects can peer to it."
  type        = string
  default     = ""

  validation {
    condition     = var.host_project_id == "" || can(regex("^[a-z][a-z0-9-]{4,28}[a-z0-9]$", var.host_project_id))
    error_message = "host_project_id must be empty or a valid GCP project ID (6-30 chars, lowercase letters/digits/hyphens)."
  }
}

locals {
  is_shared_vpc = var.host_project_id != "" && var.host_project_id != var.project_id
  zone_project  = local.is_shared_vpc ? var.host_project_id : var.project_id
}

resource "google_project_service" "dns" {
  project = local.zone_project
  service = "dns.googleapis.com"

  disable_on_destroy = false
}

resource "google_dns_managed_zone" "agent_internal" {
  name        = var.dns_zone_name
  project     = local.zone_project
  dns_name    = var.dns_domain
  description = "Private DNS zone for Agent Engine service discovery"
  visibility  = "private"

  private_visibility_config {
    networks {
      network_url = var.network_self_link
    }
  }

  depends_on = [google_project_service.dns]
}

output "dns_zone_name" {
  value = google_dns_managed_zone.agent_internal.name
}

output "dns_domain" {
  value = google_dns_managed_zone.agent_internal.dns_name
}
