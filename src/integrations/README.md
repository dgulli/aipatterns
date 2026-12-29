---
path: src/integrations
purpose: Integration layer that exposes ADK agents on Vertex AI Agent Engine over user-facing UI and headless service-to-service HTTP channels.
languages: [python]
entry_points:
  - kind: import
    name: src.integrations.generic_ui.app.app
    example: "from src.integrations.generic_ui.app import app"
  - kind: import
    name: src.integrations.headless.handler.app
    example: "from src.integrations.headless.handler import app"
  - kind: import
    name: src.integrations.common.get_agent
    example: "from src.integrations.common import get_agent"
depends_on:
  - google-cloud-aiplatform
  - google-auth
  - httpx
related:
  - src
  - src/integrations/generic_ui
  - src/integrations/headless
generated_by: technical-writer:technical-writer
generated_at: 2026-04-15
---

# Integrations

## Purpose

This folder is the integration layer between client channels and ADK agents deployed on Vertex AI Agent Engine. It hosts two FastAPI apps — a user-present `generic_ui` and a service-to-service `headless` handler — plus the shared auth, client, and Pydantic model code they both rely on. The goal is to keep agent-invocation plumbing (token verification, Agent Engine client construction, request/response shapes) in one place so each channel only adds its own routing and lifecycle concerns.

## Contents

| File / Subfolder | Kind | Description |
|------------------|------|-------------|
| `auth.py` | module | Authorization-header verification helpers (`verify_google_id_token`, `validate_token`) with an `AUTH_DISABLED` local-dev escape hatch. |
| `common.py` | module | Lazy environment reads (`PROJECT_ID`, `REGION`, `AGENT_ENGINE_ID`) and Vertex AI `Client` / agent lookup helpers (`get_client`, `get_agent`). |
| `models.py` | module | Shared Pydantic request/response models used by both channels (`QueryRequest`, `InvokeRequest`, `TaskStatusResponse`, etc.). |
| `__init__.py` | package init | Empty marker — makes the folder an importable Python package. |
| `generic_ui/` | subpackage | FastAPI app for user-present interaction; sync queries plus background-task async queries. See its own README. |
| `headless/` | subpackage | FastAPI/Cloud-Run-style handler for service-to-service invocation with the same sync + async pattern. See its own README. |

## Usage

Both channels are FastAPI apps. Import the `app` object from the channel you want and serve it with any ASGI runner (uvicorn locally, the supplied `Dockerfile` on Cloud Run). Each app depends on `PROJECT_ID`, `REGION`, and `AGENT_ENGINE_ID` being set so `common.get_agent` can resolve the deployed Agent Engine resource.

```bash
# Run the user-facing UI integration locally against a deployed Agent Engine.
export PROJECT_ID=my-gcp-project
export REGION=us-central1
export AGENT_ENGINE_ID=1234567890
export AUTH_DISABLED=1   # local dev only — bypasses ID token verification

uv run uvicorn src.integrations.generic_ui.app:app --reload --port 8080
```

Swap `generic_ui.app:app` for `headless.handler:app` to run the service-to-service variant on the same host. The shared helpers can also be imported directly from other Python code:

```python
from src.integrations.common import get_agent
from src.integrations.auth import verify_google_id_token

agent = get_agent()  # returns the Vertex AI Agent Engine handle
```

## Dependencies & Environment

- **External libraries**: `fastapi`, `pydantic`, `google-cloud-aiplatform` (Vertex AI `Client`), `google-auth` (ID token verification), `httpx`
- **Tools**: `uv` (package manager), `uvicorn` (ASGI server for local runs), Docker (per-channel `Dockerfile`)
- **Env vars**: `PROJECT_ID`, `REGION` (default `us-central1`), `AGENT_ENGINE_ID`, `AUTH_AUDIENCE` or `CLOUD_RUN_SERVICE_URL`, `AUTH_DISABLED` (local dev only)
- **GCP APIs / IAM**: Vertex AI API (`aiplatform.googleapis.com`); the calling principal needs `roles/aiplatform.user` against the target Agent Engine, and incoming callers must present a Google-issued OIDC ID token (or a service identity token for the headless channel).

## Related Folders

- Parent: [`src`](../) — top of the source tree.
- Children:
  - [`src/integrations/generic_ui`](./generic_ui/) — user-present FastAPI integration.
  - [`src/integrations/headless`](./headless/) — service-to-service FastAPI/Cloud Run handler.
