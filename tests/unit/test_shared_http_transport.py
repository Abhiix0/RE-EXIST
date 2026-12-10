"""Unit tests for the shared asynchronous HTTPX transport."""

from __future__ import annotations

import asyncio
from datetime import UTC, datetime, timedelta
from email.utils import format_datetime

import httpx
import pytest

from reexist.tools.http import (
    HttpNetworkError,
    HttpRedirectError,
    HttpResponseTooLargeError,
    HttpSecurityError,
    HttpStatusError,
    HttpTimeoutError,
    HttpTransportConfig,
    RetryPolicy,
    SharedHttpTransport,
    redact_headers,
    redact_url,
)


@pytest.mark.unit
async def test_get_and_non_get_requests_succeed() -> None:
    """SharedHttpTransport handles GET, get_json, and non-GET requests cleanly."""
    seen_methods: list[str] = []

    def handler(request: httpx.Request) -> httpx.Response:
        seen_methods.append(request.method)
        if request.method == "POST":
            return httpx.Response(201, json={"created": True})
        return httpx.Response(200, json={"ok": True})

    transport = SharedHttpTransport(http_transport=httpx.MockTransport(handler))
    async with transport:
        payload = await transport.get_json("https://api.example.com/items")
        post_resp = await transport.request(
            "POST",
            "https://api.example.com/items",
            json_body={"name": "test"},
        )

    assert payload == {"ok": True}
    assert post_resp.status_code == 201
    assert seen_methods == ["GET", "POST"]


@pytest.mark.unit
async def test_retryable_statuses_exponential_backoff_and_jitter() -> None:
    """Retryable statuses trigger bounded exponential backoff with deterministic jitter."""
    attempts = 0
    sleeps: list[float] = []

    async def fake_sleep(delay: float) -> None:
        sleeps.append(delay)

    def handler(request: httpx.Request) -> httpx.Response:
        nonlocal attempts
        attempts += 1
        if attempts < 3:
            return httpx.Response(503, text="unavailable")
        return httpx.Response(200, text="recovered")

    config = HttpTransportConfig(
        retry_policy=RetryPolicy(
            max_retries=3,
            base_backoff_seconds=0.5,
            max_backoff_seconds=10.0,
            jitter_ratio=0.2,
        )
    )
    transport = SharedHttpTransport(
        config,
        http_transport=httpx.MockTransport(handler),
        sleep_fn=fake_sleep,
        jitter_fn=lambda low, high: high,
    )
    async with transport:
        resp = await transport.get("https://api.example.com/data")

    assert resp.status_code == 200
    assert attempts == 3
    # attempt 0: 0.5 + 0.1 = 0.6; attempt 1: 1.0 + 0.2 = 1.2
    assert sleeps == pytest.approx([0.6, 1.2])


@pytest.mark.unit
async def test_non_retryable_status_and_unsafe_method_not_retried() -> None:
    """Client errors (400/401/404) and POST requests are not retried by default."""
    get_attempts = 0
    post_attempts = 0

    def handler(request: httpx.Request) -> httpx.Response:
        nonlocal get_attempts, post_attempts
        if request.method == "POST":
            post_attempts += 1
            return httpx.Response(503)
        get_attempts += 1
        return httpx.Response(404)

    async def no_sleep(delay: float) -> None:
        raise AssertionError(f"Unexpected sleep: {delay}")

    transport = SharedHttpTransport(
        http_transport=httpx.MockTransport(handler),
        sleep_fn=no_sleep,
    )
    async with transport:
        with pytest.raises(HttpStatusError) as exc_info:
            await transport.get("https://api.example.com/missing")
        assert exc_info.value.status_code == 404
        assert exc_info.value.retryable is False

        with pytest.raises(HttpStatusError) as post_exc:
            await transport.request("POST", "https://api.example.com/submit")
        assert post_exc.value.status_code == 503

    assert get_attempts == 1
    assert post_attempts == 1


@pytest.mark.unit
async def test_retry_after_seconds_and_http_date() -> None:
    """Retry-After supports both delta-seconds and RFC HTTP-date headers."""
    now = datetime(2026, 12, 10, 10, 0, 0, tzinfo=UTC)
    future_http_date = format_datetime(now + timedelta(seconds=4), usegmt=True)
    sleeps: list[float] = []
    attempt = 0

    async def fake_sleep(delay: float) -> None:
        sleeps.append(delay)

    def handler(request: httpx.Request) -> httpx.Response:
        nonlocal attempt
        attempt += 1
        if attempt == 1:
            return httpx.Response(429, headers={"Retry-After": "2"})
        if attempt == 2:
            return httpx.Response(429, headers={"Retry-After": future_http_date})
        return httpx.Response(200, text="ok")

    transport = SharedHttpTransport(
        http_transport=httpx.MockTransport(handler),
        sleep_fn=fake_sleep,
        clock_fn=lambda: now.timestamp(),
    )
    async with transport:
        resp = await transport.get("https://api.example.com/rate")

    assert resp.status_code == 200
    assert sleeps == pytest.approx([2.0, 4.0])


