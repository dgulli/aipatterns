/**
 * VPC Service Controls module
 *
 * Defines a VPC-SC perimeter to prevent data exfiltration
 * from Agent Engine and Cloud Run services. Includes ingress
 * and egress policies for Agent Engine deployment and
 * cross-project PSC communication.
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

variable "project_number" {
  description = "GCP project number"
  type        = string
}

variable "access_policy_id" {
  description = "Access Context Manager policy ID"
  type        = string
}

variable "perimeter_name" {
  description = "Service perimeter name"
  type        = string
  default     = "ai_platform_perimeter"
}

variable "restricted_services" {
  description = "Services to restrict within the perimeter"
  type        = list(string)
  default = [
    "aiplatform.googleapis.com",
    "compute.googleapis.com",
    "run.googleapis.com",
    "storage.googleapis.com",
    "discoveryengine.googleapis.com",
  ]
}

variable "access_level_name" {
  description = "Access Context Manager access level for corporate ingress (full resource name)"
  type        = string
}

variable "reasoning_engine_sa_email" {
  description = "Reasoning Engine Service Agent email (service-PROJECT_NUMBER@gcp-sa-aiplatform-re.iam.gserviceaccount.com)"
  type        = string
}

variable "host_project_number" {
  description = "Host project number for egress policy (Shared VPC cross-project communication)"
  type        = string
  default     = ""
}

variable "agent_identity_principals" {
  description = "Agent Identity SPIFFE principals to allowlist through the VPC-SC perimeter. Each deployed agent using Agent Identity has a unique SPIFFE ID. Format: principal://agents.global.org-{ORG_ID}.system.id.goog/resources/aiplatform/projects/{PROJECT_NUM}/locations/{REGION}/reasoningEngines/{AGENT_ID}. Populate after first agent deploy — see docs/017-vpc-sc-spiffe-principal.md. VPC-SC Agent Identity SPIFFE support is GA (June 2026)."
  type        = list(string)
  default     = []
}

resource "google_access_context_manager_service_perimeter" "ai_platform" {
  parent = "accessPolicies/${var.access_policy_id}"
  name   = "accessPolicies/${var.access_policy_id}/servicePerimeters/${var.perimeter_name}"
  title  = var.perimeter_name

  status {
    resources = ["projects/${var.project_number}"]

    restricted_services = var.restricted_services

    # Ingress Policy 1: Corporate access via access level
    ingress_policies {
      ingress_from {
        sources {
          access_level = var.access_level_name
        }
        identity_type = "ANY_IDENTITY"
      }
      ingress_to {
        resources = ["*"]
        operations {
          service_name = "*"
        }
      }
    }

    # Ingress Policy 2: Reasoning Engine SA needs access to storage
    # and artifact registry for agent deployment inside the perimeter.
    ingress_policies {
      ingress_from {
        sources {
          access_level = "*"
        }
        identities = ["serviceAccount:${var.reasoning_engine_sa_email}"]
      }
      ingress_to {
        resources = ["*"]
        operations {
          service_name = "storage.googleapis.com"
          method_selectors {
            method = "*"
          }
        }
        operations {
          service_name = "artifactregistry.googleapis.com"
          method_selectors {
            method = "*"
          }
        }
      }
    }

    # Ingress Policy 3 (dynamic): Agent Identity SPIFFE principals
    # Each Agent Identity agent gets its own ingress rule (one per principal).
    # VPC-SC support for Agent Identity SPIFFE principals is GA (June 2026).
    # Populate var.agent_identity_principals in terraform.tfvars after agent deploy.
    dynamic "ingress_policies" {
      for_each = var.agent_identity_principals
      content {
        ingress_from {
          sources {
            access_level = "*"
          }
          identities = [ingress_policies.value]
        }
        ingress_to {
          resources = ["*"]
          operations {
            service_name = "aiplatform.googleapis.com"
            method_selectors {
              method = "*"
            }
          }
        }
      }
    }

    # Egress Policy: Allow cross-project communication for PSC
    # between service project and host project (Shared VPC).
    dynamic "egress_policies" {
      for_each = var.host_project_number != "" ? [1] : []
      content {
        egress_from {
          identity_type = "ANY_IDENTITY"
        }
        egress_to {
          resources = ["projects/${var.host_project_number}"]
          operations {
            service_name = "compute.googleapis.com"
            method_selectors {
              method = "*"
            }
          }
        }
      }
    }
  }
}

output "perimeter_name" {
  value = google_access_context_manager_service_perimeter.ai_platform.name
}
