"""URL validation and credential-redaction helpers for shared HTTP transport."""

from __future__ import annotations

from collections.abc import Mapping
from urllib.parse import parse_qsl, urlencode, urlparse, urlunparse

from reexist.tools.http.exceptions import HttpSecurityError

_SENSITIVE_HEADERS: frozenset[str] = frozenset(
    {
        "authorization",
        "proxy-authorization",
        "x-api-key",
        "x-subscription-token",
        "cookie",
        "set-cookie",
    }
)

_SENSITIVE_QUERY_KEYS: frozenset[str] = frozenset(
    {
        "api_key",
        "apikey",
        "access_token",
        "auth",
        "key",
        "password",
        "secret",
        "signature",
        "token",
    }
)


def validate_http_url(url: str) -> str:
    """Validate that a target URL uses http/https and contains no control characters."""
    cleaned = url.strip()
    if not cleaned:
        raise HttpSecurityError("URL must not be empty.")
    if any(ch in cleaned for ch in ("\r", "\n", "\x00")):
        raise HttpSecurityError("URL must not contain control or newline characters.")
    try:
        parsed = urlparse(cleaned)
        if parsed.username is not None or parsed.password is not None:
            raise HttpSecurityError("Credentials in request URLs are prohibited.")
    except ValueError as exc:
        raise HttpSecurityError("Invalid HTTP URL.") from exc
    if parsed.scheme.lower() not in {"http", "https"} or not parsed.netloc:
        raise HttpSecurityError(f"Unsupported or invalid HTTP URL: {redact_url(cleaned)}")
    return cleaned


def is_same_origin(url_a: str, url_b: str) -> bool:
    """Return True if two URLs share the same scheme and netloc."""
    parsed_a = urlparse(url_a)
    parsed_b = urlparse(url_b)
    return (
        parsed_a.scheme.lower() == parsed_b.scheme.lower()
        and parsed_a.netloc.lower() == parsed_b.netloc.lower()
    )


def redact_url(url: str) -> str:
    """Return URL with sensitive query parameters replaced by [REDACTED]."""
    try:
        parsed = urlparse(url)
    except ValueError:
        return "<invalid-url>"
    netloc = parsed.netloc.rsplit("@", 1)[-1]
    parsed = parsed._replace(netloc=netloc, fragment="")
    if not parsed.query:
        return urlunparse(parsed)
    pairs = parse_qsl(parsed.query, keep_blank_values=True)
    redacted_pairs = [
        (k, "[REDACTED]" if k.lower() in _SENSITIVE_QUERY_KEYS else v) for k, v in pairs
    ]
    return urlunparse(parsed._replace(query=urlencode(redacted_pairs)))


def redact_headers(headers: Mapping[str, str]) -> dict[str, str]:
    """Return a copy of headers with sensitive credential values masked."""
    return {k: ("[REDACTED]" if k.lower() in _SENSITIVE_HEADERS else v) for k, v in headers.items()}


def strip_sensitive_headers(headers: Mapping[str, str]) -> dict[str, str]:
    """Remove sensitive headers before following a cross-origin redirect."""
    return {k: v for k, v in headers.items() if k.lower() not in _SENSITIVE_HEADERS}
