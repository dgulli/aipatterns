# 023 — Fix interaction patterns auth documentation

**Closes**: item #56

## What this branch fixes

`docs/technical-overview/06-interaction-patterns.md` described `src/integrations/auth.py` as a "non-production placeholder that only checks structural validity." This was false — the module performs real OIDC token verification using `google.oauth2.id_token.verify_oauth2_token()`. The incorrect description was written before the shared `auth.py` module was introduced and was never updated.

This branch:
1. Rewrites the "Auth dependency chain" section of ch06 to accurately describe the real implementation.
2. Adds `tests/unit/test_integrations_auth.py` — 9 unit tests covering all key paths in `src/integrations/auth.py`.

No code changes to `auth.py` itself — it was already correct.

## Before / After

### Before — what ch06 claimed (incorrect)

The docs said auth used private inline functions `_verify_token()` / `_verify_service_token()` that "only check structural validity (Bearer prefix, non-empty, minimum 20 characters)" and suggested Firebase Auth or IAP as future replacements.

### After — what the code actually does

```mermaid
sequenceDiagram
    participant C as Client
    participant EP as FastAPI endpoint
    participant Auth as verify_google_id_token<br/>(src/integrations/auth.py)
    participant Google as google.oauth2.id_token<br/>.verify_oauth2_token

    C->>EP: Request + Authorization: Bearer <token>
    EP->>Auth: Depends(verify_google_id_token)

    alt AUTH_DISABLED=1 (dev only)
        Auth-->>EP: "dev-mode-token"
    else No Bearer prefix
        Auth-->>C: 401 Missing Bearer token
    else Token < 20 chars
        Auth-->>C: 401 Invalid token
    else Token structurally valid
        Auth->>Google: verify_oauth2_token(token, Request(), audience=AUTH_AUDIENCE)
        alt Signature/expiry valid
            Google-->>Auth: None (success)
            Auth-->>EP: token string
            EP-->>C: 200 response
        else Invalid / expired
            Google-->>Auth: raises ValueError
            Auth-->>C: 401 Token verification failed
        end
    end
```

The production gap: if `AUTH_AUDIENCE` is unset (and `CLOUD_RUN_SERVICE_URL` is also unset), the audience claim is not validated and a warning is logged. Set `AUTH_AUDIENCE` to the Cloud Run service URL before going live.

## Files changed

| File | Change | Summary |
|------|--------|---------|
| `docs/technical-overview/06-interaction-patterns.md` | Updated | "Auth dependency chain" section rewritten — removes placeholder language, correct function names, documents `AUTH_DISABLED`/`AUTH_AUDIENCE`, adds production gap warning |
| `tests/unit/test_integrations_auth.py` | New | 9 unit tests for `src.integrations.auth` covering all key paths |
| `specs/023-fix-interaction-patterns-auth-docs/` | New | spec, plan, research, tasks for this feature |

## Verification

```bash
# No stale language in ch06 (the one expected hit is "not a structural placeholder" — correct usage)
grep -i "non-production\|TODO\|Firebase Auth\|Google IAP JWT\|swap.*placeholder\|placeholder.*token check" docs/technical-overview/06-interaction-patterns.md
# Expected: no output

# Correct function names present
grep "verify_google_id_token\|AUTH_DISABLED\|AUTH_AUDIENCE" docs/technical-overview/06-interaction-patterns.md
# Expected: multiple matches

# No old private function names anywhere in technical-overview
grep -r "_verify_token\|_verify_service_token\|non-production placeholder" docs/technical-overview/
# Expected: no output

# Unit tests pass
uv run pytest tests/unit/test_integrations_auth.py -v
# Expected: 9 passed
```
