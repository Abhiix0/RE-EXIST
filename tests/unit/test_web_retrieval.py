"""Unit tests for SSRF-safe bounded public webpage retrieval."""

from __future__ import annotations

import asyncio

import httpx
import pytest

from reexist.tools.budget import RequestBudgetExhaustedError, RequestBudgetTracker
from reexist.tools.http import HttpResponseTooLargeError, HttpSecurityError, HttpTransportConfig
from reexist.tools.http.transport import SharedHttpTransport
from reexist.tools.research import PublicWebRetriever, WebRetrievalError, WebRetriever


@pytest.mark.unit
@pytest.mark.parametrize(
    "blocked_url",
    [
        "http://localhost/admin",
        "http://127.0.0.1:8080/secret",
        "http://169.254.169.254/latest/meta-data/",
        "http://10.0.0.5/internal",
        "https://service.internal/api",
        "file:///etc/passwd",
    ],
)
async def test_web_retriever_blocks_ssrf_targets(blocked_url: str) -> None:
    """Loopback, link-local, private, and non-HTTP URLs are rejected before any request."""
    called = 0

    def handler(_: httpx.Request) -> httpx.Response:
        nonlocal called
        called += 1
        return httpx.Response(200)

    async with SharedHttpTransport(http_transport=httpx.MockTransport(handler)) as http:
        retriever = PublicWebRetriever(http, dns_resolver=lambda _: ["93.184.216.34"])
        assert isinstance(retriever, WebRetriever)
        with pytest.raises(HttpSecurityError):
            await retriever.fetch(blocked_url)

    assert called == 0


@pytest.mark.unit
async def test_web_retriever_blocks_dns_resolving_to_private_ip() -> None:
    """Hostnames resolving to private IPs are blocked before HTTP dispatch."""
    async with SharedHttpTransport(
        http_transport=httpx.MockTransport(lambda _: httpx.Response(200))
    ) as http:
        retriever = PublicWebRetriever(http, dns_resolver=lambda _: ["192.168.1.10"])
        with pytest.raises(HttpSecurityError):
            await retriever.fetch("https://rebind.example.com/page")


@pytest.mark.unit
async def test_web_retriever_enforces_content_type_auth_size_and_budget() -> None:
    """Retriever enforces text content-type, 403 non-bypass, size limit, and budget."""

    def handler(request: httpx.Request) -> httpx.Response:
        if request.url.path == "/pdf":
            return httpx.Response(
                200, headers={"content-type": "application/pdf"}, content=b"%PDF-1.4"
            )
        if request.url.path == "/paywall":
            return httpx.Response(403, headers={"content-type": "text/html"}, text="Forbidden")
        if request.url.path == "/huge":
            return httpx.Response(200, headers={"content-type": "text/html"}, content=b"a" * 5000)
        return httpx.Response(
            200,
            headers={"content-type": "text/html; charset=utf-8"},
            text="<html><body><h1>Docs</h1></body></html>",
        )

    tracker = RequestBudgetTracker(max_requests=4)
    cfg = HttpTransportConfig(max_response_bytes=2048)
    async with SharedHttpTransport(
        cfg,
        http_transport=httpx.MockTransport(handler),
        budget_tracker=tracker,
    ) as http:
        retriever = PublicWebRetriever(http, dns_resolver=lambda _: ["93.184.216.34"])

        doc = await retriever.fetch("https://example.com/ok")
        assert doc.status_code == 200
        assert doc.content_type == "text/html"
        assert "<h1>Docs</h1>" in doc.body_text

        with pytest.raises(WebRetrievalError) as ct_exc:
            await retriever.fetch("https://example.com/pdf")
        assert ct_exc.value.code == "WEB_UNSUPPORTED_CONTENT_TYPE"

        with pytest.raises(WebRetrievalError) as auth_exc:
            await retriever.fetch("https://example.com/paywall")
        assert auth_exc.value.code == "WEB_ACCESS_RESTRICTED"

        with pytest.raises(HttpResponseTooLargeError):
            await retriever.fetch("https://example.com/huge")

        with pytest.raises(RequestBudgetExhaustedError):
            await retriever.fetch("https://example.com/ok")


@pytest.mark.unit
async def test_web_retriever_enforces_deadline() -> None:
    """Retriever raises WEB_DEADLINE_EXCEEDED when fetch exceeds deadline_seconds."""

    class SlowTransport(httpx.AsyncBaseTransport):
        async def handle_async_request(self, request: httpx.Request) -> httpx.Response:
            await asyncio.sleep(0.2)
            return httpx.Response(200, text="late")

    async with SharedHttpTransport(http_transport=SlowTransport()) as http:
        retriever = PublicWebRetriever(
            http,
            deadline_seconds=0.05,
            dns_resolver=lambda _: ["93.184.216.34"],
        )
        with pytest.raises(WebRetrievalError) as exc_info:
            await retriever.fetch("https://example.com/slow")
        assert exc_info.value.code == "WEB_DEADLINE_EXCEEDED"
