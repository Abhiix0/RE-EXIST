"""Asynchronous, read-only HTTPX transport for the GitHub REST API."""

from __future__ import annotations

import asyncio
import random
import re
import time
from collections.abc import AsyncIterator, Awaitable, Callable, Mapping
from datetime import UTC, datetime
from types import TracebackType
from typing import Any
from urllib.parse import urljoin, urlparse

import httpx
from pydantic import AwareDatetime, Field

from reexist.intelligence.github.config import GitHubConfig
from reexist.intelligence.github.errors import (
    GitHubAuthenticationError,
    GitHubBudgetExhaustedError,
    GitHubNetworkError,
    GitHubNotFoundError,
    GitHubPermissionError,
    GitHubQueryError,
    GitHubRateLimitError,
    GitHubRedirectError,
    GitHubResponseError,
    GitHubTimeoutError,
)
from reexist.models import ReexistBaseModel

SleepFn = Callable[[float], Awaitable[None]]
ClockFn = Callable[[], float]
JitterFn = Callable[[float, float], float]

_LINK_NEXT_RE = re.compile(r'<([^>]+)>\s*;\s*rel="next"')


class GitHubRateLimitState(ReexistBaseModel):
    """Latest rate-limit telemetry observed from GitHub response headers."""

    limit: int | None = Field(default=None, ge=0)
    remaining: int | None = Field(default=None, ge=0)
    used: int | None = Field(default=None, ge=0)
    reset_at: AwareDatetime | None = Field(default=None)
    resource: str | None = Field(default=None)
    retry_after_seconds: float | None = Field(default=None, ge=0.0)


def _parse_int_header(headers: Mapping[str, str], key: str) -> int | None:
    raw = headers.get(key)
    if raw is None:
        return None
    try:
        return int(raw.strip())
    except ValueError:
        return None


def _parse_next_link(link_header: str | None) -> str | None:
    if not link_header:
        return None
    match = _LINK_NEXT_RE.search(link_header)
    return match.group(1) if match else None


