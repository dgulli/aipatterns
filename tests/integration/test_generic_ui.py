"""Behavioral tests for the Generic UI FastAPI application.

Tests endpoint contracts using the mock_agent fixture from conftest.py.
"""

from __future__ import annotations

import os

os.environ["AUTH_DISABLED"] = "1"

import pytest  # noqa: E402
from fastapi.testclient import TestClient  # noqa: E402

from src.integrations.generic_ui.app import app  # noqa: E402

client = TestClient(app, raise_server_exceptions=False)


class TestCreateSession:
    """POST /session behavioral tests."""

    def test_create_session_returns_session_id(self, mock_agent):
        """POST /session with user_id returns 200 with session_id."""
        resp = client.post("/session", json={"user_id": "test-user"})
        assert resp.status_code == 200
        data = resp.json()
        assert "session_id" in data
        assert data["session_id"] == "test-session-123"
        assert data["user_id"] == "test-user"
        mock_agent.create_session.assert_called_once_with(user_id="test-user")

    def test_create_session_with_existing_id(self, mock_agent):
        """POST /session with session_id retrieves existing session."""
        resp = client.post(
            "/session",
            json={"user_id": "test-user", "session_id": "existing-session"},
        )
        assert resp.status_code == 200
        data = resp.json()
        assert data["session_id"] == "test-session-123"
        mock_agent.get_session.assert_called_once_with(
            user_id="test-user", session_id="existing-session"
        )


class TestQueryAgent:
    """POST /query behavioral tests."""

    def test_query_sync_returns_response(self, mock_agent):
        """POST /query with session_id + message returns 200 with response text."""
        resp = client.post(
            "/query",
            json={"session_id": "test-session-123", "message": "Hello agent"},
        )
        assert resp.status_code == 200
        data = resp.json()
        assert data["response"] == "Agent response text"
        assert data["session_id"] == "test-session-123"

    def test_query_async_returns_task_id(self, mock_agent):
        """POST /query with async_mode=true returns 200 with task_id and pending."""
        resp = client.post(
            "/query",
            json={
                "session_id": "test-session-123",
                "message": "Hello agent",
                "async_mode": True,
            },
        )
        assert resp.status_code == 200
        data = resp.json()
        assert "task_id" in data
        assert data["status"] == "pending"

    def test_query_missing_session_returns_422(self):
        """POST /query without session_id returns 422."""
        resp = client.post("/query", json={"message": "hello"})
        assert resp.status_code == 422


class TestTaskResult:
    """GET /result/{task_id} behavioral tests."""

    def test_poll_result_pending_then_complete(self, mock_agent):
        """GET /result/{task_id} returns status after async dispatch."""
        # Dispatch an async query to create a task
        resp = client.post(
            "/query",
            json={
                "session_id": "test-session-123",
                "message": "Hello",
                "async_mode": True,
            },
        )
        task_id = resp.json()["task_id"]

        # Poll the result -- it should exist (pending or complete)
        result_resp = client.get(f"/result/{task_id}")
        assert result_resp.status_code == 200
        data = result_resp.json()
        assert data["task_id"] == task_id
        assert data["status"] in ("pending", "complete")

    def test_result_unknown_returns_404(self):
        """GET /result/nonexistent returns 404."""
        resp = client.get("/result/nonexistent")
        assert resp.status_code == 404


class TestArtifacts:
    """GET /artifacts/{session_id} behavioral tests."""

    def test_artifacts_returns_list(self, mock_agent):
        """GET /artifacts/{session_id} returns 200 with empty list."""
        resp = client.get("/artifacts/test-session-123")
        assert resp.status_code == 200
        data = resp.json()
        assert isinstance(data, list)
        assert len(data) == 0


class TestAuth:
    """Auth gating tests."""

    def test_auth_required_when_not_disabled(self):
        """verify_google_id_token rejects empty header when AUTH_DISABLED is off."""
        from fastapi import HTTPException

        import src.integrations.auth as auth_mod

        original = os.environ.get("AUTH_DISABLED", "")
        os.environ["AUTH_DISABLED"] = "0"
        try:
            with pytest.raises(HTTPException) as exc_info:
                auth_mod.verify_google_id_token("")
            assert exc_info.value.status_code == 401
        finally:
            os.environ["AUTH_DISABLED"] = original
