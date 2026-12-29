# Contract: Agent Registration with Gemini Enterprise

## Endpoint

```
POST https://{ENDPOINT_LOCATION}-discoveryengine.googleapis.com/
  v1alpha/projects/{PROJECT_ID}/locations/global/
  collections/default_collection/engines/{APP_ID}/
  assistants/default_assistant/agents
```

## Authentication

Bearer token via `gcloud auth print-access-token` or service account.
Requires `roles/discoveryengine.admin`.

## Request Body

```json
{
  "displayName": "string",
  "description": "string",
  "icon": {
    "uri": "string (public URL)"
  },
  "adk_agent_definition": {
    "provisioned_reasoning_engine": {
      "reasoning_engine": "projects/{PROJECT_ID}/locations/{LOCATION}/reasoningEngines/{RESOURCE_ID}"
    }
  },
  "authorization_config": {
    "tool_authorizations": [
      "projects/{PROJECT_NUMBER}/locations/global/authorizations/{AUTH_ID}"
    ]
  }
}
```

## Response

Agent resource with `name` field containing the agent ID:
```json
{
  "name": "projects/{PROJECT_ID}/locations/global/collections/default_collection/engines/{APP_ID}/assistants/default_assistant/agents/{AGENT_ID}",
  "displayName": "string",
  "description": "string"
}
```

## Operations

| Operation | Method | Path |
|-----------|--------|------|
| Register | POST | .../agents |
| List | GET | .../agents |
| Get | GET | .../agents/{AGENT_ID} |
| Delete | DELETE | .../agents/{AGENT_ID} |
