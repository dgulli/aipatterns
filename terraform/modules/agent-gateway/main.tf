/**
 * Agent Gateway module (GA — Gemini Enterprise Agent Platform)
 *
 * Declaratively provisions:
 * - Client-to-Agent (ingress) and Agent-to-Anywhere (egress) Agent Gateways
 * - Optional private VPC egress connectivity + DNS peering on the egress gateway
 *   (requires a network attachment with connection_preference = ACCEPT_AUTOMATIC;
 *   note that VPC-SC enforcement additionally requires configuring an agent
 *   connectivity template with vpcEgress: ALL_TRAFFIC)
 * - IAP request authorization extension & policy (SPIFFE Agent Identity)
 * - Optional Model Armor content inspection extension & policy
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
  description = "GCP region for Agent Gateway (must match Model Armor template and Agent Runtime region; defaults to us-central1)"
  type        = string
  default     = "us-central1"
}

variable "name_prefix" {
  description = "Prefix for Agent Gateway and authorization resource names"
  type        = string
  default     = "ai-platform"
}

variable "registries" {
  description = "Optional list of Agent Registry resource names in format //agentregistry.googleapis.com/projects/{project}/locations/{location} (up to one global and one regional)"
  type        = list(string)
  default     = []
}

variable "network_attachment_self_link" {
  description = "Optional PSC network attachment self-link (must use connection_preference = ACCEPT_AUTOMATIC; do not reuse Agent Engine's ACCEPT_MANUAL attachment)"
  type        = string
  default     = ""
}

variable "dns_peering_domain" {
  description = "Optional private DNS domain for VPC connectivity (e.g. agents.internal.)"
  type        = string
  default     = ""
}

variable "dns_target_project" {
  description = "Optional VPC host project ID for DNS peering"
  type        = string
  default     = ""
}

variable "dns_target_network" {
  description = "Optional full VPC network resource path for DNS peering (projects/{project}/global/networks/{network})"
  type        = string
  default     = ""
}

variable "iap_dry_run" {
  description = "Run IAP SPIFFE identity enforcement in DRY_RUN audit mode before switching to enforced mode"
  type        = bool
  default     = true
}

variable "enable_model_armor" {
  description = "Enable Model Armor content authorization extension and policy on the gateways (requires model_armor_template_name in the same region)"
  type        = bool
  default     = false
}

variable "model_armor_template_name" {
  description = "Full Model Armor template resource name in the same region (used when enable_model_armor = true)"
  type        = string
  default     = ""
}

# --- API Enablement ---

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

resource "google_project_service" "iap" {
  project                    = var.project_id
  service                    = "iap.googleapis.com"
  disable_on_destroy         = false
  disable_dependent_services = false
}

resource "google_project_service" "aiplatform" {
  project                    = var.project_id
  service                    = "aiplatform.googleapis.com"
  disable_on_destroy         = false
  disable_dependent_services = false
}

# --- Agent Gateways (Ingress + Egress) ---

resource "google_network_services_agent_gateway" "ingress" {
  project    = var.project_id
  location   = var.region
  name       = "${var.name_prefix}-ingress-gateway"
  registries = var.registries

  google_managed {
    governed_access_path = "CLIENT_TO_AGENT"
  }

  depends_on = [google_project_service.networkservices]
}

resource "google_network_services_agent_gateway" "egress" {
  project    = var.project_id
  location   = var.region
  name       = "${var.name_prefix}-egress-gateway"
  registries = var.registries

  google_managed {
    governed_access_path = "AGENT_TO_ANYWHERE"
  }

  dynamic "network_config" {
    for_each = var.network_attachment_self_link != "" ? [1] : []
    content {
      egress {
        network_attachment = var.network_attachment_self_link
      }

      dynamic "dns_peering_config" {
        for_each = var.dns_peering_domain != "" && var.dns_target_project != "" && var.dns_target_network != "" ? [1] : []
        content {
          domains        = [var.dns_peering_domain]
          target_project = var.dns_target_project
          target_network = var.dns_target_network
        }
      }
    }
  }

  depends_on = [google_project_service.networkservices]
}

# --- IAP Request Authorization (SPIFFE Agent Identity) ---

resource "google_network_services_authz_extension" "iap_request" {
  project   = var.project_id
  location  = var.region
  name      = "${var.name_prefix}-iap-request-authz-ext"
  service   = "iap.googleapis.com"
  timeout   = "1s"
  fail_open = false

  metadata = merge(
    {
      iapPolicyVersion = "V2"
    },
    var.iap_dry_run ? { iamEnforcementMode = "DRY_RUN" } : {},
  )

  depends_on = [
    google_project_service.networkservices,
    google_project_service.iap,
  ]
}

resource "google_network_security_authz_policy" "iap_request" {
  project        = var.project_id
  location       = var.region
  name           = "${var.name_prefix}-iap-request-authz-policy"
  policy_profile = "REQUEST_AUTHZ"
  action         = "CUSTOM"

  target {
    resources = [
      google_network_services_agent_gateway.egress.id,
    ]
  }

  custom_provider {
    authz_extension {
      resources = [
        google_network_services_authz_extension.iap_request.id,
      ]
    }
  }

  depends_on = [google_project_service.networksecurity]
}

# --- Gateway Service Account IAM for Model Armor Callouts ---
# The Service Extensions service agent (service-PROJECT_NUMBER@gcp-sa-dep) is
# provisioned lazily when the first Agent Gateway / AuthzExtension is created.
# Depend on the gateway + IAP extension so the service agent exists first.

data "google_project" "current" {
  project_id = var.project_id
}

resource "google_project_iam_member" "gateway_sa_model_armor_callout_user" {
  count   = var.enable_model_armor ? 1 : 0
  project = var.project_id
  role    = "roles/modelarmor.calloutUser"
  member  = "serviceAccount:service-${data.google_project.current.number}@gcp-sa-dep.iam.gserviceaccount.com"

  depends_on = [
    google_network_services_agent_gateway.ingress,
    google_network_services_authz_extension.iap_request,
  ]
}

resource "google_project_iam_member" "gateway_sa_service_usage_consumer" {
  count   = var.enable_model_armor ? 1 : 0
  project = var.project_id
  role    = "roles/serviceusage.serviceUsageConsumer"
  member  = "serviceAccount:service-${data.google_project.current.number}@gcp-sa-dep.iam.gserviceaccount.com"

  depends_on = [
    google_network_services_agent_gateway.ingress,
    google_network_services_authz_extension.iap_request,
  ]
}

resource "google_project_iam_member" "gateway_sa_model_armor_user" {
  count   = var.enable_model_armor ? 1 : 0
  project = var.project_id
  role    = "roles/modelarmor.user"
  member  = "serviceAccount:service-${data.google_project.current.number}@gcp-sa-dep.iam.gserviceaccount.com"

  depends_on = [
    google_network_services_agent_gateway.ingress,
    google_network_services_authz_extension.iap_request,
  ]
}

# Client-to-Agent (ingress) Model Armor callouts are performed by the
# AI Platform Reasoning Engine Service Agent (gcp-sa-aiplatform-re).
resource "google_project_iam_member" "re_sa_model_armor_callout_user" {
  count   = var.enable_model_armor ? 1 : 0
  project = var.project_id
  role    = "roles/modelarmor.calloutUser"
  member  = "serviceAccount:service-${data.google_project.current.number}@gcp-sa-aiplatform-re.iam.gserviceaccount.com"

  depends_on = [
    google_project_service.aiplatform,
  ]
}

resource "google_project_iam_member" "re_sa_model_armor_user" {
  count   = var.enable_model_armor ? 1 : 0
  project = var.project_id
  role    = "roles/modelarmor.user"
  member  = "serviceAccount:service-${data.google_project.current.number}@gcp-sa-aiplatform-re.iam.gserviceaccount.com"

  depends_on = [
    google_project_service.aiplatform,
  ]
}

# --- Model Armor Content Authorization (Optional) ---

resource "google_network_services_authz_extension" "model_armor_content" {
  count     = var.enable_model_armor ? 1 : 0
  project   = var.project_id
  location  = var.region
  name      = "${var.name_prefix}-ma-content-authz-ext"
  service   = "modelarmor.${var.region}.rep.googleapis.com"
  timeout   = "1s"
  fail_open = false

  metadata = {
    model_armor_settings = jsonencode([
      {
        request_template_id  = var.model_armor_template_name
        response_template_id = var.model_armor_template_name
      }
    ])
  }

  depends_on = [
    google_project_service.networkservices,
    google_project_iam_member.gateway_sa_model_armor_callout_user,
    google_project_iam_member.gateway_sa_service_usage_consumer,
    google_project_iam_member.gateway_sa_model_armor_user,
  ]
}

resource "google_network_security_authz_policy" "model_armor_content_ingress" {
  count          = var.enable_model_armor ? 1 : 0
  project        = var.project_id
  location       = var.region
  name           = "${var.name_prefix}-ma-content-ingress-policy"
  policy_profile = "CONTENT_AUTHZ"
  action         = "CUSTOM"

  target {
    resources = [
      google_network_services_agent_gateway.ingress.id,
    ]
  }

  custom_provider {
    authz_extension {
      resources = [
        google_network_services_authz_extension.model_armor_content[0].id,
      ]
    }
  }

  depends_on = [google_project_service.networksecurity]
}

resource "google_network_security_authz_policy" "model_armor_content_egress" {
  count          = var.enable_model_armor ? 1 : 0
  project        = var.project_id
  location       = var.region
  name           = "${var.name_prefix}-ma-content-egress-policy"
  policy_profile = "CONTENT_AUTHZ"
  action         = "CUSTOM"

  target {
    resources = [
      google_network_services_agent_gateway.egress.id,
    ]
  }

  custom_provider {
    authz_extension {
      resources = [
        google_network_services_authz_extension.model_armor_content[0].id,
      ]
    }
  }

  http_rules {
    to {
      operations {
        paths {
          prefix = "/"
        }
      }
    }
    when = "request.headers['content-type'] == 'application/json' || request.headers['content-type'].startsWith('text/')"
  }

  # Sequential creation: both policies attach to the same egress gateway.
  depends_on = [
    google_project_service.networksecurity,
    google_network_security_authz_policy.iap_request,
  ]
}

# --- Outputs ---

output "ingress_gateway_id" {
  description = "Full resource ID of the Client-to-Agent ingress gateway"
  value       = google_network_services_agent_gateway.ingress.id
}

output "egress_gateway_id" {
  description = "Full resource ID of the Agent-to-Anywhere egress gateway"
  value       = google_network_services_agent_gateway.egress.id
}

output "iap_authz_policy_id" {
  description = "Full resource ID of the IAP request authorization policy"
  value       = google_network_security_authz_policy.iap_request.id
}
