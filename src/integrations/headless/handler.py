"""Headless (service-to-agent) interaction handler.

Provides a Cloud Run function-style handler plus a thin FastAPI
wrapper for service-to-service communication with an ADK agent
deployed to Vertex AI Agent Engine.

Short-lived queries return a synchronous response.  Long-running
tasks are dispatched in the background and results can be polled
via ``GET /result/{task_id}``.
"""

from __future__ import annotations

import logging
import uuid
from collections import OrderedDict
from typing import Any

from fastapi import (
    BackgroundTasks,
    Depends,
    FastAPI,
    HTTPException,
    Request,
)
from fastapi.responses import JSONResponse

from src.integrations.auth import verify_google_id_token
from src.integrations.common import (
    extract_session_id,
    extract_stream_text,
    get_agent,
)
from src.integrations.models import (
    AsyncInvokeResponse,
    InvokeRequest,
    SyncInvokeResponse,
    TaskStatusResponse,
)

logger = logging.getLogger(__name__)

# In-memory store (swap for Redis / Firestore in production).
_MAX_STORE_SIZE = 1000
_task_store: OrderedDict[str, dict[str, Any]] = OrderedDict()


def _store_task(task_id: str, data: dict[str, Any]) -> None:
    """Store task result with LRU eviction."""
    _task_store[task_id] = data
    while len(_task_store) > _MAX_STORE_SIZE:
        _task_store.popitem(last=False)


# --------------- helpers ---------------


def _get_or_create_session(
    agent: Any,
    service_id: str,
    session_id: str | None,
) -> Any:
    """Get existing session or create new one."""
    user_id = f"service:{service_id}"
    if session_id:
        return agent.get_session(user_id=user_id, session_id=session_id)
    return agent.create_session(user_id=user_id)


def _query_agent_sync(
    agent: Any,
    service_id: str,
    session_id: str,
    query: str,
) -> str:
    """Send message and return response text."""
    events = agent.stream_query(
        user_id=f"service:{service_id}",
        session_id=session_id,
        message=query,
    )
    return extract_stream_text(events)


# --------------- core handler ---------------


def handle_request(
    request: InvokeRequest,
) -> SyncInvokeResponse | AsyncInvokeResponse:
    """Process a headless service-to-agent request.

    Authentication is NOT handled here.  FastAPI endpoints use
    ``Depends(verify_google_id_token)``.  Standalone callers must
    call ``validate_token()`` themselves before invoking this
    function.

    Parameters
    ----------
    request:
        Typed InvokeRequest with service_id, message, session_id,
        and async_mode fields.

    Returns
    -------
    SyncInvokeResponse | AsyncInvokeResponse

    Raises
    ------
    ValueError
        On validation failures (missing required fields).
    """
    service_id = request.service_id
    message = request.message
    session_id = request.session_id
    async_mode = request.async_mode

    if not service_id or not message:
        raise ValueError("service_id and message are required")

    if async_mode:
        task_id = str(uuid.uuid4())
        _store_task(task_id, {"status": "pending"})
        # Return immediately.  The caller is responsible for
        # dispatching _run_task via a background task, thread,
        # or task queue.
        return AsyncInvokeResponse(task_id=task_id, status="pending")

    result = _execute_query(service_id, session_id, message)
    return SyncInvokeResponse(**result)


def _execute_query(
    service_id: str,
    session_id: str | None,
    message: str,
) -> dict[str, Any]:
    """Create/retrieve a session and send a query (sync)."""
    agent = get_agent()
    session = _get_or_create_session(agent, service_id, session_id)
    resolved_session_id = extract_session_id(session)
    response_text = _query_agent_sync(agent, service_id, resolved_session_id, message)
    return {
        "session_id": resolved_session_id,
        "response": response_text,
    }


def _run_task(
    task_id: str,
    service_id: str,
    session_id: str | None,
    message: str,
) -> None:
    """Execute a query and store the result for later retrieval.

    When invoked through the FastAPI wrapper this is dispatched
    as a BackgroundTask.
    """
    try:
        result = _execute_query(service_id, session_id, message)
        _store_task(
            task_id,
            {
                "status": "complete",
                **result,
            },
        )
    except Exception as exc:
        logger.exception("Background task %s failed", task_id)
        _store_task(
            task_id,
            {
                "status": "error",
                "error_type": type(exc).__name__,
                "message": str(exc),
            },
        )


# --------------- FastAPI wrapper ---------------

app = FastAPI(
    title="Headless Agent Interaction",
    description=(
        "Service-to-agent (headless) interaction pattern for "
        "an ADK agent deployed to Vertex AI Agent Engine."
    ),
    version="0.1.0",
)


@app.exception_handler(ValueError)
async def _value_error_handler(_request: Request, exc: ValueError) -> JSONResponse:
    return JSONResponse(status_code=422, content={"detail": str(exc)})


@app.post(
    "/invoke",
    response_model=SyncInvokeResponse | AsyncInvokeResponse,
    summary="Send a service-to-agent request",
)
async def invoke(
    body: InvokeRequest,
    background_tasks: BackgroundTasks,
    _token: str = Depends(verify_google_id_token),
) -> SyncInvokeResponse | AsyncInvokeResponse:
    """Invoke the agent on behalf of a calling service.

    For short tasks the response is returned directly.  Set
    ``async_mode=true`` to dispatch a background task and poll
    ``GET /result/{task_id}`` for the outcome.
    """
    if body.async_mode:
        task_id = str(uuid.uuid4())
        _store_task(task_id, {"status": "pending"})
        background_tasks.add_task(
            _run_task,
            task_id,
            body.service_id,
            body.session_id,
            body.message,
        )
        return AsyncInvokeResponse(task_id=task_id, status="pending")

    result = _execute_query(body.service_id, body.session_id, body.message)
    return SyncInvokeResponse(**result)


@app.get(
    "/result/{task_id}",
    response_model=TaskStatusResponse,
    summary="Poll for a background task result",
)
async def get_result(
    task_id: str,
    _token: str = Depends(verify_google_id_token),
) -> TaskStatusResponse:
    """Return the current status of a background task."""
    result = _task_store.get(task_id)
    if result is None:
        raise HTTPException(status_code=404, detail="Task not found")
    return TaskStatusResponse(task_id=task_id, **result)
