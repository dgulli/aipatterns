/**
 * Sandbox environment root module
 *
 * Simpler than dev/staging: no VPC-SC, no KMS, no Shared VPC, no Secure Web Proxy.
 * Single-project mode only. Designed for non-regulated demos, prototyping, and the
 * Agent Identity + Agent Gateway reference pattern.
 *
 * Agent Identity: identity_type = AGENT_IDENTITY is a Python SDK deploy-time flag
 * set in scripts/deploy_agent.py.
 *
 * Agent Gateway: GA since June 2026, managed declaratively via
 * terraform/modules/agent-gateway (gated by var.enable_agent_gateway = false).
 *
 * INTENTIONALLY EXCLUDED vs. dev/staging:
 *   - vpc-sc: simplified non-regulated sandbox (Note: Agent Gateway now supports
 *     VPC-SC via VPC connectivity templates as of September 2026)
 *   - kms: CMEK not required for sandbox prototyping
 *   - secure-web-proxy: Agent Gateway handles governed egress
 *   - cloud-dns: not required for single-project sandbox prototyping
 *   - host_project_id / Shared VPC: single-project pattern only
 */

provider "google" {
  project = var.project_id
  region  = var.region
}

provider "google-beta" {
  project = var.project_id
  region  = var.region
}

# --- VPC Network ---
# Sandbox creates its own VPC (single-project mode, no Shared VPC host project).

resource "google_project_service" "compute" {
  project            = var.project_id
  service            = "compute.googleapis.com"
  disable_on_destroy = false
}

resource "google_compute_network" "main" {
  name                    = var.network_name
  project                 = var.project_id
  auto_create_subnetworks = false

  depends_on = [google_project_service.compute]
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
  source            = "../../modules/networking"
  project_id        = var.project_id
  region            = var.region
  network_self_link = google_compute_network.main.self_link
  # host_project_id intentionally omitted: single-project mode
}

module "observability" {
  source     = "../../modules/observability"
  project_id = var.project_id
  region     = var.region
}

# --- Security ---

module "model_armor" {
  source     = "../../modules/model-armor"
  project_id = var.project_id
  region     = var.model_armor_region
}

# --- Agent Runtime (Pattern B) ---

module "pattern_b" {
  source                       = "../../modules/pattern-b-agent-engine"
  project_id                   = var.project_id
  region                       = var.region
  network_attachment_self_link = module.networking.network_attachment_self_link
}

# --- Agent Gateway APIs (GA) ---
# APIs must be enabled regardless of gateway deployment state.

resource "google_project_service" "networkservices" {
  project                    = var.project_id
  service                    = "networkservices.googleapis.com"
  disable_on_destroy         = false
  disable_dependent_services = false
}

resource "google_project_service" "networksecurity" {
  project                    = var.project_id
  service                    = "networksecurity.googleapis.com"
  disable_on_destroy         = false
  disable_dependent_services = false
}

# --- Agent Gateway IAM ---

data "google_project" "project" {
  project_id = var.project_id
}

# Look up the CI pipeline SA created by the IAM module.
data "google_service_account" "ci_pipeline" {
  account_id = "ci-pipeline-sa"
  project    = var.project_id

  depends_on = [module.iam]
}

# Custom role granting the CI SA the fine-grained permissions needed to manage
# Agent Gateway, authz extensions, and authz policies.
resource "google_project_iam_custom_role" "agent_gateway_deployer" {
  role_id     = "agentGatewayDeployer"
  title       = "Agent Gateway Deployer"
  description = "Fine-grained permissions for deploying Agent Gateway resources."
  project     = var.project_id

  permissions = [
    "networkservices.agentGateways.create",
    "networkservices.agentGateways.delete",
    "networkservices.agentGateways.get",
    "networkservices.agentGateways.list",
    "networkservices.agentGateways.update",
    "networkservices.agentGateways.use",
    "networksecurity.authzPolicies.create",
    "networksecurity.authzPolicies.delete",
    "networksecurity.authzPolicies.get",
    "networksecurity.authzPolicies.list",
    "networksecurity.authzPolicies.update",
    "networkservices.authzExtensions.create",
    "networkservices.authzExtensions.delete",
    "networkservices.authzExtensions.get",
    "networkservices.authzExtensions.list",
    "networkservices.authzExtensions.update",
    "networkservices.authzExtensions.use",
    "networksecurity.operations.get",
    "networkservices.operations.get",
    "compute.networkAttachments.list",
    "compute.regions.list",
    "modelarmor.templates.list",
  ]
}

resource "google_project_iam_member" "ci_agent_gateway_deployer" {
  project = var.project_id
  role    = google_project_iam_custom_role.agent_gateway_deployer.id
  member  = "serviceAccount:${data.google_service_account.ci_pipeline.email}"
}

# --- Agent Gateway (GA — Declarative Terraform Module) ---
# Enabled when var.enable_agent_gateway = true.
# Deployed in var.model_armor_region so the gateway and Model Armor template
# share the same region. Uses name_prefix "sandbox-tf" so it does not collide
# with the optional CLI fallback script (scripts/agent-gateway/deploy.sh).

module "agent_gateway" {
  count                        = var.enable_agent_gateway ? 1 : 0
  source                       = "../../modules/agent-gateway"
  project_id                   = var.project_id
  region                       = var.model_armor_region
  name_prefix                  = "sandbox-tf"
  registries                   = length(var.agent_gateway_registries) > 0 ? var.agent_gateway_registries : ["//agentregistry.googleapis.com/projects/${var.project_id}/locations/${var.model_armor_region}"]
  network_attachment_self_link = var.agent_gateway_network_attachment_self_link
  enable_model_armor           = true
  model_armor_template_name    = module.model_armor.template_name
  iap_dry_run                  = true
}
