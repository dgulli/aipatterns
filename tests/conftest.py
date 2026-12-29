"""Shared test fixtures."""

import os
from unittest.mock import MagicMock

import pytest
import vertexai
from google.auth.credentials import AnonymousCredentials

# Ensure AUTH_DISABLED for all tests
os.environ["AUTH_DISABLED"] = "1"

# Initialize Vertex AI with anonymous credentials so AdkApp(...) and other
# real SDK imports succeed on credential-free CI runners (e.g. GitHub Actions).
vertexai.init(
    project="test-project",
    location="us-central1",
    credentials=AnonymousCredentials(),
)


@pytest.fixture
def mock_agent(monkeypatch):
    """Mock Agent Runtime exposing the real AdkApp method contract."""
    agent = MagicMock()

    session_dict = {"id": "test-session-123", "state": {"artifacts": []}}
    agent.create_session.return_value = session_dict
    agent.get_session.return_value = session_dict
    agent.stream_query.return_value = iter(
        [{"content": {"parts": [{"text": "Agent response text"}]}}]
    )

    # Patch get_agent everywhere it's imported
    _fake = lambda client=None: agent  # noqa: E731
    monkeypatch.setattr("src.integrations.common.get_agent", _fake)
    monkeypatch.setattr("src.integrations.generic_ui.app.get_agent", _fake)
    monkeypatch.setattr("src.integrations.headless.handler.get_agent", _fake)

    return agent
