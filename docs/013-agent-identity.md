# Agent Identity adoption

**Branch**: `013-agent-identity` | **Issue**: item #34 | **Date**: 2026-04-24

## Overview

This branch removes the shared `agent-engine-sa` service account from the Vertex AI Agent Runtime deploy path and replaces it with platform-managed Agent Identity. Agent Identity is a GA feature (November 2025) that auto-provisions a per-agent SPIFFE identity (`spiffe://agents.global.org-{ORG_ID}.system.id.goog/...`) with X.509 certificates rotated every 24 hours.

The change reduces IAM surface, eliminates a long-lived credential that serves no purpose once Agent Identity is the default, and simplifies the Terraform module graph.

---

## Why this change was made

Before this branch, every agent deployment required a custom service account (`agent-engine-sa`) to be:

1. Created by Terraform in `terraform/modules/iam/main.tf`
2. Granted `roles/aiplatform.user` and `roles/storage.objectViewer` at the project level
3. Threaded as an email string through `pattern-b-agent-engine`, all three root environments (`dev`, `staging`, `sandbox`), the `shared_vpc_harness` test fixture, and the deploy script

Agent Identity replaces this entire chain. The platform issues a unique SPIFFE identity per agent with short-lived X.509 credentials — no service account, no IAM binding management, no long-lived key material.

Keeping `agent-engine-sa` after Agent Identity became GA created unnecessary IAM surface (two project-level IAM bindings), Terraform complexity (an output cascading through eight files), and a credential that was never referenced by CI or any caller.

---

## Architecture: before and after

### Before

```mermaid
flowchart TD
    A["deploy_agent.py\nconfig[service_account] = agent-engine-sa@PROJECT"] --> B

    subgraph B["terraform/modules/iam/main.tf"]
        B1["google_service_account.agent_engine\n(creates agent-engine-sa)"]
        B2["google_project_iam_member.agent_engine_ai_user\n(roles/aiplatform.user)"]
        B3["google_project_iam_member.agent_engine_storage\n(roles/storage.objectViewer)"]
        B4["output: agent_engine_sa_email"]
    end

    B4 --> C

    subgraph C["terraform/modules/pattern-b-agent-engine/main.tf"]
        C1["variable agent_engine_sa_email (required)"]
        C2["output agent_engine_sa_email"]
    end

    C2 --> D1["environments/dev/main.tf\n+ dev/outputs.tf"]
    C2 --> D2["environments/staging/main.tf\n+ staging/outputs.tf"]
    C2 --> D3["environments/sandbox/main.tf"]
    C2 --> D4["fixtures/shared_vpc_harness/main.tf"]
```

### After

```mermaid
flowchart TD
    A["deploy_agent.py\nconfig[identity_type] = AGENT_IDENTITY"] --> B["Vertex AI platform\nauto-provisions per-agent SPIFFE identity\n(X.509, 24h rotation)"]

    subgraph IAM["terraform/modules/iam/main.tf"]
        I1["google_service_account.mcp_server ✓"]
        I2["google_service_account.ci_pipeline ✓"]
        I3["agent_engine SA removed ✗"]
    end

    subgraph PB["terraform/modules/pattern-b-agent-engine/main.tf"]
        P1["google_project_service_identity.aiplatform\n(Vertex AI Service Agent — PSC networking) ✓"]
        P2["vertex_ai_service_agent_* IAM bindings ✓"]
        P3["agent_engine_sa_email variable/output removed ✗"]
    end

    subgraph Envs["Environments and fixtures"]
        E1["dev, staging, sandbox main.tf\n(agent_engine_sa_email arg removed) ✗"]
        E2["dev/outputs.tf, staging/outputs.tf\n(agent_engine_sa_email output removed) ✗"]
        E3["shared_vpc_harness/main.tf\n(agent_engine_sa_email arg removed) ✗"]
    end
```

