---
path: src/finops
purpose: FinOps utilities for Vertex AI cost management, including the google-genai ContextCacheManager with regional availability guards.
languages: [python]
entry_points:
  - kind: import
    name: src.finops.context_cache.ContextCacheManager
    example: "from src.finops.context_cache import ContextCacheManager"
depends_on:
  - google-genai
related:
  - src
  - terraform/modules/finops-guardrails
  - tests/unit
generated_by: technical-writer:technical-writer
generated_at: 2026-12-27
---

# FinOps Utilities

## Purpose

This package provides Python FinOps utilities complementing `terraform/modules/finops-guardrails/`. It currently exposes `ContextCacheManager`, a CRUD lifecycle wrapper around the `google-genai` SDK (`client.caches`) with token-minimum validation (4,096 tokens) and explicit regional availability guards for Australian regions (`australia-southeast1`, `australia-southeast2`). Use `location="global"` for Gemini 3.x explicit caching.

## Contents

| File / Subfolder | Kind | Description |
|------------------|------|-------------|
| `context_cache.py` | python | Implements `ContextCacheManager`, `ContextCacheUnavailableError`, and `ContextCacheTooSmallError` using `google.genai.Client(vertexai=True, ...)`. |
| `__init__.py` | package init | Marks `src/finops` as an importable Python package. |

## Usage

```python
from src.finops.context_cache import ContextCacheManager

mgr = ContextCacheManager(project="my-gcp-project", location="global")
cache_name = mgr.create_cache(
    model="gemini-3.8-flash",
    contents=large_prompt_contents,
    ttl_seconds=3600,
)
```

## Dependencies & Environment

- **External libraries**: `google-genai>=1.66.0`
- **Tools**: `uv`, `pytest` (`tests/unit/test_context_cache.py`)
- **GCP APIs / IAM**: `aiplatform.googleapis.com` with `roles/aiplatform.user`.

## Related Folders

- Parent: [`src`](../) — repository source root.
- Infrastructure: [`terraform/modules/finops-guardrails`](../../terraform/modules/finops-guardrails/) — labels, billing budgets, quota preferences, and alerts.
- Tests: [`tests/unit`](../../tests/unit/) — `test_context_cache.py` verifies SDK contract and error guards.