@pytest.mark.unit
async def test_timeout_network_error_and_max_attempts_enforced() -> None:
    """Timeouts and ConnectErrors retry up to max_retries then raise typed errors."""
    timeout_calls = 0
    connect_calls = 0

    async def fake_sleep(_: float) -> None:
        return None

    def timeout_handler(request: httpx.Request) -> httpx.Response:
        nonlocal timeout_calls
        timeout_calls += 1
        raise httpx.ReadTimeout("timed out", request=request)

    def connect_handler(request: httpx.Request) -> httpx.Response:
        nonlocal connect_calls
        connect_calls += 1
        raise httpx.ConnectError("connection refused", request=request)

    cfg = HttpTransportConfig(retry_policy=RetryPolicy(max_retries=2))
    async with SharedHttpTransport(
        cfg, http_transport=httpx.MockTransport(timeout_handler), sleep_fn=fake_sleep
    ) as t1:
        with pytest.raises(HttpTimeoutError):
            await t1.get("https://api.example.com/slow?token=supersecret")

    async with SharedHttpTransport(
        cfg, http_transport=httpx.MockTransport(connect_handler), sleep_fn=fake_sleep
    ) as t2:
        with pytest.raises(HttpNetworkError) as net_exc:
            await t2.get("https://api.example.com/down?api_key=secret123")
        assert "secret123" not in str(net_exc.value)
        assert "REDACTED" in str(net_exc.value)

    assert timeout_calls == 3
    assert connect_calls == 3


@pytest.mark.unit
async def test_cancellation_propagates_without_swallowing() -> None:
    """asyncio.CancelledError must propagate immediately without retrying."""
    calls = 0

    def handler(request: httpx.Request) -> httpx.Response:
        nonlocal calls
        calls += 1
        raise asyncio.CancelledError

    transport = SharedHttpTransport(http_transport=httpx.MockTransport(handler))
    async with transport:
        with pytest.raises(asyncio.CancelledError):
            await transport.get("https://api.example.com/cancel")

    assert calls == 1


@pytest.mark.unit
async def test_redirect_policy_and_cross_origin_credential_stripping() -> None:
    """Redirects fail by default; when enabled, cross-origin strips Authorization."""
    seen_headers: list[dict[str, str]] = []

    def handler(request: httpx.Request) -> httpx.Response:
        seen_headers.append(dict(request.headers))
        if request.url.host == "a.example.com":
            return httpx.Response(302, headers={"Location": "https://b.example.com/target"})
        return httpx.Response(200, text="final")

    async with SharedHttpTransport(http_transport=httpx.MockTransport(handler)) as strict_t:
        with pytest.raises(HttpRedirectError):
            await strict_t.get("https://a.example.com/start")

    seen_headers.clear()
    follow_cfg = HttpTransportConfig(follow_redirects=True, max_redirects=2)
    async with SharedHttpTransport(
        follow_cfg, http_transport=httpx.MockTransport(handler)
    ) as follow_t:
        resp = await follow_t.get(
            "https://a.example.com/start",
            headers={"Authorization": "Bearer secret-token"},
        )

    assert resp.status_code == 200
    assert seen_headers[0]["authorization"] == "Bearer secret-token"
    assert "authorization" not in seen_headers[1]


@pytest.mark.unit
async def test_response_size_limits_header_and_streaming() -> None:
    """Oversized Content-Length or streamed body raises HttpResponseTooLargeError."""

    def header_large(request: httpx.Request) -> httpx.Response:
        return httpx.Response(200, headers={"Content-Length": "5000"}, content=b"x" * 10)

    def stream_large(request: httpx.Request) -> httpx.Response:
        return httpx.Response(200, content=b"x" * 2048)

    cfg = HttpTransportConfig(max_response_bytes=1024)
    async with SharedHttpTransport(cfg, http_transport=httpx.MockTransport(header_large)) as t1:
        with pytest.raises(HttpResponseTooLargeError):
            await t1.get("https://api.example.com/big-header")

    async with SharedHttpTransport(cfg, http_transport=httpx.MockTransport(stream_large)) as t2:
        with pytest.raises(HttpResponseTooLargeError):
            await t2.get("https://api.example.com/big-body")


@pytest.mark.unit
async def test_concurrency_limit_enforced() -> None:
    """In-flight requests never exceed max_concurrent_requests."""
    active = 0
    peak = 0

    class SlowMockTransport(httpx.AsyncBaseTransport):
        async def handle_async_request(self, request: httpx.Request) -> httpx.Response:
            nonlocal active, peak
            active += 1
            peak = max(peak, active)
            await asyncio.sleep(0.02)
            active -= 1
            return httpx.Response(200, text="ok")

    cfg = HttpTransportConfig(max_concurrent_requests=2)
    async with SharedHttpTransport(cfg, http_transport=SlowMockTransport()) as transport:
        await asyncio.gather(*(transport.get(f"https://api.example.com/{i}") for i in range(6)))

    assert peak <= 2


@pytest.mark.unit
async def test_client_ownership_and_secret_redaction() -> None:
    """Externally injected AsyncClient is not closed; owned client is closed."""
    external = httpx.AsyncClient(transport=httpx.MockTransport(lambda _: httpx.Response(200)))
    transport = SharedHttpTransport(client=external)
    assert transport.owns_client is False
    async with transport:
        resp = await transport.get("https://api.example.com/ping")
        assert resp.status_code == 200
    assert not external.is_closed
    await external.aclose()

    owned = SharedHttpTransport(http_transport=httpx.MockTransport(lambda _: httpx.Response(200)))
    assert owned.owns_client is True
    async with owned:
        await owned.get("https://api.example.com/ping")
    assert owned._client is None

    redacted = redact_url("https://api.example.com/search?q=python&token=abc123&key=xyz")
    assert "abc123" not in redacted
    assert "xyz" not in redacted
    assert "q=python" in redacted

    masked = redact_headers({"Authorization": "Bearer abc", "Accept": "application/json"})
    assert masked["Authorization"] == "[REDACTED]"
    assert masked["Accept"] == "application/json"

    with pytest.raises(HttpSecurityError):
        async with SharedHttpTransport() as t:
            await t.get("file:///etc/passwd")
