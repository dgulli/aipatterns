"""Shared Pydantic models for integration endpoints.

Both generic_ui and headless import from here to ensure
consistent request/response shapes across the API surface.
"""

from __future__ import annotations

from typing import Any

from pydantic import BaseModel, Field

# --- Shared models ---


class ErrorResponse(BaseModel):
    status: str = "error"
    message: str


class TaskStatusResponse(BaseModel):
    task_id: str
    status: str
    session_id: str | None = None
    response: str | None = None
    message: str | None = None
    error_type: str | None = None


# --- Generic UI models ---


class SessionRequest(BaseModel):
    user_id: str = Field(..., description="Unique user identifier")
    session_id: str | None = Field(None, description="Existing session to retrieve")


class SessionResponse(BaseModel):
    session_id: str
    user_id: str


class QueryRequest(BaseModel):
    session_id: str = Field(..., description="Session for the message")
    message: str = Field(..., description="User message")
    user_id: str = Field("default-user", description="Unique user identifier")
    async_mode: bool = Field(False, description="Run in background")


class QueryResponse(BaseModel):
    session_id: str
    response: str


class AsyncQueryResponse(BaseModel):
    task_id: str
    status: str = "pending"


class ArtifactResponse(BaseModel):
    name: str
    content: Any


# --- Headless models ---


class InvokeRequest(BaseModel):
    service_id: str = Field(..., description="Calling service ID")
    message: str = Field(..., description="Message to agent")
    session_id: str | None = Field(None, description="Existing session")
    async_mode: bool = Field(False, description="Background mode")


class SyncInvokeResponse(BaseModel):
    session_id: str
    response: str


class AsyncInvokeResponse(BaseModel):
    task_id: str
    status: str = "pending"
