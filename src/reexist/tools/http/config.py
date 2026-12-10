"""Configuration and retry policy models for the shared HTTP transport."""

from __future__ import annotations

import random
from collections.abc import Callable
from email.utils import parsedate_to_datetime

from pydantic import Field, field_validator

from reexist import __version__
from reexist.models import ReexistBaseModel

JitterFn = Callable[[float, float], float]

DEFAULT_RETRYABLE_STATUS_CODES: frozenset[int] = frozenset({429, 500, 502, 503, 504})
DEFAULT_IDEMPOTENT_METHODS: frozenset[str] = frozenset({"GET", "HEAD", "OPTIONS"})


class RetryPolicy(ReexistBaseModel):
    """Configurable retry and exponential-backoff policy for HTTP requests."""

    max_retries: int = Field(default=3, ge=0, le=10)
    base_backoff_seconds: float = Field(default=0.5, gt=0.0, le=60.0)
    max_backoff_seconds: float = Field(default=30.0, gt=0.0, le=300.0)
    jitter_ratio: float = Field(default=0.25, ge=0.0, le=1.0)
    retryable_status_codes: frozenset[int] = Field(default=DEFAULT_RETRYABLE_STATUS_CODES)
    respect_retry_after: bool = Field(default=True)
    retry_methods: frozenset[str] = Field(default=DEFAULT_IDEMPOTENT_METHODS)

    @field_validator("retry_methods", mode="before")
    @classmethod
    def _normalize_methods(cls, value: object) -> object:
        if isinstance(value, (set, frozenset, list, tuple)):
            return frozenset(str(item).strip().upper() for item in value if str(item).strip())
        return value

    def is_retryable_method(self, method: str, *, allow_unsafe: bool = False) -> bool:
        """Return True if the HTTP method is permitted to retry."""
        if allow_unsafe:
            return True
        return method.strip().upper() in self.retry_methods

    def is_retryable_status(self, status_code: int) -> bool:
        """Return True if the HTTP status code is configured for retry."""
        return status_code in self.retryable_status_codes

    def parse_retry_after(
        self,
        raw_value: str | None,
        *,
        now_ts: float | None = None,
    ) -> float | None:
        """Parse Retry-After header supporting delta-seconds and HTTP-date."""
        if not self.respect_retry_after or raw_value is None:
            return None
        cleaned = raw_value.strip()
        if not cleaned:
            return None
        try:
            return max(0.0, float(cleaned))
        except ValueError:
            pass
        try:
            parsed_dt = parsedate_to_datetime(cleaned)
        except (TypeError, ValueError, IndexError):
            return None
        if parsed_dt.tzinfo is None:
            return None
        reference_ts = now_ts if now_ts is not None else 0.0
        return max(0.0, parsed_dt.timestamp() - reference_ts)

    def compute_backoff(
        self,
        attempt: int,
        *,
        retry_after: float | None = None,
        jitter_fn: JitterFn = random.uniform,
    ) -> float:
        """Compute bounded delay for a retry attempt using Retry-After or jittered backoff."""
        if retry_after is not None:
            return min(self.max_backoff_seconds, max(0.0, retry_after))
        exp_delay = min(self.max_backoff_seconds, self.base_backoff_seconds * (2**attempt))
        jitter = float(jitter_fn(0.0, exp_delay * self.jitter_ratio))
        return float(min(self.max_backoff_seconds, max(0.0, exp_delay + jitter)))


class HttpTransportConfig(ReexistBaseModel):
    """Validated configuration for SharedHttpTransport."""

    timeout_seconds: float = Field(default=15.0, gt=0.0, le=120.0)
    connect_timeout_seconds: float | None = Field(default=None, gt=0.0, le=60.0)
    max_concurrent_requests: int = Field(default=5, ge=1, le=50)
    max_connections: int = Field(default=20, ge=1, le=100)
    max_keepalive_connections: int = Field(default=10, ge=0, le=50)
    max_response_bytes: int = Field(default=2_000_000, ge=1024, le=50_000_000)
    follow_redirects: bool = Field(default=False)
    max_redirects: int = Field(default=3, ge=0, le=10)
    user_agent: str = Field(default=f"reexist/{__version__}", min_length=3, max_length=200)
    retry_policy: RetryPolicy = Field(default_factory=RetryPolicy)

    @field_validator("user_agent")
    @classmethod
    def _reject_control_chars(cls, value: str) -> str:
        if "\r" in value or "\n" in value or "\x00" in value:
            raise ValueError("user_agent must not contain control or newline characters.")
        return value
