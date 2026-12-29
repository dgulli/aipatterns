"""Unit tests for src/finops/context_cache.py.

All tests use mocked google-genai SDK calls — no live GCP connections required.
"""

from unittest.mock import MagicMock, patch

import pytest
from google.genai import errors

from src.finops.context_cache import (
    ContextCacheManager,
    ContextCacheTooSmallError,
    ContextCacheUnavailableError,
)

_PATCH_CLIENT = "src.finops.context_cache.genai.Client"


class TestContextCacheManagerInit:
    def test_raises_unavailable_for_unsupported_region(self):
        """ContextCacheUnavailableError raised for unsupported regions."""
        with pytest.raises(ContextCacheUnavailableError, match="australia-southeast1"):
            ContextCacheManager(project="my-project", location="australia-southeast1")

    def test_succeeds_for_supported_region(self):
        """ContextCacheManager instantiates without error for global endpoint."""
        with patch(_PATCH_CLIENT) as mock_client_cls:
            mgr = ContextCacheManager(project="my-project", location="global")
        assert mgr is not None
        mock_client_cls.assert_called_once()


class TestCreateCache:
    def test_create_cache_calls_sdk_with_correct_args(self):
        """create_cache calls client.caches.create with model and config."""
        mock_cached = MagicMock()
        mock_cached.name = "projects/p/locations/global/cachedContents/123"
        mock_client = MagicMock()
        mock_client.caches.create.return_value = mock_cached

        with patch(_PATCH_CLIENT, return_value=mock_client):
            mgr = ContextCacheManager(project="my-project", location="global")

        contents = [{"role": "user", "parts": [{"text": "x" * 3000}]}]

        with patch.object(mgr, "_estimate_tokens", return_value=5000):
            result = mgr.create_cache(
                model="gemini-3.8-flash",
                contents=contents,
                ttl_seconds=3600,
            )

        mock_client.caches.create.assert_called_once()
        call_kwargs = mock_client.caches.create.call_args.kwargs
        assert call_kwargs["model"] == "gemini-3.8-flash"
        assert call_kwargs["config"].ttl == "3600s"
        assert result == "projects/p/locations/global/cachedContents/123"

    def test_create_cache_raises_too_small_below_4096_tokens(self):
        """create_cache raises ContextCacheTooSmallError below 4096 tokens."""
        with patch(_PATCH_CLIENT):
            mgr = ContextCacheManager(project="my-project", location="global")

        contents = [{"role": "user", "parts": [{"text": "short content"}]}]

        with patch.object(mgr, "_estimate_tokens", return_value=100):
            with pytest.raises(ContextCacheTooSmallError, match="4096"):
                mgr.create_cache(
                    model="gemini-3.8-flash",
                    contents=contents,
                )

    def test_create_cache_raises_unavailable_for_unsupported_model(self):
        """create_cache rejects models that do not support explicit caching."""
        with patch(_PATCH_CLIENT):
            mgr = ContextCacheManager(project="my-project", location="global")

        contents = [{"role": "user", "parts": [{"text": "x" * 20000}]}]

        with pytest.raises(ContextCacheUnavailableError, match="gemini-4-hydrogen"):
            mgr.create_cache(
                model="gemini-4-hydrogen",
                contents=contents,
            )


class TestDeleteCache:
    def test_delete_cache_is_idempotent_on_not_found(self):
        """delete_cache returns silently when cache does not exist (404)."""
        mock_client = MagicMock()
        mock_client.caches.delete.side_effect = errors.APIError(
            404, {"error": {"message": "not found"}}
        )

        with patch(_PATCH_CLIENT, return_value=mock_client):
            mgr = ContextCacheManager(project="my-project", location="us-central1")

        mgr.delete_cache("projects/p/locations/us-central1/cachedContents/nonexistent")


class TestListCaches:
    def test_list_caches_returns_empty_list_when_no_caches(self):
        """list_caches returns an empty list when no caches exist."""
        mock_client = MagicMock()
        mock_client.caches.list.return_value = iter([])

        with patch(_PATCH_CLIENT, return_value=mock_client):
            mgr = ContextCacheManager(project="my-project", location="us-central1")

        result = mgr.list_caches()
        assert result == []
