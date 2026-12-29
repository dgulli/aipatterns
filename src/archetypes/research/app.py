"""Agent Runtime entrypoint wrapping the research archetype in AdkApp."""

from vertexai.agent_engines import AdkApp

from src.archetypes.research.agent import root_agent

app = AdkApp(agent=root_agent)
