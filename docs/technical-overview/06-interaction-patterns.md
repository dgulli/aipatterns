# Interaction patterns

## What you'll learn

- The two interaction patterns in AIPatterns: Generic UI (user-present) and Headless (service-to-agent)
- How each FastAPI application is structured, including all endpoints and request/response models
- The session lifecycle from creation through query to artifact retrieval
- How async background tasks work for long-running agent queries
- The shared `common.py` lazy-loading pattern and why it matters
- The auth dependency chain and what needs to change for production

---

## Two ways to talk to an agent

Once you've deployed an [archetype](05-archetypes.md) to Vertex AI Agent Engine (see [Pattern B](02-pattern-b-agent-engine.md)), you need a way to actually send it messages. AIPatterns provides two integration patterns in `src/integrations/`:

1. **Generic UI** (`generic_ui/`) -- a user is present, interacting through a frontend. Sessions are long-lived, the user controls the conversation pace, and the API returns artifacts for display.
2. **Headless** (`headless/`) -- a service is calling the agent programmatically. No human in the loop. Sessions may be ephemeral, and the caller is typically another microservice or a scheduled job.

Both are FastAPI applications. Both talk to the same Vertex AI Agent Engine backend. The difference is in who's driving and what the API surface looks like.

---

## Shared plumbing: `common.py`

**File:** `src/integrations/common.py`

Before we look at the two apps, let's talk about what they share. The `common.py` module provides three things: a Vertex AI client factory, an agent resource name builder, and environment variable accessors.

```python
def get_client() -> Client:
    """Return a Vertex AI client for Agent Engine."""
    return Client(
        project=_get_project_id(),
        location=_get_region(),
    )

def agent_resource_name() -> str:
    """Build the fully-qualified Agent Engine resource name."""
    project = _get_project_id()
    region = _get_region()
    engine_id = _get_agent_engine_id()
    return f"projects/{project}/locations/{region}/reasoningEngines/{engine_id}"
```

The key design decision here is **lazy loading**. Every environment variable (`PROJECT_ID`, `REGION`, `AGENT_ENGINE_ID`) is read inside a function call, not at import time. The module docstring spells out why:

> Environment variables are read lazily (inside functions) to avoid import-time side effects and make the module easier to test and import without a fully configured environment.

This matters more than you'd think. Without lazy loading, importing `common.py` in a test would blow up if the environment variables aren't set. With it, you can import the module freely and only need the variables when you actually call `get_client()`.

Both `generic_ui/app.py` and `headless/handler.py` import `get_client` and `agent_resource_name` from this module. Zero duplication.

---

## Generic UI pattern

**File:** `src/integrations/generic_ui/app.py`

This is the user-facing integration. A frontend (web app, mobile app, chat widget) talks to this FastAPI service, which proxies requests to the deployed agent. It has four endpoints:

### POST /session

Creates or retrieves a session. The body takes a `user_id` and an optional `session_id`. If you omit the session ID, a new session is created. If you provide one, the existing session is retrieved.

```python
class SessionRequest(BaseModel):
    user_id: str = Field(..., description="Unique identifier for the end user")
    session_id: str | None = Field(None, ...)
```

### POST /query

The main endpoint. Sends a user message to the agent within a session. Supports two modes:

- **Synchronous** (default): blocks until the agent responds, returns the response directly.
- **Asynchronous** (`async_mode=true`): dispatches the query as a FastAPI `BackgroundTask`, returns a `task_id` immediately. The client polls `/result/{task_id}` for the outcome.

```python
class QueryRequest(BaseModel):
    session_id: str
    message: str
    async_mode: bool = False
```

The async path is important for agents that do heavy work (research archetype with parallel searches, verification archetype with many iterations). You don't want the HTTP connection hanging for 30 seconds.

### GET /result/{task_id}

Polls for the result of an async query. Returns `status: "pending"`, `status: "complete"` with the response text, or `status: "error"` with the error message.

### GET /artifacts/{session_id}

Lists all artifacts the agent produced during a session. Artifacts are named blobs of content -- think generated documents, charts, or structured data. The archetype decides what to emit as artifacts.

### The full flow

