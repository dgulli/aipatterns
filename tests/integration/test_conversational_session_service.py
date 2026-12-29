"""Integration test: Conversational archetype AdkApp session and memory wiring.

Validates against the real AdkApp.set_up() implementation (no mocks) that:
- When Agent Runtime sets GOOGLE_CLOUD_AGENT_ENGINE_ID and
  GOOGLE_CLOUD_AGENT_ENGINE_LOCATION, AdkApp auto-wires VertexAiSessionService
  and VertexAiMemoryBankService even when GOOGLE_CLOUD_LOCATION is "global".
- When GOOGLE_CLOUD_AGENT_ENGINE_ID is absent (local dev / CI), AdkApp falls
  back to InMemorySessionService and InMemoryMemoryService.
"""

from google.adk.memory import InMemoryMemoryService, VertexAiMemoryBankService
from google.adk.sessions import InMemorySessionService, VertexAiSessionService
from vertexai.agent_engines import AdkApp

from src.archetypes.conversational.agent import root_agent
from src.archetypes.conversational.app import app as conversational_app


class TestConversationalSessionService:
    """Verify AdkApp.set_up() managed session and memory selection."""

    def test_managed_session_and_memory_when_runtime_env_set(self, monkeypatch):
        """AdkApp selects VertexAiSessionService and VertexAiMemoryBankService."""
        monkeypatch.setenv("GOOGLE_CLOUD_PROJECT", "test-project")
        monkeypatch.setenv("GOOGLE_CLOUD_AGENT_ENGINE_ID", "1234567890")
        monkeypatch.setenv("GOOGLE_CLOUD_AGENT_ENGINE_LOCATION", "us-central1")
        monkeypatch.setenv("GOOGLE_CLOUD_LOCATION", "global")

        runtime_app = AdkApp(agent=root_agent)
        runtime_app.set_up()

        session_svc = runtime_app._tmpl_attrs["session_service"]
        memory_svc = runtime_app._tmpl_attrs["memory_service"]

        assert isinstance(session_svc, VertexAiSessionService)
        assert isinstance(memory_svc, VertexAiMemoryBankService)
        assert session_svc._location == "us-central1"
        assert memory_svc._location == "us-central1"

    def test_in_memory_fallback_when_runtime_env_unset(self, monkeypatch):
        """AdkApp falls back to in-memory services when not on Agent Runtime."""
        monkeypatch.delenv("GOOGLE_CLOUD_AGENT_ENGINE_ID", raising=False)
        monkeypatch.delenv("GOOGLE_CLOUD_AGENT_ENGINE_LOCATION", raising=False)

        local_app = AdkApp(agent=root_agent)
        local_app.set_up()

        assert isinstance(
            local_app._tmpl_attrs["session_service"], InMemorySessionService
        )
        assert isinstance(
            local_app._tmpl_attrs["memory_service"], InMemoryMemoryService
        )

    def test_exported_app_does_not_override_adk_builders(self):
        """Exported app leaves builders unset so Agent Runtime manages services."""
        assert conversational_app._tmpl_attrs.get("session_service_builder") is None
        assert conversational_app._tmpl_attrs.get("memory_service_builder") is None
