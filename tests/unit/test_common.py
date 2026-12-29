"""Unit tests for src.integrations.common helpers."""

from __future__ import annotations

from unittest.mock import MagicMock

from src.integrations.common import (
    _get_project_id,
    _get_region,
    agent_resource_name,
    extract_session_id,
    extract_stream_text,
    get_agent,
    resolve_agent_resource_name,
)


class TestAgentResourceName:
    """Tests for agent_resource_name() and its helper functions."""

    def test_agent_resource_name_format(self, monkeypatch):
        """agent_resource_name() returns the expected format."""
        monkeypatch.setenv("PROJECT_ID", "my-project")
        monkeypatch.setenv("REGION", "us-central1")
        monkeypatch.setenv("AGENT_ENGINE_ID", "engine-42")

        result = agent_resource_name()
        assert result == (
            "projects/my-project/locations/us-central1/reasoningEngines/engine-42"
        )

    def test_resolve_preserves_full_resource_name(self):
        full = "projects/p/locations/us-central1/reasoningEngines/999"
        assert (
            resolve_agent_resource_name(full, project="other", region="other") == full
        )

    def test_lazy_env_var_reads(self, monkeypatch):
        """Functions read env vars at call time, not import time."""
        monkeypatch.setenv("PROJECT_ID", "late-binding-project")
        assert _get_project_id() == "late-binding-project"

        monkeypatch.setenv("PROJECT_ID", "changed-project")
        assert _get_project_id() == "changed-project"

    def test_empty_env_vars_return_defaults(self, monkeypatch):
        """Unset env vars return empty strings (or defaults)."""
        monkeypatch.delenv("PROJECT_ID", raising=False)
        monkeypatch.delenv("REGION", raising=False)
        monkeypatch.delenv("AGENT_ENGINE_ID", raising=False)

        assert _get_project_id() == ""
        assert _get_region() == "us-central1"

    def test_get_agent_calls_runtimes_get_with_keyword_name(self, monkeypatch):
        """get_agent() calls client.runtimes.get(name=...)."""
        monkeypatch.setenv("PROJECT_ID", "my-project")
        monkeypatch.setenv("REGION", "us-central1")
        monkeypatch.setenv("AGENT_ENGINE_ID", "engine-42")
        client = MagicMock()

        get_agent(client=client)

        client.runtimes.get.assert_called_once_with(
            name="projects/my-project/locations/us-central1/reasoningEngines/engine-42"
        )


class TestStreamAndSessionHelpers:
    """Tests for AdkApp dict/object parsing helpers."""

    def test_extract_session_id_from_dict_and_object(self):
        assert extract_session_id({"id": "sess-dict-1"}) == "sess-dict-1"
        assert extract_session_id(MagicMock(id="sess-obj-2")) == "sess-obj-2"

    def test_extract_stream_text_from_adk_dict_events(self):
        events = [
            {"content": {"parts": [{"text": "Hello "}]}},
            {"content": {"parts": [{"function_call": {"name": "noop"}}]}},
            {"content": {"parts": [{"text": "world!"}]}},
        ]
        assert extract_stream_text(events) == "Hello world!"

    def test_extract_stream_text_supports_legacy_object_chunks(self):
        events = [MagicMock(text="Legacy "), MagicMock(text="chunk")]
        assert extract_stream_text(events) == "Legacy chunk"

    def test_api_get_tool_returns_error_dict_on_unreachable_host(self):
        import asyncio
        from unittest.mock import AsyncMock, patch

        import httpx

        from src.workflows.core.tools import create_api_get_tool

        tool = create_api_get_tool("https://api.example.com")
        mock_client = AsyncMock()
        mock_client.__aenter__.return_value.get.side_effect = httpx.ConnectError(
            "Name or service not known"
        )
        with patch(
            "src.workflows.core.tools.httpx.AsyncClient", return_value=mock_client
        ):
            result = asyncio.run(tool.func("status"))

        assert result["status"] == "error"
        assert "https://api.example.com/status" in result["url"]
