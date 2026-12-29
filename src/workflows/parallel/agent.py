"""Parallel Workflow Template.

Demonstrates the Parallel Agent pattern where multiple sub-agents run
concurrently.  Each sub-agent writes its result to a distinct output_key
in session state so an optional downstream agent can aggregate the results.

Pattern: Agent A | Agent B | Agent C  (concurrent)
Use when: independent research streams, fan-out data collection,
          concurrent API calls that can be merged later.
"""

from google.adk.agents import LlmAgent, ParallelAgent, SequentialAgent

# --- Parallel sub-agents -------------------------------------------------

pros_agent = LlmAgent(
    name="pros_analyst",
    model="gemini-3.8-flash",
    instruction=(
        "List the top advantages / pros of the topic provided by the user. "
        "Be concise — use bullet points."
    ),
    output_key="pros",
)

cons_agent = LlmAgent(
    name="cons_analyst",
    model="gemini-3.8-flash",
    instruction=(
        "List the top disadvantages / cons of the topic provided by the user. "
        "Be concise — use bullet points."
    ),
    output_key="cons",
)

trends_agent = LlmAgent(
    name="trends_analyst",
    model="gemini-3.8-flash",
    instruction=(
        "Describe the current trends and future outlook for the topic "
        "provided by the user. Be concise."
    ),
    output_key="trends",
)

# --- Fan-out stage -------------------------------------------------------

parallel_research = ParallelAgent(
    name="parallel_research",
    description="Runs three analysis streams concurrently.",
    sub_agents=[pros_agent, cons_agent, trends_agent],
)

# --- Aggregator (optional downstream stage) ------------------------------

aggregator = LlmAgent(
    name="aggregator",
    model="gemini-3.8-flash",
    instruction=(
        "Combine the following research into a single executive summary:\n\n"
        "**Pros:**\n{pros}\n\n"
        "**Cons:**\n{cons}\n\n"
        "**Trends:**\n{trends}"
    ),
    output_key="executive_summary",
)

# --- Root agent ----------------------------------------------------------
# SequentialAgent wraps parallel fan-out + aggregation into one pipeline.

root_agent = SequentialAgent(
    name="parallel_workflow",
    description="Fan-out parallel research followed by aggregation.",
    sub_agents=[parallel_research, aggregator],
)
