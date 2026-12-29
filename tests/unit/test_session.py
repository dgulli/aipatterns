"""Unit tests for src.workflows.core.session."""

from __future__ import annotations

from unittest.mock import MagicMock

import pytest

from src.workflows.core.session import get_or_create_session, query_agent


@pytest.fixture
def mock_client():
    client = MagicMock()
    client._api_client.project = "test-project"
    client._api_client.location = "us-central1"
    remote_agent = MagicMock()
    client.runtimes.get.return_value = remote_agent
    return client, remote_agent


class TestGetOrCreateSession:
    def test_creates_new_session_when_no_session_id(self, mock_client):
        """When session_id is None, creates a new session and returns state='new'."""
        client, remote_agent = mock_client
        remote_agent.create_session.return_value = {"id": "sess-001"}

        result = get_or_create_session(client, "engine-1", "user-a")

        assert result == {"id": "sess-001", "user_id": "user-a", "state": "new"}
        client.runtimes.get.assert_called_once_with(
            name="projects/test-project/locations/us-central1/reasoningEngines/engine-1"
        )
        remote_agent.create_session.assert_called_once_with(user_id="user-a")

    def test_retrieves_existing_session(self, mock_client):
        """When session_id provided and get_session succeeds, state='existing'."""
        client, remote_agent = mock_client
        remote_agent.get_session.return_value = {"id": "sess-existing"}

        result = get_or_create_session(
            client, "engine-1", "user-a", session_id="sess-existing"
        )

        assert result == {
            "id": "sess-existing",
            "user_id": "user-a",
            "state": "existing",
        }
        remote_agent.get_session.assert_called_once_with(
            user_id="user-a", session_id="sess-existing"
        )

    def test_fallback_creates_new_when_get_fails(self, mock_client):
        """ValueError from get_session triggers fallback; state='fallback_new'."""
        client, remote_agent = mock_client
        remote_agent.get_session.side_effect = ValueError("not found")
        remote_agent.create_session.return_value = {"id": "sess-fallback"}

        result = get_or_create_session(
            client, "engine-1", "user-a", session_id="sess-old"
        )

        assert result == {
            "id": "sess-fallback",
            "user_id": "user-a",
            "state": "fallback_new",
        }
        remote_agent.create_session.assert_called_once_with(user_id="user-a")

    def test_fallback_on_runtime_error(self, mock_client):
        """RuntimeError from get_session also triggers fallback."""
        client, remote_agent = mock_client
        remote_agent.get_session.side_effect = RuntimeError("unavailable")
        remote_agent.create_session.return_value = {"id": "sess-new"}

        result = get_or_create_session(
            client, "engine-1", "user-b", session_id="sess-old"
        )

        assert result["state"] == "fallback_new"

    def test_fallback_on_genai_404_client_error(self, mock_client):
        """404 ClientError from get_session triggers fallback_new."""
        from google.genai import errors as genai_errors

        client, remote_agent = mock_client
        remote_agent.get_session.side_effect = genai_errors.ClientError(
            404, {"error": {"message": "Session not found", "status": "NOT_FOUND"}}
        )
        remote_agent.create_session.return_value = {"id": "sess-recreated"}

        result = get_or_create_session(
            client, "engine-1", "user-c", session_id="sess-missing"
        )

        assert result == {
            "id": "sess-recreated",
            "user_id": "user-c",
            "state": "fallback_new",
        }
        remote_agent.create_session.assert_called_once_with(user_id="user-c")

    def test_fallback_on_genai_400_session_not_found(self, mock_client):
        """Real Agent Runtime 400 INVALID_ARGUMENT 'Session not found' falls back."""
        from google.genai import errors as genai_errors

        client, remote_agent = mock_client
        remote_agent.get_session.side_effect = genai_errors.ClientError(
            400,
            {
                "error": {
                    "code": 400,
                    "message": "Exception: Session not found. Please create it.",
                    "status": "INVALID_ARGUMENT",
                }
            },
        )
        remote_agent.create_session.return_value = {"id": "sess-recreated-400"}

        result = get_or_create_session(
            client, "engine-1", "user-c", session_id="999999999999999999"
        )

        assert result == {
            "id": "sess-recreated-400",
            "user_id": "user-c",
            "state": "fallback_new",
        }

    def test_reraises_non_not_found_client_error(self, mock_client):
        """Non-404 ClientError (e.g. 403 Permission Denied) propagates."""
        from google.genai import errors as genai_errors

        client, remote_agent = mock_client
        remote_agent.get_session.side_effect = genai_errors.ClientError(
            403,
            {"error": {"message": "Permission denied", "status": "PERMISSION_DENIED"}},
        )

        with pytest.raises(genai_errors.ClientError):
            get_or_create_session(
                client, "engine-1", "user-c", session_id="sess-denied"
            )
        remote_agent.create_session.assert_not_called()


class TestQueryAgent:
    def test_query_agent_extracts_text_from_dict_events(self, mock_client):
        """query_agent extracts text from real AdkApp dict stream_query events."""
        client, remote_agent = mock_client
        remote_agent.stream_query.return_value = iter(
            [
                {"content": {"parts": [{"text": "Part 1. "}]}},
                {"content": {"parts": [{"text": "Part 2."}]}},
            ]
        )

        text = query_agent(
            client,
            "engine-1",
            session_id="sess-1",
            user_id="user-a",
            message="Hello",
        )

        assert text == "Part 1. Part 2."
        client.runtimes.get.assert_called_once_with(
            name="projects/test-project/locations/us-central1/reasoningEngines/engine-1"
        )
        remote_agent.stream_query.assert_called_once_with(
            user_id="user-a",
            session_id="sess-1",
            message="Hello",
        )
