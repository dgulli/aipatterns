---
path: src/integrations/headless
purpose: Headless service-to-agent integration exposing a FastAPI wrapper over an ADK agent on Vertex AI Agent Engine, with sync and async modes.
languages: [python]
entry_points:
  - kind: import
    name: src.integrations.headless.handler.app
    example: "from src.integrations.headless.handler import app"
  - kind: import
    name: src.integrations.headless.handler.handle_request
    example: "from src.integrations.headless.handler import handle_request"
  - kind: cli
    name: uvicorn
    example: "uvicorn src.integrations.headless.handler:app --host 0.0.0.0 --port 8080"
depends_on:
  - google-cloud-aiplatform
  - httpx
related:
  - src/integrations
  - src/integrations/generic_ui
generated_by: technical-writer:technical-writer
generated_at: 2026-04-15
---

# Headless Agent Integration

## Purpose

This folder implements the **headless (service-to-agent)** integration pattern for an ADK agent deployed to Vertex AI Agent Engine. It provides a Cloud Run-style request handler plus a thin FastAPI wrapper so that backend services (rather than human end-users) can invoke the agent over HTTP. Short queries return synchronously; long-running work is dispatched as a FastAPI `BackgroundTask` and the caller polls `GET /result/{task_id}` for the outcome.

## Contents

| File / Subfolder | Kind | Description |
|------------------|------|-------------|
| `handler.py` | module | Defines `handle_request`, the internal `_execute_query` / `_run_task` helpers, the LRU-bounded `_task_store`, and the FastAPI `app` exposing `POST /invoke` and `GET /result/{task_id}`. |
| `__init__.py` | package init | Empty marker that makes the folder an importable Python package. |
| `Dockerfile` | container | Python 3.12-slim image that installs the local `pyproject.toml` with `uv` and serves `handler:app` on port 8080 via `uvicorn`. |
| `pyproject.toml` | manifest | Workspace member manifest declaring the headless integration's runtime dependencies. |

## Usage

Run the FastAPI app locally with `uvicorn`, then `POST /invoke` with an `InvokeRequest` body. Authentication is enforced on the FastAPI endpoints via `Depends(verify_google_id_token)` from `src.integrations.auth`; standalone callers of `handle_request` must validate tokens themselves. Sessions are obtained through `src.integrations.common.get_agent`, so the standard Vertex AI Agent Engine credentials must be available in the environment.

```bash
uvicorn src.integrations.headless.handler:app --host 0.0.0.0 --port 8080
```

Synchronous invocation returns a `SyncInvokeResponse` with `session_id` and `response`:

```bash
curl -X POST http://localhost:8080/invoke \
  -H "Authorization: Bearer $SERVICE_TOKEN" \
  -H "Content-Type: application/json" \
  -d '{"service_id": "billing-svc", "query": "summarise invoice 42"}'
```

Asynchronous invocation returns a `task_id`; poll for completion:

```bash
curl -X POST http://localhost:8080/invoke \
  -H "Authorization: Bearer $SERVICE_TOKEN" \
  -H "Content-Type: application/json" \
  -d '{"service_id": "billing-svc", "query": "long report", "async_mode": true}'

curl -H "Authorization: Bearer $SERVICE_TOKEN" \
  http://localhost:8080/result/<task_id>
```

The container image defined in `Dockerfile` runs the same `uvicorn` command and exposes port 8080 for deployment to Cloud Run or Agent Engine reasoning containers.

## Dependencies & Environment

- **External libraries**: `google-cloud-aiplatform[agent_engines,adk]` (provides the Agent Engine client used by `get_agent`), `httpx` (declared in the local `pyproject.toml`), `fastapi` (transitively available through the workspace; supplies `FastAPI`, `BackgroundTasks`, `Depends`, `HTTPException`).
- **Tools**: `uv` (used by the `Dockerfile` to install the manifest), `uvicorn` (ASGI server entry point).
- **Internal modules**: `src.integrations.auth.verify_google_id_token`, `src.integrations.common.get_agent`, `src.integrations.models.InvokeRequest` / `SyncInvokeResponse` / `AsyncInvokeResponse` / `TaskStatusResponse`.
- **GCP APIs / IAM**: Vertex AI API (`aiplatform.googleapis.com`); the runtime principal must be able to reach the deployed Agent Engine instance returned by `get_agent`.

## Related Folders

- Parent: [`src/integrations`](../) — shared auth, models, and the agent-resolution helper used by every integration pattern.
- Siblings: [`src/integrations/generic_ui`](../generic_ui/) — human-facing UI integration counterpart to this headless service-to-service pattern.

## Conventions & Gotchas

- `_task_store` is an in-process `OrderedDict` with a hard cap of `_MAX_STORE_SIZE = 1000` and LRU eviction. It is **not** durable across restarts and **not** safe across multiple replicas. Replace it with Redis or Firestore before running more than one instance.
- `handle_request` does **not** verify tokens. Only the FastAPI routes (`/invoke`, `/result/{task_id}`) are protected by `Depends(verify_google_id_token)`; any direct caller of `handle_request` must validate credentials first.
- `handle_request` returns a `task_id` for `async_mode=True` but does **not** itself dispatch the background work — only the FastAPI `/invoke` route wires `_run_task` into `BackgroundTasks`. Standalone callers must arrange their own dispatch.
