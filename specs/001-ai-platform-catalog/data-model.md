# Data Model: AI Platform & Catalog

**Date**: 2026-03-27

## Entities

### Agent

An ADK-based agent with a prompt, tools, and workflow deployed to
Agent Engine.

| Field | Type | Description |
|-------|------|-------------|
| name | string | Human-readable agent name |
| agent_id | string | Agent Engine resource ID (reasoningEngine ID) |
| project_id | string | GCP project ID |
| region | string | GCP region (default: australia-southeast1) |
| entrypoint_module | string | Python module path (e.g., `agents.research.agent`) |
| entrypoint_object | string | Object name (e.g., `root_agent`) |
| workflow_type | enum | sequential, loop, parallel, multi_agent, mcp |
| archetype | string | Optional: drafting, research, foundational, conversational, verification |
| tools | list[string] | Tool references (MCP servers, API tools, etc.) |
| model | string | Gemini model version |
| min_instances | int | Minimum scaling instances |
| max_instances | int | Maximum scaling instances |

### Pattern

A reusable Terraform + Python deployment template.

| Field | Type | Description |
|-------|------|-------------|
| pattern_id | string | Pattern identifier (e.g., pattern-b, pattern-c) |
| name | string | Human-readable name |
| description | string | What the pattern deploys |
| terraform_module_path | string | Path to Terraform module |
| python_src_path | string | Path to Python source code |
| required_apis | list[string] | GCP APIs that must be enabled |
| required_roles | list[string] | IAM roles needed |

### MCP Server

An MCP server deployed to Cloud Run for external data access.

| Field | Type | Description |
|-------|------|-------------|
| server_name | string | MCP server identifier |
| connector_type | string | e.g., sharepoint, api, database |
| cloud_run_service | string | Cloud Run service name |
| region | string | Deployment region |
| transport | string | streamable_http (default) |
| auth_method | string | wif, service_account, oauth |
| tools | list[dict] | MCP tool definitions exposed |

### Model Armor Template

Configuration for prompt/response sanitization.

| Field | Type | Description |
|-------|------|-------------|
| template_id | string | Template identifier |
| region | string | Regional endpoint location |
| rai_filters | list[dict] | RAI filter types + confidence levels |
| jailbreak_enabled | bool | Jailbreak detection on/off |
| jailbreak_confidence | string | Confidence level |
| malicious_uri_enabled | bool | URI checking on/off |
| sdp_config | string | basic or advanced |

### Evaluation Test Case

A test case for agent evaluation in CI.

| Field | Type | Description |
|-------|------|-------------|
| test_id | string | Unique test identifier |
| agent_name | string | Target agent |
| input_prompt | string | Consistent input to send |
| expected_criteria | dict | Output validation rules |
| timeout_seconds | int | Max wait time |

## Relationships

```
Pattern (1) --deploys--> (N) Agent
Agent (N) --uses--> (N) MCP Server
Agent (1) --sanitized-by--> (1) Model Armor Template
Agent (1) --registered-in--> (1) Gemini Enterprise App
Agent (N) --validated-by--> (N) Evaluation Test Case
Archetype (1) = Agent + Prompt + Tools + Workflow
```

## State Transitions

### Agent Lifecycle

```
DEVELOPING → TESTED → DEPLOYED → REGISTERED → ACTIVE
                                              ↓
                                          DEREGISTERED → DELETED
```

### CI Pipeline State

```
LINT → TEST → SECURITY_SCAN → TF_PLAN → TF_APPLY → DEPLOY → REGISTER → VERIFY
  ↓      ↓        ↓              ↓
FAIL   FAIL     FAIL           FAIL (blocks further stages)
```
