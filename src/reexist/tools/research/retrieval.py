"""Bounded, SSRF-safe public webpage retrieval over SharedHttpTransport."""

from __future__ import annotations

import asyncio
import ipaddress
import socket
from collections.abc import Callable
from urllib.parse import urlparse

from pydantic import AnyHttpUrl, TypeAdapter

from reexist.tools.http import (
    HttpSecurityError,
    HttpTransportConfig,
    HttpTransportError,
    SharedHttpTransport,
    validate_http_url,
)
from reexist.tools.research.contracts import WebPageDocument

_URL_ADAPTER = TypeAdapter(AnyHttpUrl)
_ALLOWED_CONTENT_TYPE_PREFIXES = (
    "text/",
    "application/xhtml+xml",
    "application/xml",
    "application/json",
    "application/rss+xml",
    "application/atom+xml",
)
_BLOCKED_HOSTNAMES = frozenset({"localhost", "localhost.localdomain"})

DnsResolverFn = Callable[[str], list[str]]


class WebRetrievalError(HttpTransportError):
    """Raised when public webpage retrieval fails security, type, or deadline checks."""


def _is_public_ip(ip_text: str) -> bool:
    ip = ipaddress.ip_address(ip_text)
    return not (
        ip.is_private
        or ip.is_loopback
        or ip.is_link_local
        or ip.is_multicast
        or ip.is_reserved
        or ip.is_unspecified
    )


def _default_dns_resolve(host: str) -> list[str]:
    infos = socket.getaddrinfo(host, None, type=socket.SOCK_STREAM)
    return [str(info[4][0]) for info in infos if info[4]]


def validate_public_web_url(
    url: str,
    *,
    dns_resolver: DnsResolverFn | None = None,
) -> str:
    """Validate an HTTP(S) URL and block loopback, private, and internal SSRF targets."""
    cleaned = validate_http_url(url)
    parsed = urlparse(cleaned)
    host = (parsed.hostname or "").strip().lower()
    if not host or host in _BLOCKED_HOSTNAMES or host.endswith((".local", ".internal")):
        raise HttpSecurityError(f"Rejected non-public target host: {host or 'unknown'}")

    try:
        if not _is_public_ip(host):
            raise HttpSecurityError(f"Rejected non-public IP target: {host}")
        return cleaned
    except ValueError:
        pass

    if dns_resolver is not None:
        try:
            resolved_ips = dns_resolver(host)
        except OSError as exc:
            raise WebRetrievalError(
                f"DNS resolution failed for host {host}.",
                code="WEB_DNS_ERROR",
                retryable=True,
            ) from exc
        for ip_text in resolved_ips:
            try:
                if not _is_public_ip(ip_text):
                    raise HttpSecurityError(f"Host {host} resolved to non-public IP {ip_text}.")
            except ValueError:
                continue
    return cleaned


class PublicWebRetriever:
    """Retrieves bounded public webpages without bypassing auth or anti-bot gates."""

    def __init__(
        self,
        transport: SharedHttpTransport,
        *,
        deadline_seconds: float = 20.0,
        max_body_chars: int = 500_000,
        dns_resolver: DnsResolverFn | None = _default_dns_resolve,
        component: str = "research.retrieval",
    ) -> None:
        if transport.config.follow_redirects:
            raise ValueError("Public webpage retrieval requires redirects to be disabled.")
        self._transport = transport
        self._deadline_seconds = deadline_seconds
        self._max_body_chars = max_body_chars
        self._dns_resolver = dns_resolver
        self._component = component

    @classmethod
    def with_default_transport(
        cls,
        *,
        max_response_bytes: int = 1_500_000,
        timeout_seconds: float = 15.0,
        deadline_seconds: float = 20.0,
    ) -> PublicWebRetriever:
        """Construct a standalone retriever with safe defaults (redirects disabled)."""
        config = HttpTransportConfig(
            timeout_seconds=timeout_seconds,
            max_response_bytes=max_response_bytes,
            follow_redirects=False,
        )
        return cls(SharedHttpTransport(config), deadline_seconds=deadline_seconds)

    async def fetch(self, url: str) -> WebPageDocument:
        """Fetch a public webpage enforcing SSRF, content-type, size, and budget checks."""
        validated_url = validate_public_web_url(url, dns_resolver=self._dns_resolver)

        try:
            async with asyncio.timeout(self._deadline_seconds):
                response = await self._transport.get(
                    validated_url,
                    component=self._component,
                    raise_for_status=False,
                )
        except TimeoutError as exc:
            raise WebRetrievalError(
                f"Webpage retrieval exceeded deadline ({self._deadline_seconds}s).",
                code="WEB_DEADLINE_EXCEEDED",
                retryable=True,
            ) from exc

        if response.status_code in {401, 403, 429}:
            raise WebRetrievalError(
                f"Access restricted (HTTP {response.status_code}); will not bypass.",
                code="WEB_ACCESS_RESTRICTED",
                status_code=response.status_code,
                retryable=False,
            )
        if response.status_code >= 400:
            raise WebRetrievalError(
                f"HTTP {response.status_code} while retrieving webpage.",
                code="WEB_HTTP_ERROR",
                status_code=response.status_code,
                retryable=response.status_code >= 500,
            )

        raw_ct = response.headers.get("content-type", "text/html").split(";")[0].strip().lower()
        if not raw_ct or not raw_ct.startswith(_ALLOWED_CONTENT_TYPE_PREFIXES):
            raise WebRetrievalError(
                f"Unsupported webpage content-type: {raw_ct or 'unknown'}",
                code="WEB_UNSUPPORTED_CONTENT_TYPE",
                status_code=response.status_code,
                retryable=False,
            )

        charset = response.encoding or "utf-8"
        raw_bytes = response.content
        decoded = raw_bytes.decode(charset, errors="replace")
        truncated = len(decoded) > self._max_body_chars
        body_text = decoded[: self._max_body_chars]

        return WebPageDocument(
            requested_url=_URL_ADAPTER.validate_python(validated_url),
            final_url=_URL_ADAPTER.validate_python(str(response.url)),
            status_code=response.status_code,
            content_type=raw_ct,
            charset=charset,
            body_text=body_text,
            byte_length=len(raw_bytes),
            truncated=truncated,
        )
