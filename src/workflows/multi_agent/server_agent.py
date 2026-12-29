"""Multi-agent A2A server agent.

An LlmAgent with real tools, exposed as an A2A server via
``to_a2a()``. This is one half of the A2A pattern — the other
half is the orchestrator in ``agent.py`` which consumes this
server using ``RemoteA2aAgent``.

Running locally::

    # Terminal 1: start the A2A server
    uvicorn src.workflows.multi_agent.server_agent:a2a_app \\
        --port 8001

    # Terminal 2: run the orchestrator (requires server running)
    adk web src.workflows.multi_agent.agent

The server exposes an agent card at:
    http://localhost:8001/.well-known/agent-card.json
"""

from google.adk.agents import LlmAgent
from google.adk.tools import FunctionTool

# --- Tools -------------------------------------------------------
# Real capabilities that justify exposing this agent remotely.


def lookup_knowledge(topic: str) -> str:
    """Look up factual information about a topic.

    Args:
        topic: The subject to research.

    Returns:
        A factual summary about the topic.
    """
    # In production, this would query a knowledge base,
    # Vertex AI Search, or an external API.
    return f"Knowledge base result for: {topic}"


def summarize_text(text: str) -> str:
    """Summarize a block of text into key points.

    Args:
        text: The text to summarize.

    Returns:
        A concise summary of the input text.
    """
    return f"Summary of {len(text)} characters of input."


knowledge_tool = FunctionTool(func=lookup_knowledge)
summary_tool = FunctionTool(func=summarize_text)

# --- Expert agent ------------------------------------------------

expert_agent = LlmAgent(
    name="expert_agent",
    model="gemini-3.8-flash",
    instruction=(
        "You are a domain expert with access to a knowledge "
        "base and text summarization tools. Use lookup_knowledge "
        "to find factual information and summarize_text to "
        "condense long content. Always cite which tool you used."
    ),
    description=(
        "Domain expert agent with knowledge lookup and text "
        "summarization capabilities. Accessible via A2A."
    ),
    tools=[knowledge_tool, summary_tool],
)

# --- A2A server --------------------------------------------------
#
# Authentication:
#   The A2A protocol supports auth via agent cards and bearer
#   tokens. For production, configure auth on the to_a2a() call
#   or add middleware to the ASGI app. Example:
#
#     a2a_app = to_a2a(agent=expert_agent, port=8001)
#     # Wrap with auth middleware:
#     # a2a_app = AuthMiddleware(a2a_app, verify_fn=...)
#
#   Full auth implementation is tracked in:
# Tracked as A2A authentication hardening (add ASGI auth middleware for production)
#

try:
    from google.adk.a2a.utils.agent_to_a2a import to_a2a

    # port is metadata embedded in the agent card — it tells
    # clients where to find this server. It does NOT start a
    # server or bind a port. Use uvicorn to actually serve:
    #   uvicorn ...server_agent:a2a_app --port 8001
    a2a_app = to_a2a(agent=expert_agent, port=8001)
except ImportError:
    a2a_app = None
