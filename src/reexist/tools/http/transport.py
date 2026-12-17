"""Shared asynchronous HTTPX transport for RE:EXIST research providers."""

from __future__ import annotations

import asyncio
import random
import time
from collections.abc import Awaitable, Callable, Mapping
from types import TracebackType
from typing import TYPE_CHECKING, Any
from urllib.parse import urljoin

import httpx

from reexist.tools.http.config import HttpTransportConfig, JitterFn
from reexist.tools.http.exceptions import (
    HttpNetworkError,
    HttpRedirectError,
    HttpResponseTooLargeError,
    HttpStatusError,
    HttpTimeoutError,
)
from reexist.tools.http.security import (
    is_same_origin,
    redact_url,
    strip_sensitive_headers,
    validate_http_url,
)

SleepFn = Callable[[float], Awaitable[None]]
ClockFn = Callable[[], float]

if TYPE_CHECKING:
    from reexist.tools.budget import RequestBudgetTracker


def _parse_content_length(headers: httpx.Headers) -> int | None:
    raw = headers.get("content-length")
    if raw is None:
        return None
    try:
        value = int(raw.strip())
    except ValueError:
        return None
    return value if value >= 0 else None


class SharedHttpTransport:
    """Reusable, bounded asynchronous HTTPX transport with retry and size controls."""

    def __init__(
        self,
        config: HttpTransportConfig | None = None,
        *,
        client: httpx.AsyncClient | None = None,
        http_transport: httpx.AsyncBaseTransport | None = None,
        budget_tracker: RequestBudgetTracker | None = None,
        accept_response_bytes: Callable[[int], bool] | None = None,
        component: str = "http",
        sleep_fn: SleepFn = asyncio.sleep,
        clock_fn: ClockFn = time.time,
        jitter_fn: JitterFn = random.uniform,
    ) -> None:
        self.config = config or HttpTransportConfig()
        self._http_transport = http_transport
        self._budget_tracker = budget_tracker
        self._accept_response_bytes = accept_response_bytes
        self._component = component
        self._sleep_fn = sleep_fn
        self._clock_fn = clock_fn
        self._jitter_fn = jitter_fn
        self._semaphore = asyncio.Semaphore(self.config.max_concurrent_requests)

        if client is not None:
            self._client: httpx.AsyncClient | None = client
            self._owns_client = False
        else:
            self._client = None
            self._owns_client = True

    @property
    def owns_client(self) -> bool:
        """Return True if this transport owns and closes its underlying AsyncClient."""
        return self._owns_client

    @property
    def budget_tracker(self) -> RequestBudgetTracker | None:
        """Return the optional shared RequestBudgetTracker attached to this transport."""
        return self._budget_tracker

    async def __aenter__(self) -> SharedHttpTransport:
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
            timeout = httpx.Timeout(
                self.config.timeout_seconds,
                connect=self.config.connect_timeout_seconds or self.config.timeout_seconds,
            )
            limits = httpx.Limits(
                max_connections=self.config.max_connections,
                max_keepalive_connections=self.config.max_keepalive_connections,
            )
            self._client = httpx.AsyncClient(
                timeout=timeout,
                limits=limits,
                follow_redirects=False,
                transport=self._http_transport,
            )
        return self._client

    async def aclose(self) -> None:
        """Close the underlying AsyncClient only if owned by this transport."""
        if self._client is not None and self._owns_client:
            await self._client.aclose()
            self._client = None

    def _merge_headers(self, headers: Mapping[str, str] | None) -> dict[str, str]:
        merged: dict[str, str] = {"User-Agent": self.config.user_agent}
        if headers:
            for key, value in headers.items():
                merged[key] = value
        return merged

    async def _send_bounded(
        self,
        client: httpx.AsyncClient,
        method: str,
        url: str,
        *,
        params: Mapping[str, Any] | None = None,
        headers: Mapping[str, str] | None = None,
        content: bytes | str | None = None,
        json_body: Any = None,
    ) -> httpx.Response:
        """Execute a single outbound request, enforcing max_response_bytes while streaming."""
        async with (
            self._semaphore,
            client.stream(
                method,
                url,
                params=params,
                headers=headers,
                content=content,
                json=json_body,
                follow_redirects=False,
            ) as streamed,
        ):
            content_length = _parse_content_length(streamed.headers)
            if content_length is not None and content_length > self.config.max_response_bytes:
                raise HttpResponseTooLargeError(
                    f"Response Content-Length ({content_length} bytes) exceeds "
                    f"limit ({self.config.max_response_bytes} bytes).",
                    status_code=streamed.status_code,
                )

            chunks: list[bytes] = []
            total_bytes = 0
            async for chunk in streamed.aiter_bytes():
                total_bytes += len(chunk)
                if self._accept_response_bytes and not self._accept_response_bytes(len(chunk)):
                    raise HttpResponseTooLargeError(
                        "Investigation response byte budget exhausted.",
                        status_code=streamed.status_code,
                    )
                if total_bytes > self.config.max_response_bytes:
                    raise HttpResponseTooLargeError(
                        f"Response body exceeded limit ({self.config.max_response_bytes} bytes).",
                        status_code=streamed.status_code,
                    )
                chunks.append(chunk)

            headers = streamed.headers.copy()
            # aiter_bytes() has already decoded any transfer/content encoding.
            headers.pop("content-encoding", None)
            headers.pop("transfer-encoding", None)
            headers.pop("content-length", None)
            return httpx.Response(
                status_code=streamed.status_code,
                headers=headers,
                content=b"".join(chunks),
                request=streamed.request,
            )

    async def _execute_with_redirects(
        self,
        client: httpx.AsyncClient,
        method: str,
        url: str,
        *,
        params: Mapping[str, Any] | None = None,
        headers: dict[str, str],
        content: bytes | str | None = None,
        json_body: Any = None,
        component: str = "http",
    ) -> httpx.Response:
        current_url = url
        current_method = method
        current_params = params
        current_headers = headers
        current_content = content
        current_json = json_body

        for hop in range(self.config.max_redirects + 1):
            if self._budget_tracker is not None:
                await self._budget_tracker.consume(component=component)
            response = await self._send_bounded(
                client,
                current_method,
                current_url,
                params=current_params,
                headers=current_headers,
                content=current_content,
                json_body=current_json,
            )
            if not (300 <= response.status_code < 400):
                return response

            if not self.config.follow_redirects:
                raise HttpRedirectError(
                    f"Redirect ({response.status_code}) disallowed by transport policy.",
                    status_code=response.status_code,
                )
            if hop >= self.config.max_redirects:
                raise HttpRedirectError(
                    f"Exceeded maximum redirects ({self.config.max_redirects}).",
                    status_code=response.status_code,
                )

            location = response.headers.get("location")
            if not location:
                raise HttpRedirectError(
                    "Redirect response missing Location header.",
                    status_code=response.status_code,
                )
            next_url = validate_http_url(urljoin(current_url, location))
            if not is_same_origin(current_url, next_url):
                current_headers = strip_sensitive_headers(current_headers)
            if response.status_code in {301, 302, 303} and current_method not in {"GET", "HEAD"}:
                current_method = "GET"
                current_content = None
                current_json = None
            current_url = next_url
            current_params = None

        raise HttpRedirectError("Exceeded maximum redirects.")

    async def request(
        self,
        method: str,
        url: str,
        *,
        params: Mapping[str, Any] | None = None,
        headers: Mapping[str, str] | None = None,
        content: bytes | str | None = None,
        json_body: Any = None,
        allow_unsafe_retry: bool = False,
        raise_for_status: bool = True,
        component: str | None = None,
    ) -> httpx.Response:
        """Execute a bounded async HTTP request with configurable retry semantics."""
        normalized_method = method.strip().upper()
        validated_url = validate_http_url(url)
        safe_url = redact_url(validated_url)
        effective_component = component or self._component
        client = self._ensure_client()
        merged_headers = self._merge_headers(headers)
        retry_policy = self.config.retry_policy
        can_retry_method = retry_policy.is_retryable_method(
            normalized_method,
            allow_unsafe=allow_unsafe_retry,
        )
        max_attempts = (retry_policy.max_retries + 1) if can_retry_method else 1

        for attempt in range(max_attempts):
            try:
                response = await self._execute_with_redirects(
                    client,
                    normalized_method,
                    validated_url,
                    params=params,
                    headers=merged_headers,
                    content=content,
                    json_body=json_body,
                    component=effective_component,
                )
            except asyncio.CancelledError:
                raise
            except httpx.TimeoutException as exc:
                if attempt + 1 < max_attempts:
                    delay = retry_policy.compute_backoff(attempt, jitter_fn=self._jitter_fn)
                    await self._sleep_fn(delay)
                    continue
                raise HttpTimeoutError(f"HTTP request timed out for {safe_url}.") from exc
            except httpx.HTTPError as exc:
                if attempt + 1 < max_attempts:
                    delay = retry_policy.compute_backoff(attempt, jitter_fn=self._jitter_fn)
                    await self._sleep_fn(delay)
                    continue
                raise HttpNetworkError(
                    f"HTTP network error ({type(exc).__name__}) for {safe_url}."
                ) from exc

            if retry_policy.is_retryable_status(response.status_code) and (
                attempt + 1 < max_attempts
            ):
                retry_after = retry_policy.parse_retry_after(
                    response.headers.get("retry-after"),
                    now_ts=self._clock_fn(),
                )
                if retry_after is None or retry_after <= retry_policy.max_backoff_seconds:
                    delay = retry_policy.compute_backoff(
                        attempt,
                        retry_after=retry_after,
                        jitter_fn=self._jitter_fn,
                    )
                    await self._sleep_fn(delay)
                    continue

            if raise_for_status and response.status_code >= 400:
                raise HttpStatusError(
                    f"HTTP {response.status_code} response from {safe_url}.",
                    status_code=response.status_code,
                    retryable=retry_policy.is_retryable_status(response.status_code),
                    retry_after_seconds=retry_policy.parse_retry_after(
                        response.headers.get("retry-after"), now_ts=self._clock_fn()
                    ),
                )

            return response

        raise HttpNetworkError(f"HTTP request failed after exhausting retries for {safe_url}.")

    async def get(
        self,
        url: str,
        *,
        params: Mapping[str, Any] | None = None,
        headers: Mapping[str, str] | None = None,
        raise_for_status: bool = True,
        component: str | None = None,
    ) -> httpx.Response:
        """Execute a bounded async HTTP GET request."""
        return await self.request(
            "GET",
            url,
            params=params,
            headers=headers,
            raise_for_status=raise_for_status,
            component=component,
        )

    async def get_json(
        self,
        url: str,
        *,
        params: Mapping[str, Any] | None = None,
        headers: Mapping[str, str] | None = None,
        component: str | None = None,
    ) -> Any:
        """Execute a bounded async HTTP GET request and parse JSON response."""
        response = await self.get(
            url,
            params=params,
            headers=headers,
            raise_for_status=True,
            component=component,
        )
        try:
            return response.json()
        except ValueError as exc:
            raise HttpStatusError(
                f"Invalid JSON payload from {redact_url(url)}.",
                status_code=response.status_code,
                retryable=False,
            ) from exc
