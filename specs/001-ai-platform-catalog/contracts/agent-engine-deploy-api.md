# Contract: Agent Engine Deployment (from source files)

## SDK Method

```python
from google.cloud.aiplatform import vertexai

client = vertexai.Client(project=PROJECT_ID, location=LOCATION)

remote_agent = client.agent_engines.create(
    config={
        "display_name": "string",
        "description": "string",
        "source_packages": ["path/to/agent/dir"],
        "entrypoint_module": "agent_dir.agent",
        "entrypoint_object": "root_agent",
        "requirements_file": "requirements.txt",
        "class_methods": [
            {
                "name": "method_name",
                "api_mode": "",  # "", "async", "stream"
                "parameters": {
                    "type": "object",
                    "properties": {...},
                    "required": [...]
                }
            }
        ],
        "env_vars": {"KEY": "VALUE"},
        "service_account": "sa@project.iam.gserviceaccount.com",
        "min_instances": 1,
        "max_instances": 5,
    }
)
```

## Resource Identifier

```
projects/{PROJECT_NUMBER}/locations/{LOCATION}/reasoningEngines/{RESOURCE_ID}
```

## Requirements for ADK Agents

Declared in each archetype's `pyproject.toml`, managed by `uv`:
```toml
[project]
dependencies = [
    "google-cloud-aiplatform[agent_engines,adk]",
    "google-adk",
]
```

Note: Agent Engine's `source_packages` deploy method accepts a
`requirements_file` parameter. Generate this at deploy time with
`uv export --format requirements-txt > /tmp/requirements.txt`
for Agent Engine compatibility.

## PSC Interface Configuration

When deploying with PSC, include network attachment in the
deployment spec via the REST API:

```json
{
  "spec": {
    "deploymentSpec": {
      "networkSpec": {
        "networkAttachment": "projects/{PROJECT}/regions/{REGION}/networkAttachments/{NAME}"
      }
    }
  }
}
```
