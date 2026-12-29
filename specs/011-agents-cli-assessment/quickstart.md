# Quickstart: Reproduce the `agents-cli` Assessment

**Feature**: `011-agents-cli-assessment`
**Audience**: Developer verifying the findings in `research.md` OR re-running the assessment after an `agents-cli` release.
**Time-box**: 30 minutes.
**Prerequisites**: `uv` (0.4+), `gh`, `terraform` (1.5+), `diff`, `find`.

The goal is to let a reader check our claims in `research.md` against a live scaffold of `google-agents-cli`. Nothing below modifies this repo.

## 1. Install `agents-cli` in a throwaway directory

```bash
mkdir -p /tmp/agents-cli-assessment
cd /tmp/agents-cli-assessment

# Install the CLI (uses pyenv/uv-managed Python; does not touch repo deps)
uvx google-agents-cli info
# Should print the version (expected: 0.1.x). Run `uvx google-agents-cli setup` to install
# skills into your coding-assistant config — this IS the one thing we actually
# recommend adopting from research.md R7.
```

## 2. Scaffold a reference project matching our deployment target

```bash
cd /tmp/agents-cli-assessment

uvx google-agents-cli scaffold create aipatterns-ref \
  --agent foundational \
  --deployment-target agent_runtime \
  --region australia-southeast1 \
  --prototype

cd aipatterns-ref
```

**What to expect**: a new project at `/tmp/agents-cli-assessment/aipatterns-ref/` with `app/`, `tests/`, and deployment scaffolding. The `--prototype` flag skips CI/CD setup (safe for a reproduction — we're not deploying anything).

## 3. Enumerate the generated Terraform

```bash
cd /tmp/agents-cli-assessment/aipatterns-ref

# If you added --prototype above, Terraform may not be present. Add it now:
uvx google-agents-cli scaffold enhance . \
  --deployment-target agent_runtime \
  --cicd-runner github_actions \
  --region australia-southeast1

find deployment/terraform -name '*.tf' -type f | sort
```

**Cross-reference**: Every `.tf` file listed corresponds to a `PARTIAL` or `NONE` coverage entry in `research.md §R3`. Claims to verify:

- No file under `deployment/terraform/single-project/` declares a `google_compute_subnetwork` with `purpose = "PRIVATE"` referencing a host-project VPC.
- No file declares a `google_dns_managed_zone` with `visibility = "private"` in a *different* project from the root module's `project_id`.
- No file declares `google_compute_firewall` on a VPC in a host project.
- No file declares `google_access_context_manager_service_perimeter` (VPC-SC).
- No file declares `google_model_armor_template` or any Model Armor floor-settings config.
- No file declares `google_network_security_gateway_security_policy` (Secure Web Proxy).
- No file declares `google_kms_key_ring` / `google_kms_crypto_key` (CMEK).

Commands to verify quickly:

```bash
grep -rEn 'google_compute_subnetwork|purpose *= *"PRIVATE"' deployment/terraform/ || echo "NONE — matches R3"
grep -rEn 'google_access_context_manager_service_perimeter' deployment/terraform/ || echo "NONE — matches R3"
grep -rEn 'google_model_armor_template' deployment/terraform/ || echo "NONE — matches R3"
grep -rEn 'google_kms_crypto_key' deployment/terraform/ || echo "NONE — matches R3"
grep -rEn 'google_network_security_gateway_security_policy' deployment/terraform/ || echo "NONE — matches R3"
```

Each grep should output `NONE — matches R3`. If any returns a match, update R3's coverage column for the relevant module and document the new finding.

## 4. Compare command-flag surfaces

```bash
cd /path/to/AIPatterns

# Our deploy script's flags
python scripts/deploy_agent.py --help 2>&1 | head -40

# agents-cli's deploy flags
cd /tmp/agents-cli-assessment/aipatterns-ref
uv run -m app.app_utils.deploy --help 2>&1 | head -40
```

Compare against `research.md §R2`. Every row claim (flag exists / doesn't exist / maps to) should reconcile with what you see.

## 5. Verify the scaffold's CI runners

```bash
cd /tmp/agents-cli-assessment/aipatterns-ref
uvx google-agents-cli infra cicd --help 2>&1 | grep -A1 'cicd-runner' | head -5
```

**Expected**: two valid values — `github_actions` and `cloud_build`. No `gitlab_ci`. Confirms R6 claim.

## 6. Teardown

```bash
rm -rf /tmp/agents-cli-assessment
```

No cloud resources were provisioned at any point — `--prototype` + `scaffold` operations are local-only.

## 7. If any finding is wrong

Open a new feature branch (`012-agents-cli-reassessment` or similar) and re-run the whole assessment against the new `agents-cli` version. Do NOT silently amend `research.md` on this branch — the point of a feature branch is that each assessment is a standalone, versioned record.

## Reference

- [`research.md`](./research.md) — the full assessment + recommendation
- [`plan.md`](./plan.md) — context and constitution check
- [`contracts/agents-cli-interface.md`](./contracts/agents-cli-interface.md) — the pinned interface we're evaluating against
- Upstream: <https://github.com/google/agents-cli> — check for newer `google-agents-cli` releases that trigger revisit per `research.md §R9`
