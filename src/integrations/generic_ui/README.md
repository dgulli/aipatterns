---
path: src/integrations/generic_ui
purpose: FastAPI service that proxies user-present requests to an ADK agent on Vertex AI Agent Engine, with sync and async query modes.
languages: [python]
entry_points:
  - kind: import
    name: src.integrations.generic_ui.app.app
    example: "from src.integrations.generic_ui.app import app"
  - kind: cli
    name: uvicorn
    example: "uvicorn app:app --host 0.0.0.0 --port 8080"
depends_on:
  - fastapi
  - uvicorn
  - google-cloud-aiplatform
related:
  - src/integrations
generated_by: technical-writer:technical-writer
generated_at: 2026-04-15
---

# Generic UI Integration

## Purpose

This folder packages a FastAPI application that exposes a small, opinionated HTTP surface for **user-present** interaction with an ADK agent deployed to Vertex AI Agent Engine. It handles session creation, message dispatch (sync or background), task-result polling, and artifact retrieval, and is intended to sit between a generic frontend or chat UI and the agent backend.

## Contents

| File / Subfolder | Kind | Description |
|------------------|------|-------------|
| `app.py` | module | Defines the FastAPI `app` and the `/session`, `/query`, `/result/{task_id}`, and `/artifacts/{session_id}` endpoints, plus the in-memory async result store. |
| `__init__.py` | package init | Empty marker that makes the folder an importable Python package. |
| `pyproject.toml` | manifest | Workspace member declaring `fastapi`, `uvicorn`, and `google-cloud-aiplatform[agent_engines,adk]` dependencies. |
| `Dockerfile` | container | Python 3.12 slim image that installs dependencies via `uv` and runs `uvicorn app:app` on port 8080. |

## Usage

Import the FastAPI `app` object directly, or run it with `uvicorn`. The application depends on `src.integrations.common.get_agent` to resolve the deployed Agent Engine instance and on `src.integrations.auth.verify_google_id_token` to authenticate every request.

Run locally with uvicorn:

```bash
uvicorn app:app --host 0.0.0.0 --port 8080
```

Or build and run the container:

```bash
docker build -t aipatterns-generic-ui src/integrations/generic_ui
docker run -p 8080:8080 aipatterns-generic-ui
```

Endpoints exposed by `app.py`:

- `POST /session` — create a new session for a `user_id`, or fetch an existing one by `session_id`.
- `POST /query` — send a message to the agent. Synchronous by default; set `async_mode=true` to dispatch as a `BackgroundTasks` job and receive a `task_id`.
- `GET /result/{task_id}` — poll the in-memory LRU store (`_MAX_RESULTS_SIZE = 1000`) for an async query result.
- `GET /artifacts/{session_id}` — list artifacts produced by the agent during a session.

## Dependencies & Environment

- **External libraries**: `fastapi`, `uvicorn`, `google-cloud-aiplatform[agent_engines,adk]`
- **Tools**: `uv` (used by the Dockerfile), `docker` (optional, for containerised runs)
- **GCP APIs / IAM**: Vertex AI Agent Engine; the caller must present a valid Google ID token (verified by `verify_google_id_token`) and the service must be able to resolve the deployed agent via `get_agent()`.

## Related Folders

- Parent: [`src/integrations`](../) — integration patterns that connect ADK agents to external surfaces. Sibling modules (`auth`, `common`, `models`) provide the token verifier, agent resolver, and Pydantic request/response models consumed by `app.py`.

## Conventions & Gotchas

- The async result store is **in-memory** (`_async_results: OrderedDict`) with LRU eviction at 1000 entries. Replace with Redis or Firestore before running multiple replicas in production.
- Every endpoint depends on `verify_google_id_token`; unauthenticated requests are rejected before they reach handler logic.