**Important distinction**: `google_project_service_identity.aiplatform` and its four PSC IAM bindings in `pattern-b-agent-engine` are preserved. These provision the **Vertex AI Service Agent** for Private Service Connect networking — a different identity mechanism from Agent Identity. Removing them would break PSC network attachment in all environments.

---

## What changed

### Python scripts

| File | Change |
|------|--------|
| `scripts/deploy_agent.py` | Added `identity_type = types.IdentityType.AGENT_IDENTITY` to deploy config; removed `service_account` parameter and `--service-account` CLI argument; extracted `_build_deploy_config()` pure helper for testability; updated docstrings to say "Agent Runtime" |
| `scripts/run_evaluation.py` | Updated module docstring: "Agent Engine" → "Agent Runtime" |
| `scripts/register_agent.py` | Updated module docstring: "Agent Engine" → "Agent Runtime" |
| `scripts/README.md` | Updated prose descriptions to say "Agent Runtime" |

**Not renamed** (backward compatibility):
- `--agent-engine-id` CLI flag in `run_evaluation.py` — used by `evaluate.yml`
- `reasoningEngines` API path in `register_agent.py` — GCP REST resource name

### Terraform modules

| File | Change |
|------|--------|
| `terraform/modules/iam/main.tf` | Removed `google_service_account.agent_engine`, two IAM member bindings, and `output "agent_engine_sa_email"` |
| `terraform/modules/pattern-b-agent-engine/main.tf` | Removed `variable "agent_engine_sa_email"` and `output "agent_engine_sa_email"` |

### Terraform environments and fixtures

| File | Change |
|------|--------|
| `terraform/environments/dev/main.tf` | Removed `agent_engine_sa_email` argument from `module "pattern_b"` |
| `terraform/environments/dev/outputs.tf` | Removed `agent_engine_sa_email` output block |
| `terraform/environments/staging/main.tf` | Removed `agent_engine_sa_email` argument from `module "pattern_b"` |
| `terraform/environments/staging/outputs.tf` | Removed `agent_engine_sa_email` output block |
| `terraform/environments/sandbox/main.tf` | Removed `agent_engine_sa_email` argument from `module "pattern_b"` |
| `tests/integration/fixtures/shared_vpc_harness/main.tf` | Removed `agent_engine_sa_email` argument from `module "pattern_b"` |

### Tests

| File | Change |
|------|--------|
| `tests/contract/test_deploy_config.py` | New — five contract tests validating deploy config shape: `identity_type` present, `service_account` absent, all required keys present, PSC config conditional on network attachment |
| `tests/unit/test_deploy.py` | Added `TestBuildDeployConfig` class covering `_build_deploy_config()` helper |

---

## Infrastructure impact

**No `terraform apply` is required on this branch.** All changes are code-only. On the next `terraform apply` in any environment, Terraform will plan to:

- Destroy `google_service_account.agent-engine-sa` from GCP
- Remove the two associated IAM member bindings
- Remove these resources from state

This is the expected and correct behavior. No state migration is needed.

---

## Verification

Run the quickstart at `specs/013-agent-identity/quickstart.md` to verify all changes are correct. Key checks:

```bash
# 1. SDK enum is available
uv run python -c "from vertexai import types; print(types.IdentityType.AGENT_IDENTITY)"

# 2. --service-account flag is gone
uv run python scripts/deploy_agent.py --help | grep service-account  # no output expected

# 3. Contract tests pass
uv run pytest tests/contract/test_deploy_config.py -v

# 4. No agent-engine-sa references in IAM module
grep -n "agent.engine.sa\|agent_engine_sa\|agent-engine-sa" terraform/modules/iam/main.tf

# 5. Full suite green
uv run pytest tests/ -v --tb=short -x
```

---

## Related documents

- Spec: `specs/013-agent-identity/spec.md`
- Plan: `specs/013-agent-identity/plan.md`
- Research: `specs/013-agent-identity/research.md`
- Deploy config contract: `specs/013-agent-identity/contracts/deploy-config-contract.md`
- Assessment that identified this change: `specs/012-agent-platform-assessment/research.md §R2`
