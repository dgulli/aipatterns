/**
 * Secure Web Proxy module: Managed internet egress for Agent Engine
 *
 * Provides a cloud-native alternative to a self-managed proxy VM for
 * Agent Engine workloads that need internet access via PSC. SWP
 * auto-provisions Cloud NAT and provides URL-based egress policy.
 *
 * Agents use this by setting HTTP_PROXY / HTTPS_PROXY to the SWP IP.
 *
 * Note: SWP is not yet explicitly documented for Agent Engine PSC
 * interfaces — validate in non-prod before production use.
 */

terraform {
  required_providers {
    google = {
      source  = "hashicorp/google"
      version = "~> 7.0"
    }
  }
}

# --- Variables ---

variable "project_id" {
  description = "GCP project ID"
  type        = string
}

variable "region" {
  description = "GCP region for the Secure Web Proxy"
  type        = string
  default     = "us-central1"
}

variable "network_self_link" {
  description = "Self link of the VPC network"
  type        = string
}

variable "swp_subnet_cidr" {
  description = "CIDR range for the SWP subnet (regular subnet, not PSC)"
  type        = string
  default     = "10.0.2.0/28"
}

variable "allowed_egress_domains" {
  description = "Domains agents are allowed to reach via the proxy"
  type        = list(string)
  default = [
    "graph.microsoft.com",
    "login.microsoftonline.com",
  ]
}

# --- Enable required API ---

resource "google_project_service" "networksecurity" {
  project = var.project_id
  service = "networksecurity.googleapis.com"

  disable_on_destroy = false
}

# --- SWP Subnet ---

resource "google_compute_subnetwork" "swp" {
  name          = "swp-agent-egress-subnet"
  project       = var.project_id
  region        = var.region
  network       = var.network_self_link
  ip_cidr_range = var.swp_subnet_cidr
  purpose       = "PRIVATE"
}

# --- Gateway Security Policy ---

resource "google_network_security_gateway_security_policy" "agent_egress" {
  provider = google
  name     = "agent-egress-policy"
  project  = var.project_id
  location = var.region

  depends_on = [google_project_service.networksecurity]
}

# --- Policy Rules ---

# Allow rule: approved egress domains
resource "google_network_security_gateway_security_policy_rule" "allow_approved" {
  provider                = google
  name                    = "allow-approved-domains"
  project                 = var.project_id
  location                = var.region
  gateway_security_policy = google_network_security_gateway_security_policy.agent_egress.name
  enabled                 = true
  priority                = 100
  basic_profile           = "ALLOW"

  session_matcher = join(" || ", [
    for domain in var.allowed_egress_domains :
    "host() == '${domain}'"
  ])
}

# Default deny: block everything else
resource "google_network_security_gateway_security_policy_rule" "default_deny" {
  provider                = google
  name                    = "default-deny"
  project                 = var.project_id
  location                = var.region
  gateway_security_policy = google_network_security_gateway_security_policy.agent_egress.name
  enabled                 = true
  priority                = 1000
  basic_profile           = "DENY"
  session_matcher         = "true"
}

# --- Secure Web Proxy Instance ---

resource "google_network_services_gateway" "agent_egress" {
  name                                 = "agent-egress-swp"
  project                              = var.project_id
  location                             = var.region
  network                              = var.network_self_link
  subnetwork                           = google_compute_subnetwork.swp.self_link
  gateway_security_policy              = google_network_security_gateway_security_policy.agent_egress.id
  type                                 = "SECURE_WEB_GATEWAY"
  ports                                = [443]
  delete_swg_autogen_router_on_destroy = true

  depends_on = [
    google_network_security_gateway_security_policy_rule.allow_approved,
    google_network_security_gateway_security_policy_rule.default_deny,
  ]
}

# --- Outputs ---

output "swp_ip_address" {
  description = "SWP IP address — agents set HTTP_PROXY/HTTPS_PROXY to this"
  value       = google_network_services_gateway.agent_egress.addresses
}

output "swp_gateway_name" {
  description = "Secure Web Proxy gateway name"
  value       = google_network_services_gateway.agent_egress.name
}

output "policy_name" {
  description = "Gateway security policy name"
  value       = google_network_security_gateway_security_policy.agent_egress.name
}
