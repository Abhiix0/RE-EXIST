"""Typed configuration for the read-only GitHub REST API client.

Supports authenticated (GITHUB_TOKEN) and unauthenticated access.
GitHub REST API version: 2022-11-28.
Rate-limit constraints (GitHub REST API):
- Unauthenticated: 60 requests/hour per IP (10 search requests/minute).
- Authenticated (personal/OAuth token): 5,000 requests/hour (30 search requests/minute).
- Secondary rate limits may trigger HTTP 403/429 with Retry-After or backoff.
"""

from __future__ import annotations

import os
from collections.abc import Mapping
from typing import Self

from pydantic import AnyHttpUrl, Field, SecretStr, field_validator

from reexist import __version__
from reexist.models import ReexistBaseModel

DEFAULT_GITHUB_API_URL = "https://api.github.com"
DEFAULT_GITHUB_API_VERSION = "2022-11-28"


class GitHubConfig(ReexistBaseModel):
    """Validated configuration for the asynchronous GitHub intelligence client."""

    token: SecretStr | None = Field(default=None)
    base_url: AnyHttpUrl = Field(default=AnyHttpUrl(DEFAULT_GITHUB_API_URL))
    api_version: str = Field(default=DEFAULT_GITHUB_API_VERSION, min_length=4, max_length=32)
    timeout_seconds: float = Field(default=15.0, gt=0.0, le=120.0)
    max_retries: int = Field(default=3, ge=0, le=10)
    max_concurrent_requests: int = Field(default=5, ge=1, le=20)
    per_page: int = Field(default=30, ge=1, le=100)
    max_pages: int = Field(default=5, ge=1, le=50)
    request_budget: int = Field(default=50, ge=1, le=1000)
    max_response_bytes: int = Field(default=2_000_000, ge=1024, le=20_000_000)
    max_decoded_file_bytes: int = Field(default=1_000_000, ge=1024, le=10_000_000)
    user_agent: str = Field(
        default=f"reexist/{__version__}",
        min_length=3,
        max_length=200,
    )

    @field_validator("token", mode="before")
    @classmethod
    def _empty_token_to_none(cls, value: object) -> object:
        if isinstance(value, str):
            stripped = value.strip()
            if not stripped:
                return None
            if "\r" in stripped or "\n" in stripped or "\x00" in stripped:
                raise ValueError("GitHub token must not contain control or newline characters.")
            return stripped
        return value

    @field_validator("user_agent")
    @classmethod
    def _reject_control_chars_in_user_agent(cls, value: str) -> str:
        if "\r" in value or "\n" in value or "\x00" in value:
            raise ValueError("user_agent must not contain control or newline characters.")
        return value

    @field_validator("base_url")
    @classmethod
    def _require_https_for_non_local(cls, value: AnyHttpUrl) -> AnyHttpUrl:
        host = (value.host or "").lower()
        is_local = host in {"localhost", "127.0.0.1", "::1"}
        if value.scheme != "https" and not is_local:
            raise ValueError("GitHub API base_url must use HTTPS for non-local hosts.")
        return value

    @property
    def is_authenticated(self) -> bool:
        """Return True if a non-empty GitHub token is configured."""
        return self.token is not None and bool(self.token.get_secret_value().strip())

    def redacted_summary(self) -> dict[str, object]:
        """Return a safe, credential-free configuration summary for diagnostics."""
        return {
            "base_url": str(self.base_url),
            "api_version": self.api_version,
            "authenticated": self.is_authenticated,
            "timeout_seconds": self.timeout_seconds,
            "max_retries": self.max_retries,
            "max_concurrent_requests": self.max_concurrent_requests,
            "per_page": self.per_page,
            "max_pages": self.max_pages,
            "request_budget": self.request_budget,
            "user_agent": self.user_agent,
        }

    @classmethod
    def from_env(cls, env: Mapping[str, str] | None = None) -> Self:
        """Load GitHubConfig from environment variables without requiring credentials."""
        source = os.environ if env is None else env
        data: dict[str, object] = {}

        if "GITHUB_TOKEN" in source:
            data["token"] = source["GITHUB_TOKEN"]
        if base_url := source.get("REEXIST_GITHUB_API_URL", "").strip():
            data["base_url"] = base_url
        if timeout := source.get("REEXIST_GITHUB_TIMEOUT_SECONDS", "").strip():
            data["timeout_seconds"] = float(timeout)
        if max_retries := source.get("REEXIST_GITHUB_MAX_RETRIES", "").strip():
            data["max_retries"] = int(max_retries)
        if max_conc := source.get("REEXIST_GITHUB_MAX_CONCURRENT_REQUESTS", "").strip():
            data["max_concurrent_requests"] = int(max_conc)
        if per_page := source.get("REEXIST_GITHUB_PER_PAGE", "").strip():
            data["per_page"] = int(per_page)
        if max_pages := source.get("REEXIST_GITHUB_MAX_PAGES", "").strip():
            data["max_pages"] = int(max_pages)
        if budget := source.get("REEXIST_GITHUB_REQUEST_BUDGET", "").strip():
            data["request_budget"] = int(budget)
        if user_agent := source.get("REEXIST_GITHUB_USER_AGENT", "").strip():
            data["user_agent"] = user_agent

        return cls.model_validate(data)
