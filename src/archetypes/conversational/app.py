"""Agent Runtime entrypoint wrapping the conversational archetype in AdkApp.

Do not pass custom session_service_builder or memory_service_builder overrides
here: AdkApp.set_up() automatically selects VertexAiSessionService and
VertexAiMemoryBankService when Agent Runtime sets GOOGLE_CLOUD_AGENT_ENGINE_ID
and GOOGLE_CLOUD_AGENT_ENGINE_LOCATION, and falls back to in-memory services
locally.
"""

from vertexai.agent_engines import AdkApp

from src.archetypes.conversational.agent import root_agent

app = AdkApp(agent=root_agent)