```mermaid
sequenceDiagram
    participant UI as Frontend
    participant API as Generic UI (FastAPI)
    participant AE as Agent Engine

    UI->>API: POST /session {user_id}
    API->>AE: create session
    AE-->>API: session object
    API-->>UI: {session_id, user_id}

    UI->>API: POST /query {session_id, message}
    API->>AE: send_message(message)
    AE-->>API: agent response
    API-->>UI: {session_id, response}

    Note over UI,API: Async alternative
    UI->>API: POST /query {session_id, message, async_mode: true}
    API-->>UI: {task_id, status: pending}
    API->>AE: send_message (background)
    UI->>API: GET /result/{task_id}
    API-->>UI: {task_id, status: pending}
    AE-->>API: agent response (background)
    UI->>API: GET /result/{task_id}
    API-->>UI: {task_id, status: complete, response}

    UI->>API: GET /artifacts/{session_id}
    API->>AE: list artifacts
    AE-->>API: artifact list
    API-->>UI: [{name, content}, ...]
```

---

## Headless pattern

**File:** `src/integrations/headless/handler.py`

The headless pattern is designed for machine-to-machine communication. No user is present. A calling service (maybe a Cloud Scheduler job, maybe another microservice) sends a query and gets a response.

The architecture is slightly different from Generic UI. There's a core `handle_request()` function that can be called directly (e.g., from a Cloud Run function entry point) *or* through the FastAPI wrapper. This dual-entry design means the same logic works whether you're running as an HTTP service or as a serverless function.

### POST /invoke

