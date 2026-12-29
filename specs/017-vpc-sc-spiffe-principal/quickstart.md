# Quickstart Verification: VPC-SC SPIFFE Principal

**Branch**: `017-vpc-sc-spiffe-principal`
**Date**: 2026-04-25

These steps verify the implementation without requiring live GCP credentials.

---

## Prerequisites

- `terraform` CLI installed (`terraform version` >= 1.5)
- `uv` installed and `uv sync` run from repo root
- On branch `017-vpc-sc-spiffe-principal`

---

## Step 1 — Terraform validate on vpc-sc module

```bash
cd terraform/modules/vpc-sc
terraform init -backend=false -input=false
terraform validate
```

**Expected**: `Success! The configuration is valid.`

---

## Step 2 — Terraform validate on dev environment

```bash
cd terraform/environments/dev
terraform init -backend=false -input=false
terraform validate
```

**Expected**: `Success! The configuration is valid.`

---

## Step 3 — Terraform validate on staging environment

```bash
cd terraform/environments/staging
terraform init -backend=false -input=false
terraform validate
```

**Expected**: `Success! The configuration is valid.`

---

## Step 4 — Terraform fmt check

```bash
terraform fmt -check -recursive terraform/
```

**Expected**: No output (all files formatted correctly).

---

## Step 5 — Integration test (no GCP credentials required)

```bash
uv run pytest tests/integration/test_vpc_sc_spiffe.py -v
```

**Expected**:
- `test_validates_without_principals` — PASSED
- `test_dynamic_block_absent_when_empty_list` — PASSED
- `test_variable_declared` — PASSED
- `test_dev_environment_has_agent_identity_principals_variable` — PASSED
- `test_staging_environment_has_agent_identity_principals_variable` — PASSED

---

## Step 6 — Full test suite

```bash
uv run pytest tests/ -v --ignore=tests/integration/test_sandbox_environment.py
```

**Expected**: All previously passing tests still pass. No regressions.

---

## Step 7 — Ruff check

```bash
uv run ruff check . && uv run ruff format --check .
```

**Expected**: No output (no errors or formatting issues).
