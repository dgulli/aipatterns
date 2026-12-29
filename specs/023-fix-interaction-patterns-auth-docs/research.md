# Research: Fix interaction patterns auth documentation

## R1 — What `src/integrations/auth.py` actually does

**Decision**: The module is a production-grade shared auth library, not a placeholder.

**Findings** (from reading `src/integrations/auth.py`):

- `verify_google_id_token(authorization: str) -> str` — FastAPI `Header` dependency. Returns the verified token string.
  - Reads `AUTH_DISABLED` env var at call time (lazy, testable). If truthy, returns `"dev-mode-token"` immediately.
  - Checks `authorization.startswith("Bearer ")` — raises HTTP 401 if missing.
  - Extracts token, checks `len(token) >= 20` — raises HTTP 401 if too short.
  - Reads `AUTH_AUDIENCE` env var (defaults to `CLOUD_RUN_SERVICE_URL` if set). Calls `google.oauth2.id_token.verify_oauth2_token(token, requests.Request(), audience=audience)` — verifies RS256 signature, expiry, issuer.
  - If audience is empty string, skips audience check and logs a warning. This is the one production gap.
  - Handles `ImportError` (google-auth not installed) — raises 503 unless AUTH_DISABLED.
  - Handles all other `Exception` — raises 401 with reason.

- `verify_service_token(authorization: str) -> str` — identical behaviour, named separately for clarity in headless handler.

- `validate_token(token: str) -> bool` — non-FastAPI helper for standalone/serverless callers. Returns True/False, never raises.

**Alternatives considered**: None — the existing implementation is correct.

## R2 — Why the docs called it a placeholder

**Finding**: The original integration apps had inline `_verify_token()` functions that were structural-only placeholders. The shared `auth.py` module with real OIDC verification was added in a later branch. The technical overview chapter was never updated after that change.

## R3 — What the chapter needs to say

**Required corrections to `06-interaction-patterns.md`:**

1. Function names: `verify_google_id_token` (not `_verify_token()`), `verify_service_token` (not `_verify_service_token()`)
2. Location: shared `src/integrations/auth.py` module — not inline in each app
3. Description: real OIDC verification via `google.oauth2.id_token.verify_oauth2_token()` — not structural-only
4. Remove: "non-production placeholder", "TODO", Firebase/IAP as future replacements
5. Add: `AUTH_DISABLED=1` for local dev, `AUTH_AUDIENCE` for production audience, production gap warning

## R4 — Unit test strategy for `src.integrations.auth`

**Decision**: Add `tests/unit/test_integrations_auth.py`. Mock `google.oauth2.id_token.verify_oauth2_token` with `unittest.mock.patch`.

**Test cases that cover real failure modes:**

| Test | Path | What real failure it catches |
|------|------|------------------------------|
| `test_auth_disabled_returns_dev_token` | AUTH_DISABLED=1 | Dev accidentally leaves bypass on in staging |
| `test_missing_bearer_returns_401` | No "Bearer " prefix | Client sending raw token or wrong auth scheme |
| `test_short_token_returns_401` | len < 20 | Client sends empty/garbage token |
| `test_valid_token_with_audience_passes` | Happy path, audience set | Regression: verification args change |
| `test_no_audience_logs_warning_and_passes` | AUTH_AUDIENCE unset | Silent audience bypass in production |
| `test_invalid_token_raises_401` | verify_oauth2_token raises | Expired, tampered, or wrong-key token |
| `test_verify_service_token_delegates` | verify_service_token | Naming alias drifts from underlying function |
| `test_validate_token_returns_true` | validate_token success | Standalone caller regression |
| `test_validate_token_returns_false` | validate_token failure | Standalone caller doesn't get exception |

**Mock approach**: `@patch("src.integrations.auth.id_token")` or `@patch("google.oauth2.id_token.verify_oauth2_token")`. Prefer patching at the module level where it's used.

Note: The import is `from google.oauth2 import id_token` inside the `try` block — patch as `google.oauth2.id_token.verify_oauth2_token`.

## R5 — Testing gap assessment

The `TestAuth` class in `tests/integration/test_generic_ui.py` and `test_headless.py` each contain exactly one test (no-bearer-prefix → 401 when AUTH_DISABLED=0). This covers the "auth is wired up" property but not the auth module's internal logic. The dedicated unit tests in R4 fill that gap without duplicating the integration-level checks.

No contract test is needed: `google.oauth2.id_token.verify_oauth2_token` is a library function, not an HTTP API endpoint the project owns. Contract tests are for external HTTP APIs (Discovery Engine, Model Armor, Agent Registry) per the constitution.
