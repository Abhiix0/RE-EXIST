"""Unit tests for the asynchronous GitHub HTTP transport."""

import asyncio

import httpx
import pytest
from pydantic import SecretStr

from reexist.intelligence.github import (
    GitHubAuthenticationError,
    GitHubBudgetExhaustedError,
    GitHubConfig,
    GitHubNotFoundError,
    GitHubPermissionError,
    GitHubRateLimitError,
    GitHubRedirectError,
    GitHubResponseError,
    GitHubTimeoutError,
    GitHubTransport,
)


async def _noop_sleep(_: float) -> None:
    return None


@pytest.mark.unit
async def test_transport_sends_version_and_auth_headers_only_to_origin() -> None:
    """Transport sets GitHub API version headers and Bearer token on same-origin calls."""
    captured_headers: list[httpx.Headers] = []

    def handler(request: httpx.Request) -> httpx.Response:
        captured_headers.append(request.headers)
        return httpx.Response(
            200,
            json={"ok": True},
            headers={"x-ratelimit-limit": "5000", "x-ratelimit-remaining": "4999"},
        )

    config = GitHubConfig(token=SecretStr("ghp_test_secret"))
    async with GitHubTransport(
        config,
        http_transport=httpx.MockTransport(handler),
        sleep_fn=_noop_sleep,
    ) as transport:
        payload = await transport.get_json("/repos/owner/repo")

    assert payload == {"ok": True}
    assert transport.requests_used == 1
    assert transport.rate_limit_state.remaining == 4999
    assert captured_headers[0]["x-github-api-version"] == "2022-11-28"
    assert captured_headers[0]["authorization"] == "Bearer ghp_test_secret"


@pytest.mark.unit
async def test_transport_retries_transient_5xx_and_respects_budget() -> None:
    """Transient 503 errors are retried with bounded attempts and consume request budget."""
    attempts = 0

    def handler(_: httpx.Request) -> httpx.Response:
        nonlocal attempts
        attempts += 1
        if attempts < 3:
            return httpx.Response(503, json={"message": "unavailable"})
        return httpx.Response(200, json={"recovered": True})

    config = GitHubConfig(max_retries=3, request_budget=5)
    async with GitHubTransport(
        config,
        http_transport=httpx.MockTransport(handler),
        sleep_fn=_noop_sleep,
        jitter_fn=lambda _a, _b: 0.0,
    ) as transport:
        payload = await transport.get_json("/repos/owner/repo")

    assert payload == {"recovered": True}
    assert attempts == 3
    assert transport.requests_used == 3
    assert transport.remaining_budget == 2


@pytest.mark.unit
async def test_transport_does_not_retry_permanent_errors() -> None:
    """Permanent 401/403/404 errors fail immediately without consuming retry budget."""
    for status, exc_type in [
        (401, GitHubAuthenticationError),
        (403, GitHubPermissionError),
        (404, GitHubNotFoundError),
    ]:
        attempts = 0

        def handler(_: httpx.Request, s: int = status) -> httpx.Response:
            nonlocal attempts
            attempts += 1
            return httpx.Response(s, json={"message": "error"})

        config = GitHubConfig(max_retries=3, request_budget=10)
        async with GitHubTransport(
            config,
            http_transport=httpx.MockTransport(handler),
            sleep_fn=_noop_sleep,
        ) as transport:
            with pytest.raises(exc_type):
                await transport.get_json("/repos/owner/repo")
            assert attempts == 1
            assert transport.requests_used == 1


@pytest.mark.unit
async def test_transport_handles_secondary_rate_limit_and_exhaustion() -> None:
    """HTTP 429 with Retry-After sleeps and raises GitHubRateLimitError when exhausted."""
    sleep_calls: list[float] = []

    async def record_sleep(seconds: float) -> None:
        sleep_calls.append(seconds)

    def handler(_: httpx.Request) -> httpx.Response:
        return httpx.Response(429, headers={"retry-after": "2"}, json={"message": "slow down"})

    config = GitHubConfig(max_retries=2, request_budget=10)
    async with GitHubTransport(
        config,
        http_transport=httpx.MockTransport(handler),
        sleep_fn=record_sleep,
    ) as transport:
        with pytest.raises(GitHubRateLimitError) as exc_info:
            await transport.get_json("/search/repositories")

    assert exc_info.value.is_secondary is True
    assert exc_info.value.retry_after_seconds == 2.0
    assert sleep_calls == [2.0, 2.0]


