"""Graph Workflow Template (ADK 2.0 Workflow Runtime).

Demonstrates ADK 2.0's declarative graph-based workflow engine (`Workflow`),
combining LLM reasoning nodes (`Agent`) with deterministic Python routing
functions and explicit edge transitions.

In ADK 2.0+, `Workflow` supersedes legacy `SequentialAgent`, `ParallelAgent`,
and `LoopAgent` for deterministic multi-step and branching processes.
"""

import re

from google.adk import Agent, Event, Workflow

classifier_agent = Agent(
    name="request_classifier",
    model="gemini-3.8-flash",
    description="Classifies incoming financial services requests for routing.",
    instruction=(
        "Classify the user request into exactly one category: "
        "COMPLIANCE, OPERATIONS, or GENERAL. "
        "Respond with only the category label."
    ),
)


_ROUTE_PATTERN = re.compile(r"\b(COMPLIANCE|OPERATIONS|GENERAL)\b")


def route_request(node_input: str) -> Event:
    """Deterministically route to a specialist branch based on classification."""
    match = _ROUTE_PATTERN.search((node_input or "").upper())
    label = match.group(1) if match else "GENERAL"
    return Event(route=[label])


compliance_agent = Agent(
    name="compliance_specialist",
    model="gemini-3.8-flash",
    description="Handles regulatory and policy compliance inquiries.",
    instruction=(
        "Provide concise, policy-grounded guidance for regulated financial "
        "services governance and control questions."
    ),
)

operations_agent = Agent(
    name="operations_specialist",
    model="gemini-3.8-flash",
    description="Handles platform and operational workflow inquiries.",
    instruction=(
        "Provide structured operational guidance covering deployment, "
        "observability, and incident runbooks."
    ),
)

general_agent = Agent(
    name="general_assistant",
    model="gemini-3.8-flash",
    description="Handles general enterprise inquiries.",
    instruction="Answer the user's request clearly and concisely.",
)


def format_completion(node_input: str) -> Event:
    """Deterministic post-processing node without an extra LLM call."""
    return Event(message=str(node_input).strip())


root_agent = Workflow(
    name="graph_routing_workflow",
    edges=[
        ("START", classifier_agent, route_request),
        (
            route_request,
            {
                "COMPLIANCE": compliance_agent,
                "OPERATIONS": operations_agent,
                "GENERAL": general_agent,
            },
        ),
        (compliance_agent, format_completion),
        (operations_agent, format_completion),
        (general_agent, format_completion),
    ],
)
