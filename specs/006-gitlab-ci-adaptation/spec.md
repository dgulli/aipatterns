# Feature specification: GitLab CI adaptation

**Feature Branch**: `006-gitlab-ci-adaptation`
**Created**: 2026-04-08
**Status**: Draft
**Input**: GitHub issue #8

## Scope

Create `.gitlab-ci.yml` mirroring the 3 GitHub Actions workflows.
The existing `scripts/ci/*.sh` are platform-agnostic and will be
reused — the GitLab CI file orchestrates them.

## User stories

### US1 — CI pipeline on GitLab (Priority: P1)

A developer pushes code and GitLab CI runs the same checks as
GitHub Actions: lint, guardrails, test, terraform validate.

**Acceptance**: `.gitlab-ci.yml` has stages matching ci.yml jobs.
`scripts/ci/*.sh` used by both platforms.

### US2 — Deploy pipeline on GitLab (Priority: P2)

A developer manually triggers a deploy pipeline on GitLab that
runs terraform apply, deploys an agent, and registers it.

**Acceptance**: Deploy stage matches deploy.yml with manual trigger
and environment variables.

### US3 — Documentation (Priority: P2)

README documents how to use either GitHub Actions or GitLab CI.

**Acceptance**: README CI/CD section covers both platforms.

## Requirements

- **FR-001**: `.gitlab-ci.yml` MUST have stages for lint, guardrails,
  test, terraform-validate, terraform-plan.
- **FR-002**: Deploy and evaluate stages MUST be manual triggers.
- **FR-003**: `scripts/ci/*.sh` MUST be used by both platforms.
- **FR-004**: GCP auth MUST use service account key variable
  (`GCP_SERVICE_ACCOUNT_KEY`) for GitLab.
- **FR-005**: README MUST document both CI platforms.

## Success criteria

- **SC-001**: `.gitlab-ci.yml` is valid YAML.
- **SC-002**: All CI stages map 1:1 to GitHub Actions jobs.
- **SC-003**: README has updated CI/CD section.
