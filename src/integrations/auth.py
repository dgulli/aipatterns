"""Shared authentication for integration endpoints."""

from __future__ import annotations

import logging
import os

from fastapi import Header, HTTPException

logger = logging.getLogger(__name__)

# Set AUTH_DISABLED=1 for local development without GCP


def _is_auth_disabled() -> bool:
    """Check whether auth is disabled (reads env var at call time)."""
    return os.environ.get("AUTH_DISABLED", "").lower() in ("1", "true")


def _get_audience() -> str:
    """Get expected token audience from environment."""
    return os.environ.get(
        "AUTH_AUDIENCE",
        os.environ.get("CLOUD_RUN_SERVICE_URL", ""),
    )


def verify_google_id_token(
    authorization: str = Header(default=""),
) -> str:
    """Verify a Google OIDC ID token from the Authorization header.

    Returns the verified token string. In production, this verifies
    the token signature, expiry, and audience using google-auth.
    Set AUTH_DISABLED=1 to bypass in local development.
    """
    if _is_auth_disabled():
        return "dev-mode-token"

    if not authorization.startswith("Bearer "):
        raise HTTPException(status_code=401, detail="Missing Bearer token")

    token = authorization.removeprefix("Bearer ")
    if not token or len(token) < 20:
        raise HTTPException(status_code=401, detail="Invalid token")

    audience = _get_audience()

    try:
        from google.auth.transport import requests
        from google.oauth2 import id_token

        if audience:
            id_token.verify_oauth2_token(
                token,
                requests.Request(),
                audience=audience,
            )
        else:
            logger.warning(
                "AUTH_AUDIENCE is not set — accepting any audience (dev mode)"
            )
            id_token.verify_oauth2_token(
                token,
                requests.Request(),
            )
        return token
    except ImportError:
        raise HTTPException(
            status_code=503,
            detail="Token verification unavailable: google-auth not installed",
        )
    except Exception as exc:
        raise HTTPException(
            status_code=401, detail=f"Token verification failed: {exc}"
        ) from exc


def validate_token(token: str) -> bool:
    """Validate a token string directly (no FastAPI dependency).

    For use in standalone functions. Returns True if valid,
    False otherwise. Never raises.
    """
    if _is_auth_disabled():
        return True
    try:
        verify_google_id_token(f"Bearer {token}")
        return True
    except HTTPException:
        return False
