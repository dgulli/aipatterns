# Security Policy

## Scope

This repository is a reference architecture and sample implementation for building enterprise AI agent platforms on Google Cloud Platform. It is **not** a production-ready deployment out of the box—adapt IAM policies, VPC Service Controls perimeters, Model Armor thresholds, and secret management to your organization's threat model and compliance requirements before deploying into production.

## Security Hygiene

- Never commit GCP project numbers, organization IDs, billing account IDs, service account keys, API keys, or tenant secrets to this repository.
- Use Workload Identity Federation (WIF) for CI/CD and external SaaS authentication (such as Microsoft Entra ID / SharePoint) instead of static JSON keys.
- Use GCP Secret Manager for all runtime secrets.

## Reporting a Vulnerability

If you discover a security vulnerability in the reference Terraform modules, CI guardrails, or Python implementations:

1. **Do not** open a public issue with exploit details.
2. Use GitHub's **Private Vulnerability Reporting** ("Report a vulnerability" under the Security tab) on this repository.
3. Include a clear description of the issue, affected files, and reproduction steps.

You can expect an acknowledgment within 5 business days.
