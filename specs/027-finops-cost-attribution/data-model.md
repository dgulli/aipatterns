# Data Model: AI FinOps and Cost Attribution (027)

## Overview

This feature does not introduce a database. The "data model" here describes the label taxonomy (applied as GCP resource metadata), the Terraform variable contracts, and the Python class interfaces.

---

## Label Taxonomy

All AI platform resources carry the following five required labels. Labels are the core data structure for cost attribution — they flow through to Cloud Billing exports and enable slice-and-dice in BigQuery.

| Key | Type | Required | Constraints | Example |
|-----|------|----------|-------------|---------|
| `team` | string | yes | lowercase, alphanumeric + hyphens, max 63 chars | `ai-platform` |
| `environment` | string | yes | enum: `dev`, `staging`, `prod`, `sandbox` | `dev` |
| `cost-center` | string | yes | alphanumeric + hyphens | `CC-1001` |
| `business-unit` | string | yes | lowercase, alphanumeric + hyphens | `engineering` |
| `managed-by` | string | constant | always `terraform` | `terraform` |

**GCP label constraints**: max 64 labels per resource, max 63 chars per key/value, lowercase alphanumeric and hyphens only.

---

## Terraform Variable Interfaces

### `finops-guardrails` module

```hcl
variable "project_id" {
  description = "GCP project ID"
  type        = string
}

variable "region" {
  description = "GCP region"
  type        = string
  default     = "australia-southeast1"
}

variable "labels" {
  description = "Standard FinOps labels applied to all resources"
  type        = map(string)
  validation {
    condition     = contains(keys(var.labels), "team") && contains(keys(var.labels), "environment") && contains(keys(var.labels), "cost-center") && contains(keys(var.labels), "business-unit")
    error_message = "labels must include: team, environment, cost-center, business-unit"
  }
}

variable "billing_account_id" {
  description = "Billing account ID for budget alerts. Leave empty to skip budget creation."
  type        = string
  default     = ""
}

variable "monthly_budget_amount" {
  description = "Monthly budget in USD. Used only when billing_account_id is set."
  type        = number
  default     = 500
}

variable "budget_alert_thresholds" {
  description = "Spend thresholds (as fractions 0-1) at which alerts fire."
  type        = list(number)
  default     = [0.5, 0.8, 1.0]
}

variable "quota_notification_email" {
  description = "Email for quota preference justification contact."
  type        = string
}

variable "quota_preferences" {
  description = "Map of quota ID to preferred value for aiplatform.googleapis.com."
  type        = map(number)
  default = {
    reasoning_engine_service_write_requests = 50
    reasoning_engine_query_requests         = 300
    reasoning_engine_session_write_requests = 300
  }
}
```

### `pattern-c-external` module (new variable)

```hcl
variable "labels" {
  description = "Standard FinOps labels applied to Cloud Run service template."
  type        = map(string)
  default     = {}
}
```

---

## Python Class Interface

### `ContextCacheManager` (`src/finops/context_cache.py`)

```python
class ContextCacheUnavailableError(RuntimeError):
    """Raised when context caching is not available in the current region."""

class ContextCacheTooSmallError(ValueError):
    """Raised when content is below the 2,048 token minimum for caching."""

class ContextCacheManager:
    """Manages Vertex AI Context Cache lifecycle.

    Note: Context caching is not available in australia-southeast1 as of 2026-04.
    Instantiate only when CONTEXT_CACHE_REGION is set to a supported region.
    """

    def __init__(self, project: str, location: str) -> None:
        """
        Args:
            project: GCP project ID.
            location: Region. Must be a supported region (not australia-southeast1).
        """

    def create_cache(
        self,
        model: str,
        contents: list[dict],
        ttl_seconds: int = 3600,
        display_name: str = "",
        system_instruction: str = "",
    ) -> str:
        """Create a cached content resource.

        Returns:
            Cache resource name (e.g., projects/.../cachedContents/...).

        Raises:
            ContextCacheUnavailableError: If region does not support context caching.
            ContextCacheTooSmallError: If content is below 2,048 token minimum.
        """

    def get_cache(self, name: str) -> dict:
        """Retrieve a cached content resource by name."""

    def delete_cache(self, name: str) -> None:
        """Delete a cached content resource. Idempotent — no error if not found."""

    def list_caches(self) -> list[dict]:
        """List all cached content resources in the project/location."""

    def update_ttl(self, name: str, ttl_seconds: int) -> None:
        """Extend or reduce the TTL of an existing cached content resource."""
```

---

## Quota Preferences State

Quota preferences are GCP-managed state. The Terraform resource declares the preference; Google Cloud processes and approves it. The Terraform state tracks whether the preference exists, not whether it has been approved.

| Quota ID | Default | Preferred Value | Region |
|----------|---------|-----------------|--------|
| `reasoning_engine_service_write_requests` | 10/min | 50/min | `australia-southeast1` |
| `reasoning_engine_query_requests` | 90/min | 300/min | `australia-southeast1` |
| `reasoning_engine_session_write_requests` | 100/min | 300/min | `australia-southeast1` |

---

## Billing Budget State

GCP-managed. The `google_billing_budget` resource is scoped to the billing account, not the project. Label filters restrict the budget to resources tagged with the environment label.

| Field | Value |
|-------|-------|
| Scope | Billing account |
| Filter | `environment` label = environment variable |
| Thresholds | 50%, 80%, 100% of `monthly_budget_amount` |
| Notification | Pub/Sub topic (if configured) or email updates rule |
