"""Sequential Workflow Template.

Demonstrates the Sequential Agent pattern where sub-agents execute
in a strict predefined order. Each agent's output is stored in session
state via output_key and can be referenced by subsequent agents using
curly-brace interpolation in their instructions.

Pattern: Agent A -> Agent B -> ... -> Agent N
Use when: multi-step pipelines, ETL-style processing, staged analysis.
"""

from google.adk.agents import LlmAgent, SequentialAgent

# --- Sub-agents ----------------------------------------------------------

summarizer = LlmAgent(
    name="summarizer",
    model="gemini-3.8-flash",
    instruction=(
        "Summarize the user's request into three concise bullet points. "
        "Output only the bullet-point summary."
    ),
    output_key="summary",
)

action_planner = LlmAgent(
    name="action_planner",
    model="gemini-3.8-flash",
    instruction=(
        "Given the following summary:\n{summary}\n\n"
        "Produce a numbered action plan with concrete next steps."
    ),
    output_key="action_plan",
)

# --- Root agent ----------------------------------------------------------

root_agent = SequentialAgent(
    name="sequential_workflow",
    description="Two-stage pipeline: summarize then plan.",
    sub_agents=[summarizer, action_planner],
)