class GitHubTransport:
    """Bounded, read-only asynchronous HTTP transport for GitHub REST APIs."""

    def __init__(
        self,
        config: GitHubConfig | None = None,
        *,
        http_transport: httpx.AsyncBaseTransport | None = None,
        sleep_fn: SleepFn = asyncio.sleep,
        clock_fn: ClockFn = time.time,
        jitter_fn: JitterFn = random.uniform,
        base_backoff_seconds: float = 0.5,
        max_backoff_seconds: float = 30.0,
    ) -> None:
        self.config = config or GitHubConfig()
        self._http_transport = http_transport
        self._sleep_fn = sleep_fn
        self._clock_fn = clock_fn
        self._jitter_fn = jitter_fn
        self._base_backoff_seconds = base_backoff_seconds
        self._max_backoff_seconds = max_backoff_seconds

        self._semaphore = asyncio.Semaphore(self.config.max_concurrent_requests)
        self._budget_lock = asyncio.Lock()
        self._requests_used = 0
        self._rate_limit_state = GitHubRateLimitState()
        self._client: httpx.AsyncClient | None = None
        self._owns_client = True

        parsed_base = urlparse(str(self.config.base_url))
        self._base_origin = (parsed_base.scheme.lower(), parsed_base.netloc.lower())

    @property
    def requests_used(self) -> int:
        """Total outbound HTTP attempts consumed against the request budget."""
        return self._requests_used

    @property
    def remaining_budget(self) -> int:
        """Remaining outbound HTTP attempts allowed by the request budget."""
        return max(0, self.config.request_budget - self._requests_used)

    @property
    def rate_limit_state(self) -> GitHubRateLimitState:
        """Most recently observed GitHub rate-limit header state."""
        return self._rate_limit_state

    async def __aenter__(self) -> GitHubTransport:
        self._ensure_client()
        return self

    async def __aexit__(
        self,
        exc_type: type[BaseException] | None,
        exc_val: BaseException | None,
        exc_tb: TracebackType | None,
    ) -> None:
        await self.aclose()

    def _ensure_client(self) -> httpx.AsyncClient:
        if self._client is None:
            self._client = httpx.AsyncClient(
                base_url=str(self.config.base_url).rstrip("/"),
                timeout=httpx.Timeout(self.config.timeout_seconds),
                follow_redirects=False,
                transport=self._http_transport,
            )
        return self._client

    async def aclose(self) -> None:
        """Close the underlying HTTPX client if initialized."""
        if self._client is not None and self._owns_client:
            await self._client.aclose()
            self._client = None

    def _build_headers(self, target_url: str) -> dict[str, str]:
        headers = {
            "Accept": "application/vnd.github+json",
            "X-GitHub-Api-Version": self.config.api_version,
            "User-Agent": self.config.user_agent,
        }
        if self.config.is_authenticated and self._is_same_origin(target_url):
            assert self.config.token is not None
            headers["Authorization"] = f"Bearer {self.config.token.get_secret_value()}"
        return headers

    def _is_same_origin(self, url: str) -> bool:
        resolved = urljoin(str(self.config.base_url), url)
        parsed = urlparse(resolved)
        return (parsed.scheme.lower(), parsed.netloc.lower()) == self._base_origin

    def _validate_destination(self, url: str) -> str:
        resolved = urljoin(str(self.config.base_url), url)
        parsed = urlparse(resolved)
        if (parsed.scheme.lower(), parsed.netloc.lower()) != self._base_origin:
            raise GitHubRedirectError(
                f"Rejected cross-origin or untrusted destination host: {parsed.netloc}"
            )
        return resolved

    async def _consume_budget(self) -> None:
        async with self._budget_lock:
            if self._requests_used >= self.config.request_budget:
                raise GitHubBudgetExhaustedError(self.config.request_budget)
            self._requests_used += 1

    def _update_rate_limit(self, headers: Mapping[str, str]) -> None:
        limit = _parse_int_header(headers, "x-ratelimit-limit")
        remaining = _parse_int_header(headers, "x-ratelimit-remaining")
        used = _parse_int_header(headers, "x-ratelimit-used")
        reset_ts = _parse_int_header(headers, "x-ratelimit-reset")
        retry_after_raw = headers.get("retry-after")
        retry_after: float | None = None
        if retry_after_raw is not None:
            try:
                retry_after = max(0.0, float(retry_after_raw.strip()))
            except ValueError:
                retry_after = None

        reset_at = datetime.fromtimestamp(reset_ts, tz=UTC) if reset_ts is not None else None
        resource = headers.get("x-ratelimit-resource")

        if any(
            val is not None for val in (limit, remaining, used, reset_at, resource, retry_after)
        ):
            self._rate_limit_state = GitHubRateLimitState(
                limit=limit,
                remaining=remaining,
                used=used,
                reset_at=reset_at,
                resource=resource,
                retry_after_seconds=retry_after,
            )

    def _compute_backoff(self, attempt: int, retry_after: float | None = None) -> float:
        if retry_after is not None:
            return min(self._max_backoff_seconds, max(0.0, retry_after))
        exp_delay = min(self._max_backoff_seconds, self._base_backoff_seconds * (2**attempt))
        jitter = float(self._jitter_fn(0.0, exp_delay * 0.25))
        return float(min(self._max_backoff_seconds, max(0.0, exp_delay + jitter)))

    async def get_response(
        self,
        path_or_url: str,
        *,
        params: Mapping[str, str | int] | None = None,
    ) -> httpx.Response:
        """Execute a bounded, read-only GET request with retries and rate-limit handling."""
        target_url = self._validate_destination(path_or_url)
        client = self._ensure_client()

        for attempt in range(self.config.max_retries + 1):
            await self._consume_budget()
            headers = self._build_headers(target_url)

            try:
                async with self._semaphore:
                    response = await client.get(target_url, params=params, headers=headers)
            except asyncio.CancelledError:
                raise
            except httpx.TimeoutException as exc:
                if attempt < self.config.max_retries:
                    await self._sleep_fn(self._compute_backoff(attempt))
                    continue
                raise GitHubTimeoutError("GitHub API request timed out.") from exc
            except httpx.HTTPError as exc:
                if attempt < self.config.max_retries:
                    await self._sleep_fn(self._compute_backoff(attempt))
                    continue
                raise GitHubNetworkError(f"GitHub transport error: {type(exc).__name__}") from exc

            self._update_rate_limit(response.headers)

            if 300 <= response.status_code < 400:
                location = response.headers.get("location", "")
                raise GitHubRedirectError(
                    f"Rejected redirect ({response.status_code}) to {location or 'unknown'}."
                )

            if response.status_code == 401:
                raise GitHubAuthenticationError()

            if response.status_code == 404:
                raise GitHubNotFoundError()

            if response.status_code in {400, 422}:
                raise GitHubQueryError(status_code=response.status_code)

            if self._is_rate_limit_response(response):
                retry_after = self._extract_retry_after(response)
                is_secondary = (
                    response.status_code == 429 or "retry-after" in response.headers
                ) and self._rate_limit_state.remaining != 0
                if attempt < self.config.max_retries and (
                    retry_after is None or retry_after <= self._max_backoff_seconds
                ):
                    await self._sleep_fn(self._compute_backoff(attempt, retry_after=retry_after))
                    continue
                raise GitHubRateLimitError(
                    status_code=response.status_code,
                    retry_after_seconds=retry_after,
                    is_secondary=is_secondary,
                    rate_limit_state=self._rate_limit_state,
                )

            if response.status_code == 403:
                raise GitHubPermissionError()

            if response.status_code >= 500:
                if attempt < self.config.max_retries:
                    await self._sleep_fn(self._compute_backoff(attempt))
                    continue
                raise GitHubResponseError(
                    f"GitHub server error ({response.status_code}).",
                    status_code=response.status_code,
                    retryable=True,
                )

            if response.status_code >= 400:
                raise GitHubResponseError(
                    f"Unexpected GitHub HTTP status {response.status_code}.",
                    status_code=response.status_code,
                    retryable=False,
                )

            self._enforce_response_size(response)
            return response

        raise GitHubResponseError("GitHub request failed after exhausting retries.")

    def _is_rate_limit_response(self, response: httpx.Response) -> bool:
        if response.status_code == 429:
            return True
        if response.status_code != 403:
            return False
        if response.headers.get("x-ratelimit-remaining") == "0":
            return True
        if "retry-after" in response.headers:
            return True
        body_lower = response.text.lower()
        return "rate limit" in body_lower

    def _extract_retry_after(self, response: httpx.Response) -> float | None:
        raw_retry = response.headers.get("retry-after")
        if raw_retry is not None:
            try:
                return max(0.0, float(raw_retry.strip()))
            except ValueError:
                return None
        reset_ts = _parse_int_header(response.headers, "x-ratelimit-reset")
        if reset_ts is not None:
            return max(0.0, float(reset_ts) - self._clock_fn())
        return None

    def _enforce_response_size(self, response: httpx.Response) -> None:
        content_length = _parse_int_header(response.headers, "content-length")
        if content_length is not None and content_length > self.config.max_response_bytes:
            raise GitHubResponseError(
                f"Response Content-Length ({content_length} bytes) exceeds limit.",
                status_code=response.status_code,
            )
        if len(response.content) > self.config.max_response_bytes:
            raise GitHubResponseError(
                f"Response body ({len(response.content)} bytes) exceeds limit.",
                status_code=response.status_code,
            )

    async def get_json(
        self,
        path_or_url: str,
        *,
        params: Mapping[str, str | int] | None = None,
    ) -> Any:
        """Execute a GET request and parse JSON safely."""
        response = await self.get_response(path_or_url, params=params)
        try:
            return response.json()
        except ValueError as exc:
            raise GitHubResponseError(
                "GitHub API returned invalid JSON.",
                status_code=response.status_code,
            ) from exc

    async def get_paginated(
        self,
        path: str,
        *,
        params: Mapping[str, str | int] | None = None,
        max_pages: int | None = None,
    ) -> AsyncIterator[tuple[Any, int, bool]]:
        """Yield `(payload, page_number, has_more)` across bounded `Link` pagination."""
        page_limit = max_pages if max_pages is not None else self.config.max_pages
        next_target: str | None = path
        current_params: Mapping[str, str | int] | None = params

        for page_num in range(1, page_limit + 1):
            if next_target is None:
                break
            response = await self.get_response(next_target, params=current_params)
            if response.status_code == 204 or not response.content:
                yield [], page_num, False
                break
            try:
                payload = response.json()
            except ValueError as exc:
                raise GitHubResponseError(
                    "GitHub API returned invalid JSON during pagination.",
                    status_code=response.status_code,
                ) from exc

            raw_next = _parse_next_link(response.headers.get("link"))
            if raw_next is not None:
                # Validate next link immediately so untrusted pagination targets fail fast.
                raw_next = self._validate_destination(raw_next)
            has_more = raw_next is not None
            yield payload, page_num, has_more

            next_target = raw_next
            current_params = None
