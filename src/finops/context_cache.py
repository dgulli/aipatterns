"""Vertex AI Context Cache lifecycle manager (google-genai SDK).

Uses the Google Gen AI SDK (`google-genai`, `client.caches`) following the
removal of legacy `vertexai.caching` from `google-cloud-aiplatform` after
June 24, 2026.

Keep the regional guard until explicit context caching is verified live in
your target Australian region.
"""

from __future__ import annotations

from google import genai
from google.genai import errors, types

UNSUPPORTED_REGIONS = frozenset(
    [
        "australia-southeast1",
        "australia-southeast2",
    ]
)

MIN_TOKENS = 4096

UNSUPPORTED_MODELS = frozenset(
    [
        "gemini-4-hydrogen",
    ]
)


class ContextCacheUnavailableError(RuntimeError):
    """Raised when context caching is not available in the current region or model."""


class ContextCacheTooSmallError(ValueError):
    """Raised when content is below the 4,096 token minimum for Gemini 3 caching."""


class ContextCacheManager:
    """Manages Vertex AI Context Cache lifecycle via `google-genai`."""

    def __init__(self, project: str, location: str) -> None:
        if location in UNSUPPORTED_REGIONS:
            raise ContextCacheUnavailableError(
                f"Context caching is not available in {location}. "
                f"Supported regions do not include {UNSUPPORTED_REGIONS}."
            )
        self._project = project
        self._location = location
        self._client = genai.Client(
            vertexai=True,
            project=project,
            location=location,
            http_options=types.HttpOptions(api_version="v1"),
        )

    def _estimate_tokens(self, contents: list[dict]) -> int:
        """Rough token estimate: 4 characters ≈ 1 token."""
        total_chars = sum(
            len(part.get("text", ""))
            for item in contents
            for part in item.get("parts", [])
        )
        return max(1, total_chars // 4)

    def create_cache(
        self,
        model: str,
        contents: list[dict],
        ttl_seconds: int = 3600,
        display_name: str = "",
        system_instruction: str = "",
    ) -> str:
        """Create a cached content resource.

        Returns:
            Cache resource name.

        Raises:
            ContextCacheUnavailableError: If the model does not support
                explicit context caching.
            ContextCacheTooSmallError: If content is below 4,096 token minimum.
        """
        if model in UNSUPPORTED_MODELS:
            raise ContextCacheUnavailableError(
                f"Model {model!r} does not support explicit context caching."
            )
        token_count = self._estimate_tokens(contents)
        if token_count < MIN_TOKENS:
            raise ContextCacheTooSmallError(
                f"Content has ~{token_count} tokens; "
                f"context caching requires at least {MIN_TOKENS}."
            )

        config_kwargs: dict = {
            "contents": contents,
            "ttl": f"{ttl_seconds}s",
        }
        if display_name:
            config_kwargs["display_name"] = display_name
        if system_instruction:
            config_kwargs["system_instruction"] = system_instruction

        cached = self._client.caches.create(
            model=model,
            config=types.CreateCachedContentConfig(**config_kwargs),
        )
        return cached.name

    def get_cache(self, name: str) -> dict:
        """Retrieve a cached content resource by name."""
        cached = self._client.caches.get(name=name)
        return {"name": cached.name}

    def delete_cache(self, name: str) -> None:
        """Delete a cached content resource. Idempotent — no error if 404."""
        try:
            self._client.caches.delete(name=name)
        except errors.APIError as exc:
            if exc.code != 404:
                raise

    def list_caches(self) -> list[dict]:
        """List all cached content resources in the project/location."""
        return [{"name": c.name} for c in self._client.caches.list()]

    def update_ttl(self, name: str, ttl_seconds: int) -> None:
        """Extend or reduce the TTL of an existing cached content resource."""
        self._client.caches.update(
            name=name,
            config=types.UpdateCachedContentConfig(ttl=f"{ttl_seconds}s"),
        )
