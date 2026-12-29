---
path: src/agent_registration
purpose: Discovery Engine helpers that authenticate to GCP and register or deregister ADK agents with a Gemini Enterprise app.
languages: [python]
entry_points:
  - kind: import
    name: src.agent_registration.deregister.deregister_agent
    example: "from src.agent_registration.deregister import deregister_agent"
  - kind: import
    name: src.agent_registration.auth.build_registration_url
    example: "from src.agent_registration.auth import build_registration_url, get_auth_token"
  - kind: cli
    name: scripts/deregister_agent.py
    example: "uv run python scripts/deregister_agent.py --project-id PROJECT --app-id APP --agent-id AGENT"
  - kind: test
    name: tests/unit/test_auth.py
    example: "uv run pytest tests/unit/test_auth.py"
depends_on:
  - google-auth
  - httpx
related:
  - src
  - scripts
  - tests/unit
generated_by: technical-writer:technical-writer
generated_at: 2026-04-15
---

# Agent Registration

## Purpose

This folder packages the small set of helpers that connect ADK agents to a Gemini Enterprise app through the Discovery Engine API. It centralises two concerns that both the register and deregister CLIs need: acquiring an OAuth bearer token from application default credentials, and constructing the canonical `projects/.../engines/.../assistants/default_assistant/agents` URL. Keeping these in one importable package avoids drift between the registration scripts and gives tests a single place to assert URL shape.

## Contents

| File / Subfolder | Kind | Description |
|------------------|------|-------------|
| `auth.py` | module | Exposes `get_auth_token()` (ADC-based bearer token) and `build_registration_url()` (Discovery Engine v1alpha agents endpoint). |
| `deregister.py` | module | Exposes `deregister_agent()`, which issues an authenticated `DELETE` against the registration URL for a given agent ID. |
| `__init__.py` | package init | Empty marker — makes the folder an importable Python package. |

## Usage

Import the helpers directly from the package. `get_auth_token()` returns a refreshed bearer token from application default credentials; `build_registration_url()` returns the collection/engine/assistant URL that the Discovery Engine API expects; `deregister_agent()` combines both to remove a registered agent.

```python
from src.agent_registration.auth import build_registration_url, get_auth_token
from src.agent_registration.deregister import deregister_agent

url = build_registration_url(
    project_id="my-project",
    app_id="my-app",
    endpoint_location="global",
)
token = get_auth_token()

ok = deregister_agent(
    project_id="my-project",
    app_id="my-app",
    agent_id="1234567890",
)
```

The package also backs the standalone CLI in `scripts/deregister_agent.py`:

```bash
uv run python scripts/deregister_agent.py \
  --project-id my-project \
  --app-id my-app \
  --agent-id 1234567890 \
  --endpoint-location global
```

URL construction is covered by the unit tests:

```bash
uv run pytest tests/unit/test_auth.py -v
```

## Dependencies & Environment

- **External libraries**: `google-auth` (application default credentials and token refresh), `httpx` (synchronous HTTP client used by `deregister_agent`).
- **Tools**: `uv` (package manager), `pytest` (unit tests).
- **Env vars**: Standard ADC discovery — either `GOOGLE_APPLICATION_CREDENTIALS` pointing at a service account key, or an active `gcloud auth application-default login` session. `deregister_agent` also sets `X-Goog-User-Project` to the supplied `project_id` for billing/quota attribution.
- **GCP APIs / IAM**: Discovery Engine API (`discoveryengine.googleapis.com`); the calling principal needs permission to manage agents on the target Gemini Enterprise app (typically `roles/discoveryengine.admin` or an equivalent custom role) and the `https://www.googleapis.com/auth/cloud-platform` OAuth scope.

## Related Folders

- Parent: [`src`](../) — root of the AIPatterns Python source tree.
- Consumers:
  - [`scripts`](../../scripts/) — `deregister_agent.py` is the CLI wrapper around `deregister_agent()`; `register_agent.py` is the sibling registration script.
  - [`tests/unit`](../../tests/unit/) — `test_auth.py` validates `build_registration_url()` against the expected Discovery Engine URL shape.
