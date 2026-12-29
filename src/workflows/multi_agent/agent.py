"""Multi-agent A2A orchestrator.

Demonstrates a complete two-sided A2A pattern: this orchestrator
uses ``RemoteA2aAgent`` to delegate domain-specific questions to
a remote expert agent, while handling simple queries locally.

Architecture::

    User
     ↓
    multi_agent_orchestrator (LlmAgent)
     ├── remote_expert (RemoteA2aAgent → server_agent.py)
     └── local_helper (LlmAgent, handles simple queries)

Prerequisites:
    Start the server agent first::

        uvicorn src.workflows.multi_agent.server_agent:a2a_app \\
            --port 8001

    Then run this orchestrator::

        adk web src.workflows.multi_agent.agent

Use when: cross-team agent collaboration, microservice-style agent
decomposition, language-agnostic agent interop via A2A protocol.
"""

from google.adk.agents import LlmAgent
from google.adk.agents.remote_a2a_agent import RemoteA2aAgent

# --- Remote agent (consumes the A2A server) ----------------------

A2A_SERVER_URL = "http://localhost:8001"

remote_expert = RemoteA2aAgent(
    name="remote_expert",
    description=(
        "Domain expert with knowledge lookup and text "
        "summarization. Delegates to a remote A2A server. "
        "Use for factual questions and research tasks."
    ),
    agent_card=f"{A2A_SERVER_URL}/.well-known/agent-card.json",
)

# --- Local agent (handles simple queries directly) ---------------

local_helper = LlmAgent(
    name="local_helper",
    model="gemini-3.8-flash",
    instruction=(
        "You handle simple, conversational queries that do not "
        "require specialized tools or domain expertise. Greet "
        "users, answer basic questions, and provide general "
        "assistance."
    ),
    description=(
        "General-purpose assistant for simple queries that "
        "do not need domain expertise or specialized tools."
    ),
)

# --- Orchestrator ------------------------------------------------

root_agent = LlmAgent(
    name="multi_agent_orchestrator",
    model="gemini-3.8-flash",
    instruction=(
        "You are a routing orchestrator. Analyse each user "
        "request and delegate to the most appropriate agent:\n\n"
        "- **remote_expert**: For factual questions, research "
        "tasks, knowledge lookups, or text summarization. This "
        "agent has specialized tools.\n"
        "- **local_helper**: For greetings, simple questions, "
        "or conversational queries that don't need tools.\n\n"
        "Always delegate — do not answer directly."
    ),
    description=(
        "Multi-agent orchestrator that routes queries to "
        "a remote A2A expert or a local helper agent."
    ),
    sub_agents=[remote_expert, local_helper],
)
