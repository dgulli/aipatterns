"""Behavioral tests for the Headless handler FastAPI application.

Tests endpoint contracts, task-store eviction, and direct handler
invocation using the mock_agent fixture from conftest.py.
"""

from __future__ import annotations

import os

os.environ["AUTH_DISABLED"] = "1"

import pytest  # noqa: E402
from fastapi import HTTPException  # noqa: E402
from fastapi.testclient import TestClient  # noqa: E402

from src.integrations.headless.handler import (  # noqa: E402
    _MAX_STORE_SIZE,
    _store_task,
    _task_store,
    app,
    handle_request,
)
from src.integrations.models import InvokeRequest  # noqa: E402

client = TestClient(app, raise_server_exceptions=False)


class TestInvokeEndpoint:
    """POST /invoke behavioral tests."""

    def test_invoke_sync_returns_response(self, mock_agent):
        """POST /invoke with service_id + query returns 200 with response."""
        resp = client.post(
            "/invoke",
            json={"service_id": "test-svc", "message": "hello"},
        )
        assert resp.status_code == 200
        data = resp.json()
        assert data["response"] == "Agent response text"
        assert "session_id" in data

    def test_invoke_async_returns_pending(self, mock_agent):
        """POST /invoke with async_mode=true returns 200 with task_id."""
        resp = client.post(
            "/invoke",
            json={
                "service_id": "test-svc",
                "message": "hello",
                "async_mode": True,
            },
        )
        assert resp.status_code == 200
        data = resp.json()
        assert "task_id" in data
        assert data["status"] == "pending"

    def test_invoke_missing_fields_returns_422(self):
        """POST /invoke without service_id returns 422."""
        resp = client.post("/invoke", json={"message": "hello"})
        assert resp.status_code == 422


class TestTaskResult:
    """GET /result/{task_id} behavioral tests."""

    def test_result_unknown_returns_404(self):
        """GET /result/nonexistent returns 404."""
        resp = client.get("/result/nonexistent")
        assert resp.status_code == 404


class TestTaskStoreEviction:
    """Verify bounded dict evicts oldest entries when over limit."""

    def test_task_store_eviction(self):
        """Adding more than _MAX_STORE_SIZE entries evicts the oldest."""
        _task_store.clear()
        try:
            for i in range(_MAX_STORE_SIZE + 1):
                _store_task(f"task-{i}", {"status": "complete"})

            assert len(_task_store) == _MAX_STORE_SIZE
            # The very first entry should have been evicted
            assert "task-0" not in _task_store
            # The last entry should still be present
            assert f"task-{_MAX_STORE_SIZE}" in _task_store
        finally:
            _task_store.clear()


class TestHandleRequestDirect:
    """Test handle_request() called directly with InvokeRequest model."""

    def test_handle_request_accepts_invoke_request(self, mock_agent):
        """Call handle_request() directly with an InvokeRequest model."""
        request = InvokeRequest(
            service_id="test-svc",
            message="direct call",
        )
        result = handle_request(request)
        assert result.session_id is not None
        assert result.response == "Agent response text"


class TestAuth:
    """Auth gating tests."""

    def test_auth_required_when_not_disabled(self):
        """verify_google_id_token rejects empty header when AUTH_DISABLED is off."""
        import src.integrations.auth as auth_mod

        original = os.environ.get("AUTH_DISABLED", "")
        os.environ["AUTH_DISABLED"] = "0"
        try:
            with pytest.raises(HTTPException) as exc_info:
                auth_mod.verify_google_id_token("")
            assert exc_info.value.status_code == 401
        finally:
            os.environ["AUTH_DISABLED"] = original
