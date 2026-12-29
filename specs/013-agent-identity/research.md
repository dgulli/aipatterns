# Research: Agent Identity Adoption

**Feature**: `013-agent-identity` | **Date**: 2026-04-24
**Source**: `specs/012-agent-platform-assessment/research.md §R2`

---

## R1: Agent Identity SDK availability

**Decision**: Use `types.IdentityType.AGENT_IDENTITY` from the installed SDK.

**Finding**: The `google-cloud-aiplatform` SDK v1.112.0+ exposes
`vertexai.types.IdentityType.AGENT_IDENTITY`. Verified in the 012 assessment quickstart.
The enum is passed in the deploy config dict as:
```python
from vertexai import types
config["identity_type"] = types.IdentityType.AGENT_IDENTITY
```
The SDK serialises this enum value when calling `client.agent_engines.create(config=config)`.

**Alternatives considered**: Passing the string `"AGENT_IDENTITY"` directly — rejected because
the typed enum is safer and IDE-friendly. Using a separate `AgentIdentityConfig` object — not
required; the flat config dict is the supported pattern per SDK docs.

---

## R2: Impact of removing service_account from deploy config

**Decision**: Remove `service_account` from the config dict and from `deploy_agent()`'s function signature entirely. Remove the `--service-account` CLI flag.

**Finding**: The `service_account` key in the deploy config is optional (guarded by `if service_account`). No caller currently passes it in CI (`deploy.yml` does not use `--service-account`). The parameter is unused in practice; its removal has zero runtime impact.

After removal, `deploy_agent.py` becomes simpler:

```python
# Before
if service_account:
    config["service_account"] = service_account

# After — nothing; AGENT_IDENTITY is already in config
```

**Alternatives considered**: Keeping `--service-account` as a deprecated no-op with a warning — rejected per Simplicity principle (III); if nothing calls it, delete it outright.

---

## R3: Terraform cascade — which files reference agent_engine_sa_email

**Decision**: Remove from all affected files atomically in one PR.

**Finding**: The `agent_engine_sa_email` output chains through six files:

| File | Change |
|------|--------|
| `terraform/modules/iam/main.tf` | Remove SA resource + 2 bindings + output |
| `terraform/modules/pattern-b-agent-engine/main.tf` | Remove variable + output |
| `terraform/environments/dev/main.tf` | Remove argument on `module.pattern_b` |
| `terraform/environments/dev/outputs.tf` | Remove `agent_engine_sa_email` output block |
| `terraform/environments/staging/main.tf` | Remove argument on `module.pattern_b` |
| `terraform/environments/staging/outputs.tf` | Remove `agent_engine_sa_email` output block |
| `terraform/environments/sandbox/main.tf` | Remove argument on `module.pattern_b` + update comments |
| `tests/integration/fixtures/shared_vpc_harness/main.tf` | Remove argument on `module.pattern_b` |

All changes must land in the same commit so `terraform validate` passes at every step.

**Risk**: The staging environment has a `terraform.tfstate` file committed to the repo (unusual). Removing the SA from the code does not corrupt the state — the next `terraform apply` will plan to destroy `agent-engine-sa` from GCP and remove the state entries. This is correct behaviour. No state migration is needed for this branch.

---

## R4: What must NOT be removed from pattern-b-agent-engine

**Decision**: Preserve all `google_project_service_identity` and related IAM bindings.

**Finding**: `pattern-b-agent-engine/main.tf` contains two conceptually distinct identity mechanisms:
1. `google_project_service_identity.aiplatform` + four IAM bindings — this is the **Vertex AI Service Agent**, needed for PSC interface networking (compute.networkUser, compute.networkAdmin, dns.peer, modelarmor.user). It is infrastructure-level; it is NOT Agent Identity.
2. `variable "agent_engine_sa_email"` + `output "agent_engine_sa_email"` — the **agent-engine-sa** pass-through, to be removed.

Removing the service identity or its IAM bindings would break PSC networking in all environments. Only the `agent_engine_sa_email` variable/output is in scope.

---

## R5: Naming scope — what changes, what stays

**Decision**: Update all human-readable descriptive text; preserve CLI flag names and GCP API resource paths.

**Finding**:

| Location | Change? | Rationale |
|----------|---------|-----------|
| `deploy_agent.py` module docstring, function docstrings, inline comments | ✅ Yes | Descriptive text |
| `run_evaluation.py` module docstring, function docstrings | ✅ Yes | Descriptive text |
| `register_agent.py` module docstring | ✅ Yes | Descriptive text |
| `scripts/README.md` prose | ✅ Yes | Descriptive text |
| `--agent-engine-id` CLI flag name in `run_evaluation.py` | ❌ No | Public interface; breaking change risk; `evaluate.yml` calls it |
| `args.agent_engine_id` variable name in `run_evaluation.py` | ❌ No | Internal; no value in changing a private variable to match a rebrand |
| `reasoning_engine_id` / `--reasoning-engine-id` in `register_agent.py` | ❌ No | GCP REST API resource path, not a branding term |
| `client.agent_engines.create(...)` SDK method call | ❌ No | SDK method name; don't shadow the API surface |

---

## R6: Contract test approach

**Decision**: Add `tests/contract/test_deploy_config.py` following the existing contract test pattern.

**Finding**: The existing contract tests (`test_model_armor_api.py`, `test_registration_api.py`) test request/response shape without live API calls. The deploy config dict is the right unit: it is the data structure passed to `client.agent_engines.create()`. A contract test can build the config and assert its shape without calling the real SDK.

The `deploy_agent()` function currently mixes argument parsing, requirements export, client creation, and config building in one function. To make it testable without mocking the entire vertexai client, extract config building to a pure helper `_build_deploy_config(...)` that returns the dict. The contract test asserts on that helper's output.

**Scope**: Extract `_build_deploy_config` as an internal helper in `deploy_agent.py`. This is the minimal refactor needed to enable testing. It does not change the function's external behaviour.

---

## R7: Unit test update scope

**Decision**: Update `tests/unit/test_deploy.py` to add a test for `_build_deploy_config` and remove any coverage of the now-deleted `service_account` parameter path.

**Finding**: `test_deploy.py` currently only tests `export_requirements`. No existing tests cover the `service_account` config path (the function currently guards it with `if service_account:`). So there's nothing to remove — only a new test to add for `_build_deploy_config`.
