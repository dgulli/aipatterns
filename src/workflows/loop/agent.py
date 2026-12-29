"""Loop Workflow Template.

Demonstrates the Loop Agent pattern where sub-agents execute repeatedly
until an exit condition is met or max_iterations is reached.  The exit
condition is triggered when a sub-agent calls the built-in ``exit_loop``
tool, which sets ``escalate=True`` on the tool context.

Pattern: (Agent A -> Agent B) x N  — stop when exit_loop is called
Use when: iterative refinement, self-correcting pipelines, polling.
"""

from google.adk.agents import LlmAgent, LoopAgent
from google.adk.tools import exit_loop

# --- Sub-agents ----------------------------------------------------------

drafter = LlmAgent(
    name="drafter",
    model="gemini-3.8-flash",
    instruction=(
        "Write or revise a short paragraph about the user's topic. "
        "If reviewer feedback exists, incorporate it:\n{feedback}"
    ),
    output_key="current_draft",
)

reviewer = LlmAgent(
    name="reviewer",
    model="gemini-3.8-flash",
    instruction=(
        "Review this draft:\n{current_draft}\n\n"
        "If it is clear, concise, and accurate, call the exit_loop tool "
        "to finish. Otherwise provide brief feedback for improvement."
    ),
    tools=[exit_loop],
    output_key="feedback",
)

# --- Root agent ----------------------------------------------------------

root_agent = LoopAgent(
    name="loop_workflow",
    description="Iteratively drafts and reviews content until quality is acceptable.",
    sub_agents=[drafter, reviewer],
    max_iterations=5,
)
