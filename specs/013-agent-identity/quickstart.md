# Quickstart: Verify Agent Identity Adoption

**Feature**: `013-agent-identity` | **Time**: ~10 minutes
**Prerequisites**: `uv`, `terraform` CLI, branch `013-agent-identity` checked out

---

## §1. Confirm Agent Identity enum is available

```bash
uv run python -c "
from vertexai import types
print('AGENT_IDENTITY:', types.IdentityType.AGENT_IDENTITY)
"
```

Expected: prints `IdentityType.AGENT_IDENTITY` without error.

---

## §2. Confirm deploy script no longer accepts --service-account

```bash
uv run python scripts/deploy_agent.py --help
```

Expected: `--service-account` does NOT appear in the help output. `--network-attachment` still appears.

---

## §3. Confirm deploy script help says "Agent Runtime"

```bash
uv run python scripts/deploy_agent.py --help | grep -i "agent"
```

Expected: output contains "Agent Runtime", not "Agent Engine".

---

## §4. Confirm contract test passes (no live GCP required)

```bash
uv run pytest tests/contract/test_deploy_config.py -v
```

Expected: all five contract tests pass.

---

## §5. Confirm terraform validate on all modified Terraform targets

```bash
# IAM module
terraform -chdir=terraform/modules/iam init -backend=false -input=false
terraform -chdir=terraform/modules/iam validate

# Pattern-B module
terraform -chdir=terraform/modules/pattern-b-agent-engine init -backend=false -input=false
terraform -chdir=terraform/modules/pattern-b-agent-engine validate

# Dev environment
terraform -chdir=terraform/environments/dev init -backend=false -input=false
terraform -chdir=terraform/environments/dev validate

# Sandbox environment
terraform -chdir=terraform/environments/sandbox init -backend=false -input=false
terraform -chdir=terraform/environments/sandbox validate
```

Expected: `Success! The configuration is valid.` for each.

---

## §6. Confirm full test suite is green

```bash
uv run pytest tests/ -v --tb=short -x
```

Expected: all tests pass; no regressions.

---

## §7. Confirm agent-engine-sa is gone from IAM module

```bash
grep -n "agent.engine.sa\|agent_engine_sa\|agent-engine-sa" terraform/modules/iam/main.tf
```

Expected: no output (zero matches).

---

## Findings log

| Step | Expected | Actual | Action |
|------|----------|--------|--------|
| §1 SDK enum | AGENT_IDENTITY available | | |
| §2 --help flag absent | No --service-account | | |
| §3 naming | "Agent Runtime" in help | | |
| §4 contract tests | 5/5 pass | | |
| §5 terraform validate | All pass | | |
| §6 full suite | All pass | | |
| §7 SA grep | 0 matches | | |
