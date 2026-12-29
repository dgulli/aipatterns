"""Agent Runtime entrypoint wrapping the foundational archetype in AdkApp."""

from vertexai.agent_engines import AdkApp

from src.archetypes.foundational.agent import root_agent

app = AdkApp(agent=root_agent)
