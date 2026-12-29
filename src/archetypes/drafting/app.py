"""Agent Runtime entrypoint wrapping the drafting archetype in AdkApp."""

from vertexai.agent_engines import AdkApp

from src.archetypes.drafting.agent import root_agent

app = AdkApp(agent=root_agent)
