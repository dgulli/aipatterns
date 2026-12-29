"""Agent Runtime entrypoint wrapping the verification archetype in AdkApp."""

from vertexai.agent_engines import AdkApp

from src.archetypes.verification.agent import root_agent

app = AdkApp(agent=root_agent)
