"""Unit tests for src.integrations.auth.

Tests cover all key failure modes in verify_google_id_token
and validate_token. google.oauth2.id_token is mocked throughout
— no real network calls are made.
"""

from __future__ import annotations

from unittest.mock import patch

import pytest
from fastapi import HTTPException

from src.integrations.auth import (
    validate_token,
    verify_google_id_token,
)

# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

_VALID_TOKEN = "x" * 30  # len >= 20, satisfies structural check
_BEARER_VALID = f"Bearer {_VALID_TOKEN}"


# ---------------------------------------------------------------------------
# TestVerifyGoogleIdToken
# ---------------------------------------------------------------------------


class TestVerifyGoogleIdToken:
    def test_auth_disabled_returns_dev_token(self, monkeypatch):
        """AUTH_DISABLED=1 bypasses all verification and returns the sentinel."""
        monkeypatch.setenv("AUTH_DISABLED", "1")
        with patch("google.oauth2.id_token.verify_oauth2_token") as mock_verify:
            result = verify_google_id_token(_BEARER_VALID)
        assert result == "dev-mode-token"
        mock_verify.assert_not_called()

    def test_missing_bearer_prefix_raises_401(self, monkeypatch):
        """No 'Bearer ' prefix → 401 Missing Bearer token."""
        monkeypatch.setenv("AUTH_DISABLED", "0")
        with pytest.raises(HTTPException) as exc_info:
            verify_google_id_token("not-a-bearer-token")
        assert exc_info.value.status_code == 401
        assert "Missing Bearer" in exc_info.value.detail

    def test_short_token_raises_401(self, monkeypatch):
        """Token shorter than 20 characters → 401 Invalid token."""
        monkeypatch.setenv("AUTH_DISABLED", "0")
        with pytest.raises(HTTPException) as exc_info:
            verify_google_id_token("Bearer abc")
        assert exc_info.value.status_code == 401
        assert "Invalid token" in exc_info.value.detail

    def test_valid_token_with_audience_calls_verify(self, monkeypatch):
        """Happy path: verify_oauth2_token called with the configured audience."""
        monkeypatch.setenv("AUTH_DISABLED", "0")
        monkeypatch.setenv("AUTH_AUDIENCE", "https://myservice.run.app")
        monkeypatch.delenv("CLOUD_RUN_SERVICE_URL", raising=False)

        with patch("google.oauth2.id_token.verify_oauth2_token") as mock_verify:
            mock_verify.return_value = None
            result = verify_google_id_token(_BEARER_VALID)

        assert result == _VALID_TOKEN
        mock_verify.assert_called_once()
        _, kwargs = mock_verify.call_args
        assert kwargs.get("audience") == "https://myservice.run.app"

    def test_no_audience_skips_audience_kwarg(self, monkeypatch):
        """When AUTH_AUDIENCE and CLOUD_RUN_SERVICE_URL are unset, verify is called
        without an audience kwarg (or with empty string) and a warning is logged."""
        monkeypatch.setenv("AUTH_DISABLED", "0")
        monkeypatch.delenv("AUTH_AUDIENCE", raising=False)
        monkeypatch.delenv("CLOUD_RUN_SERVICE_URL", raising=False)

        with patch("google.oauth2.id_token.verify_oauth2_token") as mock_verify:
            mock_verify.return_value = None
            result = verify_google_id_token(_BEARER_VALID)

        assert result == _VALID_TOKEN
        mock_verify.assert_called_once()
        # When audience is empty, the call uses no audience kwarg
        _, kwargs = mock_verify.call_args
        assert not kwargs.get("audience")

    def test_invalid_token_raises_401(self, monkeypatch):
        """verify_oauth2_token raising → 401 with Token verification failed detail."""
        monkeypatch.setenv("AUTH_DISABLED", "0")
        monkeypatch.setenv("AUTH_AUDIENCE", "https://myservice.run.app")

        with patch(
            "google.oauth2.id_token.verify_oauth2_token",
            side_effect=ValueError("token expired"),
        ):
            with pytest.raises(HTTPException) as exc_info:
                verify_google_id_token(_BEARER_VALID)

        assert exc_info.value.status_code == 401
        assert "Token verification failed" in exc_info.value.detail


# ---------------------------------------------------------------------------
# TestVerifyServiceToken
# ---------------------------------------------------------------------------


# ---------------------------------------------------------------------------
# TestValidateToken
# ---------------------------------------------------------------------------


class TestValidateToken:
    def test_returns_true_when_auth_disabled(self, monkeypatch):
        """AUTH_DISABLED=1: validate_token returns True without verifying."""
        monkeypatch.setenv("AUTH_DISABLED", "1")
        assert validate_token("anytoken") is True

    def test_returns_true_for_valid_token(self, monkeypatch):
        """Happy path: verify_oauth2_token succeeds → validate_token returns True."""
        monkeypatch.setenv("AUTH_DISABLED", "0")
        monkeypatch.setenv("AUTH_AUDIENCE", "https://myservice.run.app")

        with patch("google.oauth2.id_token.verify_oauth2_token", return_value=None):
            result = validate_token(_VALID_TOKEN)

        assert result is True

    def test_returns_false_for_invalid_token(self, monkeypatch):
        """verify_oauth2_token raises ValueError → validate_token returns False."""
        monkeypatch.setenv("AUTH_DISABLED", "0")
        monkeypatch.setenv("AUTH_AUDIENCE", "https://myservice.run.app")

        with patch(
            "google.oauth2.id_token.verify_oauth2_token",
            side_effect=ValueError("bad token"),
        ):
            result = validate_token(_VALID_TOKEN)

        assert result is False
