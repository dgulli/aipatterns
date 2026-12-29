# Contract: Model Armor Sanitization

## Python SDK

```python
from google.api_core.client_options import ClientOptions
from google.cloud import modelarmor_v1

client = modelarmor_v1.ModelArmorClient(
    transport="rest",
    client_options=ClientOptions(
        api_endpoint=f"modelarmor.{location_id}.rep.googleapis.com"
    ),
)

# Sanitize user prompt
request = modelarmor_v1.SanitizeUserPromptRequest(
    name=f"projects/{project_id}/locations/{location_id}/templates/{template_id}",
    user_prompt_data=modelarmor_v1.DataItem(text=user_prompt),
)
response = client.sanitize_user_prompt(request=request)

# Sanitize model response
request = modelarmor_v1.SanitizeModelResponseRequest(
    name=f"projects/{project_id}/locations/{location_id}/templates/{template_id}",
    model_response_data=modelarmor_v1.DataItem(text=model_response),
)
response = client.sanitize_model_response(request=request)
```

## Template Creation (gcloud)

```bash
gcloud model-armor templates create TEMPLATE_ID \
  --project=PROJECT_ID \
  --location=LOCATION \
  --rai-settings-filters='[
    {"filterType":"HATE_SPEECH","confidenceLevel":"MEDIUM_AND_ABOVE"},
    {"filterType":"HARASSMENT","confidenceLevel":"MEDIUM_AND_ABOVE"},
    {"filterType":"DANGEROUS","confidenceLevel":"MEDIUM_AND_ABOVE"},
    {"filterType":"SEXUALLY_EXPLICIT","confidenceLevel":"HIGH"}
  ]' \
  --pi-and-jailbreak-filter-settings-enforcement=enabled \
  --pi-and-jailbreak-filter-settings-confidence-level=LOW_AND_ABOVE \
  --malicious-uri-filter-settings-enforcement=enabled \
  --basic-config-filter-enforcement=enabled
```

## Response Structure

```json
{
  "sanitizationResult": {
    "filterMatchState": "MATCH_FOUND | NO_MATCH_FOUND",
    "filterResults": {
      "rai": { "raiFilterResult": { ... } },
      "pi_and_jailbreak": { ... },
      "malicious_uris": { ... },
      "csam": { ... }
    },
    "invocationResult": "SUCCESS"
  }
}
```

## Required Roles

- `roles/modelarmor.user` (sanitize)
- `roles/modelarmor.viewer` (read templates)
- `roles/modelarmor.admin` (create/manage templates)
