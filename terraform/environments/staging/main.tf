/**
 * Staging environment root module
 *
 * Reference environment for deploying into an EXISTING VPC network
 * (either a VPC in the same project as Agent Engine, or a Shared VPC
 * host project). This is the production-shaped topology — unlike the
 * `dev` environment, staging does NOT create its own VPC.
 *
 * Target: us-central1, existing VPC passed via network_self_link
 */

terraform {
  required_version = ">= 1.5"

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

provider "google" {
  project = var.project_id
  region  = var.region
}

provider "google-beta" {
  project = var.project_id
  region  = var.region
}

# --- Foundational Modules ---

module "iam" {
  source     = "../../modules/iam"
  project_id = var.project_id
}

module "artifact_registry" {
  source     = "../../modules/artifact-registry"
  project_id = var.project_id
  region     = var.region
}

module "networking" {
  source               = "../../modules/networking"
  project_id           = var.project_id
  host_project_id      = local.effective_host_project_id
  region               = var.region
  network_self_link    = var.network_self_link
  subnet_ip_cidr_range = var.psc_subnet_cidr
}

module "cloud_dns" {
  source            = "../../modules/cloud-dns"
  project_id        = var.project_id
  host_project_id   = local.effective_host_project_id
  network_self_link = var.network_self_link
}

module "observability" {
  source     = "../../modules/observability"
  project_id = var.project_id
  region     = var.region
}

# --- Model Armor ---

module "model_armor" {
  source     = "../../modules/model-armor"
  project_id = var.project_id
  region     = var.model_armor_region
}

# --- VPC Service Controls ---
# Uncomment after configuring Access Context Manager at the org level.
# Required variables: project_number, access_policy_id, access_level_name,
# reasoning_engine_sa_email, and optionally host_project_id (for Shared VPC).
#
# module "vpc_sc" {
#   source                    = "../../modules/vpc-sc"
#   project_id                = var.project_id
#   project_number            = var.project_number
#   access_policy_id          = var.access_policy_id
#   access_level_name         = var.access_level_name
#   reasoning_engine_sa_email = var.reasoning_engine_sa_email
#   host_project_number       = var.project_number # set to host project number in Shared VPC
#   agent_identity_principals = var.agent_identity_principals
# }

# --- KMS (CMEK) ---
# Uncomment to enable customer-managed encryption keys.
#
# module "kms" {
#   source     = "../../modules/kms"
#   project_id = var.project_id
#   region     = var.region
# }

# --- Secure Web Proxy (Internet Egress for Agent Engine) ---
# Managed proxy for Agent Engine workloads that need internet access
# via PSC. Uncomment after validating SWP works with Agent Engine
# PSC interfaces in non-prod.
#
# module "secure_web_proxy" {
#   source            = "../../modules/secure-web-proxy"
#   project_id        = var.project_id
#   region            = var.region
#   network_self_link = var.network_self_link
# }

# --- Pattern C: External Interactions (MCP) ---
# Note: Requires container image to be built and pushed first.
# Uncomment after first image push to Artifact Registry.
#
# module "pattern_c_sharepoint" {
#   source              = "../../modules/pattern-c-external"
#   project_id          = var.project_id
#   region              = var.region
#   service_name        = "mcp-sharepoint"
#   image_url           = "${module.artifact_registry.repository_url}/mcp-sharepoint:latest"
#   mcp_server_sa_email = module.iam.mcp_server_sa_email
#   invoker_sa_emails   = [module.iam.agent_engine_sa_email]
# }

# --- FinOps Guardrails ---

module "finops_guardrails" {
  source     = "../../modules/finops-guardrails"
  project_id = var.project_id
  region     = var.region

  labels = {
    team          = "ai-platform"
    environment   = "staging"
    cost-center   = "cc-1001"
    business-unit = "engineering"
  }

  billing_account_id       = var.billing_account_id
  monthly_budget_amount    = 1000
  quota_notification_email = var.quota_notification_email
}

# --- Pattern B: Agent Engine ---

module "pattern_b" {
  source                       = "../../modules/pattern-b-agent-engine"
  project_id                   = var.project_id
  host_project_id              = local.effective_host_project_id
  region                       = var.region
  network_attachment_self_link = module.networking.network_attachment_self_link
}