The single main endpoint. Takes a `service_id` (who's calling), a `query`, and optional `session_id` and `async_mode` fields.

```python
class InvokeRequest(BaseModel):
    service_id: str
    query: str
    session_id: str | None = None
    async_mode: bool = False
```

Notice the difference from Generic UI: the caller identifies as a service, not a user. When no session ID is provided and a new session is created, the user ID is set to `f"service:{service_id}"` -- a convention that makes it easy to tell human sessions from service sessions in logs and monitoring.

### GET /result/{task_id}

Same polling pattern as Generic UI, but the response model also includes `session_id` and `error` fields since the headless caller may need the session ID for follow-up requests.

### The core handler

The `handle_request()` function is worth highlighting because it shows the dual-entry pattern:

```python
def handle_request(request_data: dict) -> dict:
    """Process a headless service-to-agent request.
    Can be called directly (e.g. from a Cloud Run function)
    or through the FastAPI wrapper below.
    """
```

This function validates inputs, handles the sync/async split, and delegates to `_execute_query()`. The FastAPI `/invoke` endpoint is a thin wrapper that deserializes the Pydantic model and calls the same logic. If you want to deploy this as a Cloud Run function instead of a long-running service, you call `handle_request()` directly from your function entry point.

### The full flow

```mermaid
sequenceDiagram
    participant Svc as Calling service
    participant API as Headless (FastAPI)
    participant AE as Agent Engine

    Svc->>API: POST /invoke {service_id, query}
    API->>AE: create session (user_id: service:X)
    AE-->>API: session object
    API->>AE: send_message(query)
    AE-->>API: agent response
    API-->>Svc: {session_id, response}

    Note over Svc,API: Async alternative
    Svc->>API: POST /invoke {service_id, query, async_mode: true}
    API-->>Svc: {task_id, status: pending}
    API->>AE: create session + send_message (background)
    Svc->>API: GET /result/{task_id}
    AE-->>API: agent response (background)
    API-->>Svc: {task_id, status: complete, session_id, response}
```

---

## Auth dependency chain

Both apps use a FastAPI `Depends()` pattern for authentication. Every endpoint requires a valid Bearer token via the `Authorization` header.

Auth logic lives in a single shared module: **`src/integrations/auth.py`**. Neither app defines its own auth function inline. Generic UI imports `verify_google_id_token`; Headless imports `verify_service_token` (same logic, separate name for clarity in the handler).

The dependency chain works like this: every endpoint declares a `_token: str = Depends(...)` parameter — `verify_google_id_token` in Generic UI, `verify_service_token` in the Headless handler. FastAPI calls the dependency before the endpoint handler. If verification fails, a 401 is raised and the endpoint never executes.

### `verify_google_id_token` — how it works

This is real OIDC verification, not a structural placeholder:

1. If `AUTH_DISABLED=1`, return immediately (local development only — never set this in staging or production).
2. Check the `Authorization` header starts with `Bearer `. Raise 401 if not.
3. Extract the token. Raise 401 if it is empty or shorter than 20 characters.
4. Call `google.oauth2.id_token.verify_oauth2_token(token, requests.Request(), audience=audience)` from the `google-auth` library. This verifies the token's RS256 signature, expiry, and issuer against Google's public certificates.
5. If verification passes, return the token string. If it raises, wrap the exception in a 401.

`verify_service_token` in the headless handler is a named alias for the same function — same behaviour, separate name so call sites read clearly.

### Environment variables

| Variable | Default | Effect |
|----------|---------|--------|
| `AUTH_DISABLED` | `""` (off) | Set to `1` or `true` to bypass all verification. Local dev only. |
| `AUTH_AUDIENCE` | `CLOUD_RUN_SERVICE_URL` (if set), else `""` | The expected audience claim in the token. Passed as the `audience` argument to `verify_oauth2_token`. |
| `CLOUD_RUN_SERVICE_URL` | Set automatically by Cloud Run | Fallback audience when `AUTH_AUDIENCE` is not set explicitly. |

### Production action required

When `AUTH_AUDIENCE` is unset and `CLOUD_RUN_SERVICE_URL` is also unset (which can happen in local or non-Cloud Run environments), audience validation is skipped and a warning is logged:

```
AUTH_AUDIENCE is not set — accepting any audience (dev mode)
```

**Before going to production**: set `AUTH_AUDIENCE` to the Cloud Run service URL for the deployed app. This ensures tokens issued for a different service cannot be replayed against yours.

### `validate_token` — for serverless callers

The module also exports `validate_token(token: str) -> bool`. It wraps `verify_google_id_token` and returns `True`/`False` instead of raising — useful when the headless handler is invoked directly as a Cloud Run function rather than through the FastAPI app.

See [Security architecture](08-security.md) for the full auth story across the platform, including the IAM and WIF controls that complement OIDC token verification.

---

## Container packaging

Both apps ship with identical Dockerfiles (modulo the entrypoint module name):

```dockerfile
FROM python:3.12-slim
WORKDIR /app
RUN pip install --no-cache-dir uv
COPY pyproject.toml ./
RUN uv pip install --system --no-cache .
COPY . .
EXPOSE 8080
CMD ["uvicorn", "app:app", "--host", "0.0.0.0", "--port", "8080"]
```

A few things to note:
- **`uv` for dependency resolution** -- faster than pip for large dependency trees. Installed first so it's available for the actual install step.
- **Layer caching** -- `pyproject.toml` is copied before the source code. This means dependency installation is cached unless `pyproject.toml` changes, even when source files are modified.
- **Port 8080** -- the Cloud Run default. Both apps bind to `0.0.0.0:8080`.

The headless Dockerfile uses `handler:app` as the uvicorn target (since the FastAPI instance lives in `handler.py`), while generic UI uses `app:app`.

---

## In-memory task stores

Both apps use a plain Python dict to store async task results:

```python
_async_results: dict[str, dict[str, Any]] = {}  # Generic UI
_task_store: dict[str, dict[str, Any]] = {}      # Headless
```

This is fine for single-instance development but won't survive a container restart or scale across multiple replicas. The code comments are upfront about this: "swap for Redis / Firestore in production." When you move to production, you'd replace these dicts with a shared store and add a TTL-based cleanup to prevent unbounded growth.

---

## Choosing a pattern

| Consideration | Generic UI | Headless |
|---|---|---|
| Caller | Human via frontend | Service / automation |
| Session lifecycle | Long-lived, multi-turn | Often single-turn, ephemeral |
| Auth model | User identity token | Service account token |
| Endpoints | `/session`, `/query`, `/result`, `/artifacts` | `/invoke`, `/result` |
| Entry points | FastAPI only | FastAPI + direct function call |
| Artifacts | Yes (viewable by user) | Not exposed (add if needed) |

You can deploy both patterns side by side pointing at the same Agent Engine. A user interacts through Generic UI during the day; a nightly batch job hits the same agent through Headless.

---

## Where to go next

- [Security architecture](08-security.md) covers the full auth story across the platform, including IAM role bindings and Workload Identity Federation that complement the OIDC token verification in these endpoints.
- [CI/CD and guardrails](07-cicd-guardrails.md) explains how these FastAPI apps get built, tested, and deployed.
- [Pattern B: deploying agents](02-pattern-b-agent-engine.md) covers the Agent Engine deployment that both patterns connect to.