@pytest.mark.unit
async def test_transport_enforces_request_budget() -> None:
    """Requests stop with GitHubBudgetExhaustedError once budget is reached."""

    def handler(_: httpx.Request) -> httpx.Response:
        return httpx.Response(200, json={"ok": True})

    config = GitHubConfig(request_budget=2)
    async with GitHubTransport(
        config,
        http_transport=httpx.MockTransport(handler),
        sleep_fn=_noop_sleep,
    ) as transport:
        await transport.get_json("/a")
        await transport.get_json("/b")
        with pytest.raises(GitHubBudgetExhaustedError):
            await transport.get_json("/c")


@pytest.mark.unit
async def test_transport_rejects_cross_origin_redirects_and_pagination() -> None:
    """Cross-origin redirects and untrusted Link pagination URLs are rejected."""

    def redirect_handler(_: httpx.Request) -> httpx.Response:
        return httpx.Response(302, headers={"location": "https://evil.example.com/steal-token"})

    async with GitHubTransport(
        GitHubConfig(),
        http_transport=httpx.MockTransport(redirect_handler),
        sleep_fn=_noop_sleep,
    ) as transport:
        with pytest.raises(GitHubRedirectError):
            await transport.get_json("/repos/owner/repo")

    def bad_link_handler(_: httpx.Request) -> httpx.Response:
        return httpx.Response(
            200,
            json=[{"id": 1}],
            headers={"link": '<https://evil.example.com/page2>; rel="next"'},
        )

    async with GitHubTransport(
        GitHubConfig(),
        http_transport=httpx.MockTransport(bad_link_handler),
        sleep_fn=_noop_sleep,
    ) as transport:
        with pytest.raises(GitHubRedirectError):
            async for _ in transport.get_paginated("/repos/owner/repo/issues"):
                pass


@pytest.mark.unit
async def test_transport_paginates_safely_within_max_pages() -> None:
    """Pagination follows same-origin Link headers and stops at max_pages."""

    def handler(request: httpx.Request) -> httpx.Response:
        if "page=2" in str(request.url):
            return httpx.Response(
                200,
                json=[{"id": 2}],
                headers={"link": '<https://api.github.com/items?page=3>; rel="next"'},
            )
        return httpx.Response(
            200,
            json=[{"id": 1}],
            headers={"link": '<https://api.github.com/items?page=2>; rel="next"'},
        )

    config = GitHubConfig(max_pages=2, request_budget=10)
    pages: list[tuple[object, int, bool]] = []
    async with GitHubTransport(
        config,
        http_transport=httpx.MockTransport(handler),
        sleep_fn=_noop_sleep,
    ) as transport:
        async for payload, page_num, has_more in transport.get_paginated("/items"):
            pages.append((payload, page_num, has_more))

    assert pages == [([{"id": 1}], 1, True), ([{"id": 2}], 2, True)]


@pytest.mark.unit
async def test_transport_propagates_cancellation_and_timeouts() -> None:
    """Cancellation propagates immediately; timeouts retry and raise GitHubTimeoutError."""

    def cancel_handler(_: httpx.Request) -> httpx.Response:
        raise asyncio.CancelledError

    async with GitHubTransport(
        GitHubConfig(max_retries=2),
        http_transport=httpx.MockTransport(cancel_handler),
        sleep_fn=_noop_sleep,
    ) as transport:
        with pytest.raises(asyncio.CancelledError):
            await transport.get_json("/repos/owner/repo")

    def timeout_handler(_: httpx.Request) -> httpx.Response:
        raise httpx.ReadTimeout("timed out")

    async with GitHubTransport(
        GitHubConfig(max_retries=1),
        http_transport=httpx.MockTransport(timeout_handler),
        sleep_fn=_noop_sleep,
    ) as transport:
        with pytest.raises(GitHubTimeoutError):
            await transport.get_json("/repos/owner/repo")


@pytest.mark.unit
async def test_transport_rejects_oversized_responses() -> None:
    """Responses exceeding max_response_bytes raise GitHubResponseError."""

    def handler(_: httpx.Request) -> httpx.Response:
        return httpx.Response(200, content=b"x" * 2048)

    config = GitHubConfig(max_response_bytes=1024)
    async with GitHubTransport(
        config,
        http_transport=httpx.MockTransport(handler),
        sleep_fn=_noop_sleep,
    ) as transport:
        with pytest.raises(GitHubResponseError):
            await transport.get_json("/repos/owner/repo")
