# Implementation plan: GitLab CI adaptation

**Branch**: `006-gitlab-ci-adaptation` | **Date**: 2026-04-08 | **Spec**: [spec.md](spec.md)
**Input**: GitHub issue #8

## Summary

Create `.gitlab-ci.yml` that mirrors the 3 GitHub Actions workflows.
The CI scripts (`scripts/ci/*.sh`) are platform-agnostic — GitLab
CI just needs to call them with the right setup.

## Technical context

**GitLab CI**: YAML-based, uses stages (not jobs with needs).
Docker images for runners. Variables instead of secrets.

**Mapping**:

| GitHub Actions | GitLab CI |
|---------------|-----------|
| `astral-sh/setup-uv@v4` | `pip install uv` or `curl` |
| `hashicorp/setup-terraform@v3` | `hashicorp/terraform` image or `apt install` |
| `google-github-actions/auth@v2` | `gcloud auth activate-service-account` with key JSON |
| `secrets.WIF_PROVIDER` | `$GCP_SERVICE_ACCOUNT_KEY` CI/CD variable |
| `workflow_dispatch` | `when: manual` |
| `needs: [lint]` | `stage:` ordering |

## Constitution check

| Principle | Status |
|-----------|--------|
| VII. CI & Testing | ✅ Same checks, different platform |
| VI. Python/Bash | ✅ Reuses existing bash scripts |

## Files changed

| File | Action |
|------|--------|
| `.gitlab-ci.yml` | **Create** |
| `README.md` | Update CI/CD section |
