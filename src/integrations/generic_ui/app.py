"""FastAPI application for user-present interaction with an ADK agent.

Provides a generic UI integration layer that proxies user
requests to an ADK agent deployed on Vertex AI Agent Engine.
Supports both synchronous responses and long-running async
tasks via FastAPI background tasks.
"""

from __future__ import annotations

import logging
import traceback
import uuid
from collections import OrderedDict
from typing import Any

from fastapi import (
    BackgroundTasks,
    Depends,
    FastAPI,
    HTTPException,
)

from src.integrations.auth import verify_google_id_token
from src.integrations.common import (
    extract_session_artifacts,
    extract_session_id,
    extract_stream_text,
    get_agent,
)
from src.integrations.models import (
    ArtifactResponse,
    AsyncQueryResponse,
    QueryRequest,
    QueryResponse,
    SessionRequest,
    SessionResponse,
    TaskStatusResponse,
)

logger = logging.getLogger(__name__)

app = FastAPI(
    title="Generic UI - Agent Interaction",
    description=(
        "User-present interaction pattern for an ADK agent "
        "deployed to Vertex AI Agent Engine."
    ),
    version="0.1.0",
)

# In-memory stores (swap for Redis / Firestore in production).
_MAX_RESULTS_SIZE = 1000
_async_results: OrderedDict[str, dict[str, Any]] = OrderedDict()


def _store_result(task_id: str, data: dict[str, Any]) -> None:
    """Store async result with LRU eviction."""
    _async_results[task_id] = data
    while len(_async_results) > _MAX_RESULTS_SIZE:
        _async_results.popitem(last=False)


# --------------- endpoints ---------------


@app.post(
    "/session",
    response_model=SessionResponse,
    summary="Create or retrieve a session",
)
async def create_or_get_session(
    body: SessionRequest,
    _token: str = Depends(verify_google_id_token),
) -> SessionResponse:
    """Create a new session or retrieve an existing one.

    When *session_id* is omitted a fresh session is created for
    the given *user_id*.  When provided, the existing session is
    returned (raising 404 if it does not exist).
    """
    agent = get_agent()

    if body.session_id:
        session = agent.get_session(
            user_id=body.user_id,
            session_id=body.session_id,
        )
    else:
        session = agent.create_session(
            user_id=body.user_id,
        )

    return SessionResponse(
        session_id=extract_session_id(session),
        user_id=body.user_id,
    )


def _run_query_background(
    task_id: str,
    user_id: str,
    session_id: str,
    message: str,
) -> None:
    """Execute agent query and store the result.

    Designed to be called as a FastAPI BackgroundTask.
    """
    try:
        agent = get_agent()
        events = agent.stream_query(
            user_id=user_id,
            session_id=session_id,
            message=message,
        )
        _store_result(
            task_id,
            {
                "status": "complete",
                "response": extract_stream_text(events),
            },
        )
    except Exception:
        logger.exception("Background task %s failed", task_id)
        _store_result(
            task_id,
            {
                "status": "error",
                "message": traceback.format_exc(),
            },
        )


@app.post(
    "/query",
    response_model=QueryResponse | AsyncQueryResponse,
    summary="Send a message to the agent",
)
async def query_agent(
    body: QueryRequest,
    background_tasks: BackgroundTasks,
    _token: str = Depends(verify_google_id_token),
) -> QueryResponse | AsyncQueryResponse:
    """Send a user message to the agent within a session.

    By default the call is synchronous and returns the agent
    response directly.  Set ``async_mode=true`` to dispatch the
    query as a background task and poll ``GET /result/{task_id}``
    for the outcome.
    """
    if body.async_mode:
        task_id = str(uuid.uuid4())
        _store_result(task_id, {"status": "pending"})
        background_tasks.add_task(
            _run_query_background,
            task_id,
            body.user_id,
            body.session_id,
            body.message,
        )
        return AsyncQueryResponse(task_id=task_id, status="pending")

    agent = get_agent()
    events = agent.stream_query(
        user_id=body.user_id,
        session_id=body.session_id,
        message=body.message,
    )

    return QueryResponse(
        session_id=body.session_id,
        response=extract_stream_text(events),
    )


@app.get(
    "/result/{task_id}",
    response_model=TaskStatusResponse,
    summary="Poll for an async query result",
)
async def get_task_result(
    task_id: str,
    _token: str = Depends(verify_google_id_token),
) -> TaskStatusResponse:
    """Return the current status of a background query task."""
    result = _async_results.get(task_id)
    if result is None:
        raise HTTPException(status_code=404, detail="Task not found")
    return TaskStatusResponse(
        task_id=task_id,
        status=result["status"],
        response=result.get("response"),
        message=result.get("message"),
    )


@app.get(
    "/artifacts/{session_id}",
    response_model=list[ArtifactResponse],
    summary="Retrieve artifacts from a session",
)
async def get_artifacts(
    session_id: str,
    user_id: str = "default-user",
    _token: str = Depends(verify_google_id_token),
) -> list[ArtifactResponse]:
    """List all artifacts produced by the agent in a session."""
    agent = get_agent()
    session = agent.get_session(user_id=user_id, session_id=session_id)

    artifacts = extract_session_artifacts(session)
    return [ArtifactResponse(name=a["name"], content=a["content"]) for a in artifacts]
